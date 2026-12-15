"""Private Cloud Run entry point. Authentication belongs to Cloud Run IAM."""

import hashlib
import json
import logging
import os
import sqlite3
from pathlib import Path

import uvicorn
from mcp.server.transport_security import TransportSecuritySettings
from starlette.responses import Response

from .cli import make_server
from .library import run


def bounded(path, action, query, work, scope, exact, limit, offset, radius, other):
    if (
        max(map(len, (action, query, work, scope, other))) > 512
        or not 0 <= offset <= 10000
        or not 1 <= limit <= 50
        or not 0 <= radius <= 20
    ):
        raise ValueError("Check length, limit, radius and offset (0..10000)")
    try:
        result = run(
            path,
            action,
            query,
            work,
            scope,
            exact,
            limit,
            offset,
            radius,
            other,
            timeout=12,
        )
    except (ValueError, OverflowError, sqlite3.Error):
        raise ValueError("Check arguments and citation, or narrow the search") from None
    if len(json.dumps(result, ensure_ascii=False).encode()) > 256 * 1024:
        raise ValueError("Reduce limit or radius")
    return result


def application(path):
    server = make_server(
        path,
        runner=bounded,
        stateless_http=True,
        json_response=True,
        max_request_body_size=16384,
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=[
                "127.0.0.1:*",
                "localhost:*",
                "testserver",
                *os.environ.get("MCP_HOSTS", "").split(","),
            ],
            allowed_origins=[],
        ),
    )
    app = server.streamable_http_app()

    async def serve(scope, receive, send):
        if scope["type"] == "http":
            if scope["query_string"] or scope["path"] != "/mcp":
                return await Response(status_code=404)(scope, receive, send)
            if scope["method"] != "POST":
                return await Response(status_code=405, headers={"Allow": "POST"})(
                    scope, receive, send
                )
        await app(scope, receive, send)

    return serve


def stage(source, target, expected):
    # SQLite random reads are local. Read the immutable object sequentially once.
    digest = hashlib.sha256()
    with source.open("rb") as src, target.open("xb") as dst:
        while chunk := src.read(1024 * 1024):
            digest.update(chunk)
            dst.write(chunk)
    if digest.hexdigest() != expected:
        raise RuntimeError("Index checksum mismatch")
    target.chmod(0o400)


def main():
    logging.disable(logging.CRITICAL)
    path = Path(os.environ["SUTRA_LENS_DB"])
    host = "127.0.0.1"
    if os.getenv("K_SERVICE"):
        if not os.environ.get("MCP_HOSTS"):
            raise RuntimeError("Missing service hostname")
        local = Path("/tmp/index.sqlite")
        stage(path, local, os.environ["INDEX_SHA256"])
        path = local
        host = "0.0.0.0"
    run(path, "stats")
    uvicorn.run(
        application(path),
        host=host,
        port=int(os.getenv("PORT", "8080")),
        access_log=False,
        log_config=None,
        ws="none",
    )


if __name__ == "__main__":
    main()
