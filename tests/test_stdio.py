import asyncio
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from sutra_lens.build import build


async def check(db, work, query):
    params = StdioServerParameters(command="sutra-lens", args=["--db", str(db), "mcp"])
    async with stdio_client(params) as (r, w), ClientSession(r, w) as client:
        init = await client.initialize()
        assert init.serverInfo.name == "Sutra Lens"
        assert [t.name for t in (await client.list_tools()).tools] == ["research"]
        result = await client.call_tool(
            "research",
            {"action": "search", "work": work, "query": query, "exact": True},
        )
        assert not result.isError
        hit = result.structuredContent["hits"][0]
        assert query in hit["text"]
        ctx = await client.call_tool(
            "research", {"action": "context", "query": hit["ref"]}
        )
        assert ctx.structuredContent["anchor"]["text"] == hit["text"]
        print(init.protocolVersion, hit["ref"])


def test_stdio(tmp_path):
    db = tmp_path / "demo.db"
    build(Path(__file__).resolve().parents[1] / "examples/demo", db)
    asyncio.run(check(db, "D01n0001", "查大正藏"))
