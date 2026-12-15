import argparse
import json
import os
import shutil
import sqlite3
from pathlib import Path
from typing import Any
from zipfile import BadZipFile

from .build import DEFAULT, build
from .editions import export, install
from .library import run


def make_server(path, *, runner=run, **settings):
    from mcp.server.fastmcp import FastMCP

    server = FastMCP("Sutra Lens", **settings)

    @server.tool(description=run.__doc__)
    def research(
        action: str,
        query: str = "",
        work: str = "",
        scope: str = "text",
        exact: bool = False,
        limit: int = 5,
        offset: int = 0,
        radius: int = 2,
        other: str = "",
    ) -> dict[str, Any]:
        return runner(
            path, action, query, work, scope, exact, limit, offset, radius, other
        )

    return server


def serve(path):
    make_server(path).run(transport="stdio")


def main():
    p = argparse.ArgumentParser(prog="sutra-lens")
    p.add_argument("--db", type=Path, default=os.getenv("SUTRA_LENS_DB", DEFAULT))
    commands = p.add_subparsers(dest="action", required=True)
    create = commands.add_parser("build")
    create.add_argument("root", type=Path)
    create.add_argument("--glossary", type=Path)
    create.add_argument("--replace", action="store_true")
    make = commands.add_parser(
        "export", help="Create reading tree and local agent packages"
    )
    make.add_argument("root", type=Path)
    make.add_argument("out", type=Path)
    make.add_argument(
        "--demo", action="store_true", help="Only for the supplied search tutorial"
    )
    setup = commands.add_parser(
        "setup", help="Build a new database from verified packages"
    )
    setup.add_argument("--from", dest="folder", type=Path, help="Local agent directory")
    choice = setup.add_mutually_exclusive_group()
    choice.add_argument(
        "--collections", help="T (default), all or comma-separated codes"
    )
    choice.add_argument(
        "--demo",
        action="store_true",
        help="Use the search tutorial from Releases or --from",
    )
    setup.add_argument("--sha256", help="Expected manifest SHA-256")
    commands.add_parser("mcp")
    commands.add_parser("stats")
    commands.add_parser("install-skill").add_argument("skills_dir", type=Path)
    for action in ("info", "related"):
        commands.add_parser(action).add_argument("work")
    for action in ("context", "compare"):
        c = commands.add_parser(action)
        c.add_argument("query", metavar="CITATION")
        if action == "compare":
            c.add_argument("other", metavar="OTHER_CITATION")
        c.add_argument("--radius", type=int, default=2)
    search = commands.add_parser("search")
    search.add_argument("query")
    search.add_argument("--scope", choices=["text", "title", "term"], default="text")
    search.add_argument("--exact", action="store_true")
    search.add_argument("--work")
    search.add_argument("--limit", type=int, default=5)
    search.add_argument("--offset", type=int, default=0)
    args = p.parse_args()
    opts = vars(args).copy()
    path = opts.pop("db").expanduser()
    try:
        if args.action == "mcp":
            return serve(path)
        if args.action == "install-skill":
            dest = args.skills_dir.expanduser() / "sutra-lens"
            dest.mkdir(parents=True, exist_ok=False)
            shutil.copyfile(Path(__file__).with_name("SKILL.md"), dest / "SKILL.md")
            print(dest)
            return
        if args.action == "export":
            result = export(args.root, args.out, args.demo)
        elif args.action == "setup":
            result = install(
                path, args.folder, args.collections or "T", args.demo, args.sha256
            )
        elif args.action == "build":
            if path.exists() and not args.replace:
                p.error("Database exists. Choose another --db or use build --replace")
            result = build(args.root, path, args.glossary)
        else:
            result = run(path, **opts)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (BadZipFile, KeyError, TypeError, AttributeError, EOFError) as e:
        p.error(f"Malformed input: {e}")
    except (OSError, ValueError, sqlite3.Error, RuntimeError) as e:
        p.error(str(e))
