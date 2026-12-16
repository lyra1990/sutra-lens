"""Stateless public MCP facade. Only counters survive a request."""

import asyncio
import hmac
import ipaddress
import json
import logging
import math
import os
import time
from datetime import UTC, datetime
from typing import Literal

import httpx
import opencc
import uvicorn
from mcp import types
from mcp.shared.version import SUPPORTED_PROTOCOL_VERSIONS
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

WINDOW = 43200
META = "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/"
LOCK = asyncio.Lock()
SIMPLIFY = opencc.OpenCC("t2s")


def source(headers):
    # Direct Cloud Run ingress only. Never trust the client-supplied prefix.
    tail = headers.getlist("x-forwarded-for")[-1].split(",")[-1].strip()
    addr = ipaddress.ip_address(tail)
    if addr.version == 6:
        return str(addr.ipv4_mapped or ipaddress.ip_network((addr, 64), strict=False))
    return str(addr)


def decide(state, peer, call, now):
    """Return (retry timestamp or zero, needs commit). Charge before dispatch."""
    if state["until"] > now:
        return state["until"], False
    if state["until"] or now >= state["start"] + WINDOW:
        state.update(start=now, until=0, total=0, calls=0, strikes=0)
        state["users"] = {
            k: v
            for k, v in state["users"].items()
            if v["until"] > now or v["start"] + WINDOW > now
        }
    key = hmac.digest(bytes.fromhex(state["salt"]), peer.encode(), "sha256")[:16].hex()
    users = state["users"]
    user = users.get(key)
    if user and user["until"] > now:
        return user["until"], False
    if not user or user["until"] or now >= user["start"] + WINDOW:
        user = users[key] = {
            "start": now,
            "until": 0,
            "total": 0,
            "calls": 0,
            "excess": [],
            "recent": [],
            "hits": [],
        }
    for name, span in (("recent", 60), ("hits", 60), ("excess", 300)):
        user[name] = [t for t in user[name] if t > now - span]
    retry = 0
    if len(user["recent"]) >= 36:
        retry = user["recent"][0] + 60
    if call and len(user["hits"]) >= 6:
        retry = max(retry, user["hits"][0] + 60)
    if user["total"] >= 150 or (call and user["calls"] >= 24):
        retry = user["start"] + WINDOW
    if retry:
        user["excess"].append(now)
        if len(user["excess"]) >= 12:
            user["until"] = retry = now + WINDOW
            state["strikes"] += 1
            if state["strikes"] >= 8:
                state["until"] = retry
        return retry, True
    if state["total"] >= 1200 or (call and state["calls"] >= 120):
        state["until"] = now + WINDOW
        return state["until"], True
    user["recent"].append(now)
    user["total"] += 1
    state["total"] += 1
    if call:
        user["hits"].append(now)
        user["calls"] += 1
        state["calls"] += 1
    return 0, True


async def metadata(client, path, **params):
    return (
        await client.get(
            META + path, params=params, headers={"Metadata-Flavor": "Google"}
        )
    ).raise_for_status()


async def reserve(client, peer, call):
    token = (await metadata(client, "token")).json()["access_token"]
    headers = {"Authorization": "Bearer " + token}
    url = (
        "https://firestore.googleapis.com/v1/projects/"
        + os.environ["PROJECT"]
        + "/databases/(default)/documents/gate/state"
    )
    for _ in range(4):
        doc = (await client.get(url, headers=headers)).raise_for_status().json()
        state = json.loads(doc["fields"]["data"]["stringValue"])
        retry, write = decide(state, peer, call, time.time())
        if not write:
            return retry
        result = await client.patch(
            url,
            headers=headers,
            params={"currentDocument.updateTime": doc["updateTime"]},
            json={
                "fields": {
                    "data": {"stringValue": json.dumps(state, separators=(",", ":"))}
                }
            },
        )
        if result.status_code in (409, 412) or (
            result.status_code == 400
            and result.json()["error"]["status"] == "FAILED_PRECONDITION"
        ):
            continue
        result.raise_for_status()
        return retry
    raise RuntimeError("busy")


