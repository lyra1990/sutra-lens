import json
import re
import sqlite3
import time
from contextlib import closing

from .build import fold
from .editions import LEGACY_VERSION, VERSION

# Cross-references in the heading of T08n0235. A/B are separate witnesses.
DIAMOND = (
    "T08n0235",
    "T08n0236A",
    "T08n0236B",
    "T08n0237",
    "T08n0238",
    "T08n0239",
    "T07n0220C",
)


def connect(path):
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def ref(work, n):
    return f"{work['id']}:{n}@{work['sha256'][:16]}"


def metadata(db, code):
    row = db.execute("select * from works where id=?", (code,)).fetchone()
    if not row:
        raise ValueError(f"Unknown work {code}")
    w = dict(row)
    del w["title_key"]
    w["translation_candidates"] = [
        {"ref": ref(w, n), "text": s}
        for n, s in db.execute(
            "select n,original from lines where work=? order by n limit 120", (code,)
        )
        if re.fullmatch(r"[^。，！？]{2,80}(译|譯)", s.strip())
    ]
    return w


def passage(w, row):
    return {
        "ref": ref(w, row["n"]),
        "text": row["original"],
        "fascicle_candidate": row["fascicle_candidate"],
    }


def context(db, citation, radius):
    match = re.fullmatch(r"([^:@]+):(\d+)(?:@([0-9a-f]{16}))?", citation)
    if not match or not 0 <= radius <= 20:
        raise ValueError("Expected ID:line[@digest] and radius 0..20")
    code, n, digest = match.groups()
    n = int(n)
    w = metadata(db, code)
    if digest and not w["sha256"].startswith(digest):
        raise ValueError("Source digest changed")

    def side(op, order, limit):
        return [
            passage(w, row)
            for row in db.execute(
                f"select * from lines where work=? and n{op}? order by n {order} limit ?",
                (code, n, limit),
            )
        ]

    center = side("=", "asc", 1)
    if not center:
        raise ValueError("No text at this physical line")
    return {
        "work": w,
        "before": side("<", "desc", radius)[::-1],
        "anchor": center[0],
        "after": side(">", "asc", radius),
    }


def search(db, query, scope, exact, work, limit, offset):
    key = fold(query)
    if not query.strip() or (not exact and not key) or len(query) > 512:
        raise ValueError("Enter 1..512 searchable characters")
    value = query if exact else key
    if scope in ("title", "term"):
        table, col = ("works", "title") if scope == "title" else ("terms", "term")
        field = col if exact else col + "_key"
        if work:
            raise ValueError("work filter applies to text only")
        rows = db.execute(
            f"select * from {table} where instr({field},?) order by rowid limit ? offset ?",
            (value, limit, offset),
        )
        return [
            {
                "work": metadata(db, r["id"]) if scope == "title" else dict(r),
                "match": "verbatim" if query in r[col] else "normalized",
            }
            for r in rows
        ]
    if scope != "text":
        raise ValueError("Use title, text or term")
    params = []
    clauses = []
    if work:
        metadata(db, work)
        clauses.append("work=?")
        params.append(work)
    elif len(key) >= 3 and not exact:
        grams = dict.fromkeys(key[i : i + 3] for i in range(len(key) - 2))
        expr = " AND ".join('"' + g.replace('"', '""') + '"' for g in list(grams)[:32])
        clauses.append("rowid in (select rowid from ft where ft match ?)")
        params.append(expr)
    clauses.append("instr(" + ("original" if exact else "normalized") + ",?)")
    sql = (
        "select * from lines where "
        + " and ".join(clauses)
        + " order by rowid limit ? offset ?"
    )
    cache = {}
    results = []
    for r in db.execute(sql, (*params, value, limit, offset)):
        code = r["work"]
        if code not in cache:
            cache[code] = metadata(db, code)
        w = cache[code]
        results.append(
            dict(
                **passage(w, r),
                work=w,
                match="verbatim" if query in r["original"] else "normalized",
            )
        )
    return results


def heading_links(db, w):
    """Conservative subset of Taisho heading references, retaining evidence."""
    if not w["id"].startswith("T"):
        return [], None
    number = re.match(r"\d+", w["number"])
    for n, line in db.execute(
        "select n,original from lines where work=? order by n limit 20", (w["id"],)
    ):
        m = re.match(r"\s*No\.\s*([0-9]+)[a-zA-Z]?\s*\[Nos?\.\s*([^\]]+)\]", line)
        if not m or not number or int(m[1]) != int(number[0]):
            continue
        numbers = set()
        for token in m[2].split(","):
            part = re.fullmatch(r"\s*(\d{1,4})(?:-(\d{1,4}))?\s*", token)
            if part:
                start = int(part[1])
                end = int(part[2] or start)
                if end - start <= 30:
                    numbers.update(range(start, end + 1))
        ids = [
            code
            for code, num in db.execute(
                "select id,number from works where collection=? and id like 'T%' order by id",
                (w["collection"],),
            )
            if (match := re.fullmatch(r"(\d+)[a-zA-Z]?", num))
            and int(match[1]) in numbers
        ]
        return ids, {"ref": ref(w, n), "text": line}
    return [], None


def related(db, code):
    w = metadata(db, code)
    links, evidence = heading_links(db, w)
    if code in DIAMOND:
        ids = DIAMOND
        reason = "T08n0235 heading cross-references. Check section 9 only in T07n0220C. A/B may share a translator."
    elif links:
        ids = links
        reason = "Heading cross-references, simple numbers and ranges only. Verify the relation manually."
    else:
        ids = [
            r[0]
            for r in db.execute(
                "select id from works where title_key=(select title_key from works where id=?)",
                (code,),
            )
        ]
        reason = "Same normalized title only. May include duplicate, split or unrelated works."
    return {
        "work": w,
        "basis": reason,
        "heading": evidence,
        "candidates": [
            metadata(db, i)
            for i in ids
            if i != code
            and db.execute("select 1 from works where id=?", (i,)).fetchone()
        ],
    }


def run(
    path,
    action,
    query="",
    work="",
    scope="text",
    exact=False,
    limit=5,
    offset=0,
    radius=2,
    other="",
    *,
    timeout=None,
):
    """Read local index. stats: coverage. search: query, scope text/title/term,
    optional exact literal mode, work ID (text only), limit 1..50 and offset.
    info or related: work ID. context: query is citation. compare: query and
    other are independently chosen citations, radius 0..20, no alignment."""
    with closing(connect(path)) as db:
        if timeout is not None:
            deadline = time.monotonic() + timeout
            db.set_progress_handler(lambda: time.monotonic() >= deadline, 10000)
        if action == "stats":
            report = json.loads(db.execute("select report from stats").fetchone()[0])
            if report.get("version") == LEGACY_VERSION:
                report["version"] = VERSION
            return report
        if action == "search":
            if not 1 <= limit <= 50 or offset < 0:
                raise ValueError("limit 1..50, offset >= 0")
            hits = search(db, query, scope, exact, work, limit + 1, offset)
            return {
                "hits": hits[:limit],
                "next_offset": offset + limit if len(hits) > limit else None,
            }
        if action == "info":
            return metadata(db, work)
        if action == "related":
            return related(db, work)
        if action == "context":
            return context(db, query, radius)
        if action == "compare":
            return {
                "left": context(db, query, radius),
                "right": context(db, other, radius),
                "aligned": False,
            }
        raise ValueError("Unknown action")
