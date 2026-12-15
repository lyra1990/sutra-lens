import asyncio
import hashlib
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from sutra_lens.build import build
from sutra_lens.remote import stage


async def check(url, cases, headers=None):
    async with (
        httpx.AsyncClient(headers=headers, timeout=120, trust_env=False) as http,
        streamable_http_client(url, http_client=http) as (read, write, _),
        ClientSession(read, write) as client,
    ):
        assert (await client.initialize()).serverInfo.name == "Sutra Lens"
        assert [t.name for t in (await client.list_tools()).tools] == ["research"]

        async def call(**args):
            return await client.call_tool("research", args)

        stats = await call(action="stats")
        assert stats.structuredContent["lines"] > 0
        for work, query in cases:
            result = await call(action="search", work=work, query=query, limit=1)
            hit = result.structuredContent["hits"][0]
            context = await call(action="context", query=hit["ref"])
            assert context.structuredContent["anchor"]["text"] == hit["text"]
            assert hit["work"]["id"] == work
        for args in (
            {"action": "search", "query": "x", "limit": 51},
            {"action": "search", "query": "x", "offset": 10001},
            {"action": "search", "query": "x" * 513},
            {"action": "context", "query": "invalid"},
            {"action": "context", "query": hit["ref"], "radius": 21},
            {"action": "info", "work": "private-marker"},
            {"action": "build"},
        ):
            error = await call(**args)
            assert error.isError and "private-marker" not in str(error)
        assert (await http.get(url)).status_code == 405
        assert (await http.post(url, content=b"x" * 16385)).status_code == 413
        assert (
            await http.post(url, json={}, headers={"Origin": "https://example.org"})
        ).status_code == 403
        assert (
            await http.post(
                url,
                content=b"{",
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json, text/event-stream",
                },
            )
        ).status_code == 400


def test_http(tmp_path):
    db = tmp_path / "index.sqlite"
    build(Path(__file__).resolve().parents[1] / "examples/demo", db)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    proc = subprocess.Popen(
        [sys.executable, "-m", "sutra_lens.remote"],
        env=dict(os.environ, SUTRA_LENS_DB=str(db), PORT=str(port), K_SERVICE=""),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    try:
        for _ in range(150):
            with socket.socket() as sock:
                if not sock.connect_ex(("127.0.0.1", port)):
                    break
            assert proc.poll() is None
            time.sleep(0.1)
        asyncio.run(check(f"http://127.0.0.1:{port}/mcp", [("D01n0001", "查大正藏")]))
    finally:
        proc.terminate()
        logs, _ = proc.communicate(timeout=5)
    assert logs == b""


def test_stage(tmp_path):
    source = tmp_path / "source"
    source.write_bytes(b"demo")
    target = tmp_path / "index"
    stage(source, target, hashlib.sha256(b"demo").hexdigest())
    assert target.read_bytes() == source.read_bytes()
    assert target.stat().st_mode & 0o777 == 0o400
    with pytest.raises(RuntimeError):
        stage(source, tmp_path / "other", "incorrect")


def test_resource_limits(tmp_path, monkeypatch):
    import sqlite3

    from sutra_lens import remote

    db = tmp_path / "index.sqlite"
    build(Path(__file__).resolve().parents[1] / "examples/demo", db)
    with sqlite3.connect(db) as conn:
        conn.execute("UPDATE stats SET report = ?", ('{"x":"' + "a" * 262144 + '"}',))
    with pytest.raises(ValueError, match="Reduce"):
        remote.bounded(db, "stats", "", "", "text", False, 5, 0, 2, "")

    def interrupted(*args, **kwargs):
        assert kwargs["timeout"] == 12
        raise sqlite3.OperationalError("interrupted")

    monkeypatch.setattr(remote, "run", interrupted)
    with pytest.raises(ValueError, match="narrow"):
        remote.bounded(db, "stats", "", "", "text", False, 5, 0, 2, "")