class Search(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["search"] = "search"
    query: str = Field(min_length=2, max_length=24, pattern=r"^[㐀-鿿]+$")
    scope: Literal["title", "text"] = "title"
    work: str = Field(default="", pattern=r"^(?:[A-Z]{1,3}[0-9]{2,3}n[0-9]{4}[A-Z]?)?$")

    @model_validator(mode="after")
    def check_scope(self):
        if bool(self.work) != (self.scope == "text"):
            raise ValueError("Specify work only for text")
        return self


def excerpt(hit, query):
    work = hit["work"]
    result = {k: str(work[k])[:80] for k in ("id", "title", "volume")}
    if "text" in hit:
        line = hit["text"]
        pos = line.find(query)
        if pos < 0:
            pos = SIMPLIFY.convert(line).find(SIMPLIFY.convert(query))
        if pos < 0:
            return None
        start = max(0, pos - 18)
        end = pos + len(query) + 18
        result.update(
            ref=hit["ref"],
            excerpt=line[start:end],
            clippedLeft=start > 0,
            clippedRight=end < len(line),
        )
    return result


async def research(client, args):
    base = os.environ["BACKEND"]
    identity = (await metadata(client, "identity", audience=base)).text
    query = args.query
    # The first title substring matches can be commentaries, not the sutra.
    diamond = args.scope == "title" and SIMPLIFY.convert(query) in (
        "金刚经",
        "金刚般若波罗蜜经",
    )
    arguments = (
        {"action": "info", "work": "T08n0235"}
        if diamond
        else {**args.model_dump(), "limit": 2, "radius": 0}
    )
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "research",
            "arguments": arguments,
        },
    }
    response = await client.post(
        base + "/mcp",
        headers={
            "Authorization": "Bearer " + identity,
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": types.LATEST_PROTOCOL_VERSION,
        },
        json=payload,
        timeout=90,
    )
    data = response.raise_for_status().json()["result"]["structuredContent"]
    hits = [{"work": data}] if diamond else data["hits"]
    return {
        "hits": [item for h in hits[:2] if (item := excerpt(h, query))],
        "source": "中华佛典宝库 · 谨向历代译经、校勘与整理者致敬",
    }


def pause(until, status=429):
    retry = datetime.fromtimestamp(until, UTC).isoformat()
    return JSONResponse(
        {"error": "Temporarily unavailable", "retryAt": retry},
        status,
        headers={
            "Retry-After": str(max(1, math.ceil(until - time.time()))),
            "Cache-Control": "no-store",
        },
    )


async def serve(request: Request):
    h = request.headers
    if (
        request.url.query
        or "origin" in h
        or h.get("host") != os.environ["HOST"]
        or h.get("content-type", "").split(";")[0].strip().lower() != "application/json"
    ):
        return Response(status_code=400)
    if not all(
        a in h.get("accept", "") for a in ("application/json", "text/event-stream")
    ):
        return Response(status_code=406)
    if (
        h.get("mcp-protocol-version", types.LATEST_PROTOCOL_VERSION)
        not in SUPPORTED_PROTOCOL_VERSIONS
    ):
        return Response(status_code=400)
    try:
        peer = source(h)
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > 4096:
                return Response(status_code=413)
        msg = json.loads(body)
        if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
            return Response(status_code=400)
        method = msg["method"]
        ident = msg.get("id")
        notify = method == "notifications/initialized" and "id" not in msg
        if not notify and (type(ident) not in (str, int) or len(str(ident)) > 128):
            return Response(status_code=400)
        envelope = {"jsonrpc": "2.0", "id": ident}
        json.dumps(envelope, ensure_ascii=False).encode()
    except (KeyError, IndexError, ValueError, RecursionError):
        return Response(status_code=400)
    call = method == "tools/call"
    try:
        async with LOCK, httpx.AsyncClient(trust_env=False, timeout=4) as client:
            retry = await reserve(client, peer, call)
            if retry:
                return pause(retry)
            if notify:
                return Response(status_code=202)
            if method == "initialize":
                version = types.InitializeRequest.model_validate(
                    msg
                ).params.protocolVersion
                result = {
                    "protocolVersion": version
                    if version in SUPPORTED_PROTOCOL_VERSIONS
                    else types.LATEST_PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "Sutra Lens", "version": "1.0"},
                }
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {
                    "tools": [
                        {
                            "name": "research",
                            "description": "查题名用 scope=title。查短引用 scope=text 和经号 work。仅限 2–24 个汉字，不分页。"
                            "《杂阿含经》T02n0099，《金刚经》T08n0235。引用须保留 ref。",
                            "annotations": {"readOnlyHint": True},
                            "inputSchema": Search.model_json_schema(),
                        }
                    ]
                }
            elif call:
                params = msg.get("params")
                if not isinstance(params, dict) or params.get("name") != "research":
                    raise ValueError
                args = Search.model_validate(params.get("arguments"))
                data = await research(client, args)
                result = {
                    "content": [
                        {"type": "text", "text": json.dumps(data, ensure_ascii=False)}
                    ],
                    "structuredContent": data,
                }
            else:
                return JSONResponse(
                    {
                        **envelope,
                        "error": {"code": -32601, "message": "Method not found"},
                    }
                )
            return JSONResponse({**envelope, "result": result})
    except (ValidationError, ValueError):
        return JSONResponse(
            {**envelope, "error": {"code": -32602, "message": "Invalid parameters"}}
        )
    except Exception:  # noqa: BLE001 - fail closed without exposing private errors
        return pause(time.time() + 30, 503)


app = Starlette(routes=[Route("/mcp", serve, methods=["POST"])])
if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8080")),
        access_log=False,
        log_config=None,
        ws="none",
        proxy_headers=False,
    )
