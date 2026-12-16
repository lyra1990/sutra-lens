import asyncio
import json

import httpx
from starlette.testclient import TestClient

from gateway import reader as r


def empty():
    return {"salt": "00" * 32, "users": {}, "start": 0, "until": 0}


def test_persistent_limits():
    s = empty()
    now = 100000
    for i in range(8):
        peer = str(i)
        for _ in range(6):
            assert r.decide(s, peer, True, now) == (0, True)
        for _ in range(11):
            assert r.decide(s, peer, True, now + 1) == (now + 60, True)
        until = now + 2 + 43200
        assert r.decide(s, peer, True, now + 2) == (until, True)
        s = json.loads(json.dumps(s))
        assert r.decide(json.loads(json.dumps(s)), peer, False, until - 0.001) == (
            until,
            False,
        )
        if i < 7:
            assert r.decide(s, "visitor", False, now + 3) == (0, True)
    assert r.decide(s, "visitor", True, until - 1) == (until, False)
    assert r.decide(s, "visitor", True, until) == (0, True)
    assert r.decide(s, "0", True, until) == (0, True)
    assert "visitor" not in json.dumps(s)


def test_budgets():
    s = empty()
    now = 100000
    for i in range(5):
        for j in range(24):
            assert r.decide(s, str(i), True, now + j * 11) == (0, True)
        assert r.decide(s, str(i), True, now + 300)[0] == now + 43200
    assert r.decide(s, "new", True, now + 301) == (now + 301 + 43200, True)
    assert r.decide(s, "new", False, now + 302) == (now + 301 + 43200, False)
    s = empty()
    for i in range(1200):
        assert r.decide(s, str(i), False, now) == (0, True)
    assert r.decide(s, "new", False, now + 1) == (now + 1 + 43200, True)


def test_cas(monkeypatch):
    monkeypatch.setenv("PROJECT", "example")
    state = empty()
    revision = 1

    async def handler(request):
        nonlocal revision, state
        if request.url.host == "metadata.google.internal":
            return httpx.Response(200, json={"access_token": "mock"})
        if request.method == "GET":
            resp = httpx.Response(
                200,
                json={
                    "fields": {"data": {"stringValue": json.dumps(state)}},
                    "updateTime": str(revision),
                },
            )
            await asyncio.sleep(0)
            return resp
        if request.url.params["currentDocument.updateTime"] != str(revision):
            return httpx.Response(409)
        revision += 1
        state = json.loads(json.loads(request.content)["fields"]["data"]["stringValue"])
        return httpx.Response(200)

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            for _ in range(2):
                await asyncio.gather(
                    *(r.reserve(client, "peer", True) for i in range(4))
                )

    asyncio.run(run())
    assert revision == 9 and state["calls"] == 6


def test_transport(monkeypatch):
    monkeypatch.setenv("HOST", "testserver")
    s = empty()
    calls = []

    async def reserve(client, peer, call):
        assert peer == "192.0.2.1"
        return r.decide(s, peer, call, 100000)[0]

    async def research(client, args):
        calls.append(args)
        return {"hits": []}

    monkeypatch.setattr(r, "reserve", reserve)
    monkeypatch.setattr(r, "research", research)
    with TestClient(
        r.app,
        headers={
            "accept": "application/json, text/event-stream",
            "x-forwarded-for": "ignored, 192.0.2.1",
        },
    ) as c:

        def send(method, params):
            return c.post(
                "/mcp",
                json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
            )

        assert (
            "result"
            in send(
                "initialize",
                {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "test", "version": "1"},
                },
            ).json()
        )
        assert len(send("tools/list", {}).json()["result"]["tools"]) == 1

        def call(**kw):
            return send(
                "tools/call",
                {"name": "research", "arguments": dict(query="无常", **kw)},
            )

        for args in [
            {"offset": 1},
            {"scope": "text"},
            {"action": "context"},
            {"limit": 99},
        ]:
            assert "error" in call(**args).json()
        assert not calls
        assert "result" in call(scope="text", work="T02n0099").json()

        async def fail(*args):
            raise RuntimeError()

        monkeypatch.setattr(r, "reserve", fail)
        assert call().status_code == 503
        assert len(calls) == 1
    assert "无常" not in json.dumps(s, ensure_ascii=False)


def test_projection():
    hit = {
        "work": {
            "id": "T02n0099",
            "volume": "T02",
            "title": "example",
            "member": "hidden",
        },
        "ref": "example",
        "text": "甲" * 100 + "無常" + "乙" * 100,
    }
    data = r.excerpt(hit, "无常")
    assert len(data["excerpt"]) == 38 and data["ref"] == "example"
    assert "hidden" not in str(data)


def test_diamond_title(monkeypatch):
    monkeypatch.setenv("BACKEND", "https://example.org")

    async def handler(request):
        if request.url.host == "metadata.google.internal":
            return httpx.Response(200, text="mock")
        assert json.loads(request.content)["params"]["arguments"] == {
            "action": "info",
            "work": "T08n0235",
        }
        return httpx.Response(
            200,
            json={
                "result": {
                    "structuredContent": {
                        "id": "T08n0235",
                        "title": "金刚般若波罗蜜经",
                        "volume": "T08",
                        "member": "hidden",
                    }
                }
            },
        )

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            for query in ("金刚经", "金剛般若波羅蜜經"):
                result = await r.research(client, r.Search(query=query))
                assert result["hits"] == [
                    {"id": "T08n0235", "title": "金刚般若波罗蜜经", "volume": "T08"}
                ]

    asyncio.run(run())


def test_only_one_network_paused_across_window():
    state = empty()
    t = 100000
    for i in range(18):
        retry, _ = r.decide(state, "a", True, t + i)
    assert retry == t + 17 + 43200
    restored = json.loads(json.dumps(state))
    assert r.decide(restored, "b", True, t + 43201) == (0, True)
    assert r.decide(restored, "a", False, retry - 0.01) == (retry, False)
    assert r.decide(restored, "a", True, retry) == (0, True)


def test_shared_network_and_retries():
    state = empty()
    t = 100000
    for i in range(6):
        for _ in range(3):
            assert r.decide(state, "shared", False, t + i) == (0, True)
        assert r.decide(state, "shared", True, t + i) == (0, True)
    assert r.decide(state, "shared", True, t + 10) == (t + 60, True)
    assert r.decide(state, "shared", True, t + 60) == (0, True)
    assert state["strikes"] == 0
