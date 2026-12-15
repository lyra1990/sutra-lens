"""Import trusted local UTF-8 collections. Never extract members to disk."""

import csv
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
import zlib
from contextlib import closing
from pathlib import Path

import opencc

DEFAULT = Path.home() / ".local/share/sutra-lens/library.sqlite3"
TABLE = {}
for line in (
    (Path(opencc.__file__).parent / "dictionary/TSCharacters.txt")
    .read_text("utf8")
    .splitlines()
):
    src, dst, *_ = line.split()
    TABLE[ord(src)] = dst
TABLE.update(str.maketrans("爲衆羣囘裏峯脩", "为众群回里峰修"))
TABLE.update(
    {
        n: None
        for n in range(65536)
        if unicodedata.category(chr(n))[0] in "PZ" or chr(n).isspace()
    }
)


def fold(s):
    return unicodedata.normalize("NFKC", s).lower().translate(TABLE)


def members(path):
    if path.suffix.lower() == ".txt":
        yield path.name, path.read_bytes()
        return
    exe = shutil.which("7zz") or shutil.which("7z")
    if not exe:
        raise RuntimeError("Install 7zz or 7z on PATH")

    def run(*args):
        return subprocess.check_output(
            [exe, *args, str(path)], stdin=subprocess.DEVNULL
        )

    listing = run("l", "-slt").decode("utf8").split("----------\n", 1)[1]
    raw = run("x", "-so")
    pos = 0
    for block in listing.strip().split("\n\n"):
        info = dict(row.split(" = ", 1) for row in block.splitlines() if " = " in row)
        size = int(info["Size"])
        part = raw[pos : pos + size]
        pos += size
        if size and zlib.crc32(part) != int(info["CRC"], 16):
            raise ValueError(f"Member order or CRC mismatch: {path.name}")
        if info["Path"].lower().endswith(".txt"):
            yield info["Path"].split("/")[-1], part
    if pos != len(raw):
        raise ValueError(path.name)


def catalog(root):
    items = {}

    def visit(node, names):
        if node.tag == "ITEM":
            key = node.attrib["FILE"].lower()
            if key in items:
                raise ValueError(f"Duplicate catalog filename {key}")
            items[key] = (names, (node.text or "").strip(), node.attrib["FILE"])
        else:
            for child in node:
                visit(child, names + [node.attrib.get("NAME", "")])

    for book in ET.parse(root / "toc.xml").findall("BOOK"):
        visit(book, [])
    return items


def paragraphs(text):
    # Non-empty physical lines, including headings. Preserve indentation.
    fascicle = None
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        if len(line) <= 70 and re.search(
            r"卷第?[一二三四五六七八九十百千零〇0-9上中下]+[（(]?.{0,8}$", line.strip()
        ):
            fascicle = line.strip()
        yield n, fascicle, line, fold(line)


def populate(db, root, glossary, bundle=None):
    if bundle:
        items = {
            k: (r["dirs"], r["label"], r["id"] + ".txt")
            for k, r in bundle["records"].items()
            if r["dirs"]
        }
    else:
        items = catalog(root)
    total = len(items)
    db.executescript("""
    pragma journal_mode=off;
    pragma synchronous=off;
    pragma cache_size=-131072;
    create table works(id text primary key, collection, volume, number, category,
        title, catalog_label, credit_candidate, genre_inferred, source, member, sha256, title_key);
    create table lines(work, n integer, fascicle_candidate, original, normalized);
    create table terms(term, definition, source, term_key);
    create table stats(report);
    """)
    if glossary:
        with glossary.open(encoding="utf-8-sig", newline="") as f:
            for term, definition, source in csv.reader(f, delimiter="\t"):
                db.execute(
                    "insert into terms values(?,?,?,?)",
                    (term, definition, source, fold(term)),
                )
    extra, empty = [], []
    paths = sorted(
        p
        for p in root.rglob("*")
        if p.is_file()
        and (
            p.suffix.lower() == ".7z"
            or p.name.lower() in (bundle["records"] if bundle else items)
        )
    )
    for idx, path in enumerate(paths, 1):
        if not bundle or idx % 100 == 1:
            print(idx, len(paths), path.name, file=sys.stderr, flush=True)
        for filename, raw in members(path):
            key = filename.lower()
            source = path.relative_to(root).as_posix()
            if bundle:
                record = bundle["records"][key]
                source, filename = record["source"], record["member"]
            if key not in items:
                extra.append(filename)
            names, label, canonical = items.pop(key, ([], "", filename))
            code = Path(canonical).stem
            volume, _, number = code.partition("n")
            title = label.removeprefix(number).removeprefix(".txt-").strip() or code
            text = raw.decode("utf-8-sig")
            if not text.strip():
                empty.append(code)
            credit = next(
                (
                    s.strip()
                    for s in text.splitlines()[:14]
                    if re.fullmatch(
                        r"[^。，！？]{2,60}(?:译|譯|撰|述|集|造|疏|编|編)", s.strip()
                    )
                ),
                None,
            )
            genre = next(
                (
                    g
                    for pattern, g in [
                        ("疏|钞|注|解|义记", "注疏"),
                        ("论", "论"),
                        ("律", "律"),
                        ("经", "经"),
                    ]
                    if re.search(pattern, fold(title))
                ),
                "未定",
            )
            db.execute(
                "insert into works values(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    code,
                    names[0] if names else None,
                    volume,
                    number,
                    "/".join(names[1:-1]),
                    title,
                    label,
                    credit,
                    genre,
                    source,
                    filename,
                    hashlib.sha256(raw).hexdigest(),
                    fold(title),
                ),
            )
            db.executemany(
                "insert into lines values(?,?,?,?,?)",
                ((code, *r) for r in paragraphs(text)),
            )
        db.commit()
    print("Indexing", file=sys.stderr)
    db.executescript("""
    create unique index location on lines(work,n);
    create virtual table ft using fts5(normalized,content=lines, tokenize='trigram',detail=none);
    insert into ft(ft) values('rebuild');
    """)
    report = {
        "catalog": total,
        "matched": total - len(items),
        "missing": sorted(items),
        "uncatalogued": extra,
        "empty": empty,
        "lines": db.execute("select count(*) from lines").fetchone()[0],
        "collections": dict(
            db.execute("select collection,count(*) from works group by collection")
        ),
        "terms": db.execute("select count(*) from terms").fetchone()[0],
    }
    if bundle:
        if items or db.execute("select count(*) from works").fetchone()[0] != len(
            bundle["records"]
        ):
            raise ValueError("Incomplete package import")
        report.update(bundle["metadata"])
    db.execute("insert into stats values(?)", (json.dumps(report, ensure_ascii=False),))
    db.commit()
    return report


def build(root, target, glossary=None, *, bundle=None):
    root = root.resolve()
    if (root / "foreader2/fodian/toc.xml").exists():
        root /= "foreader2/fodian"
    if target.exists():
        with closing(
            sqlite3.connect(target.resolve().as_uri() + "?mode=ro", uri=True)
        ) as old:
            tables = {
                row[0]
                for row in old.execute(
                    "select name from sqlite_master where type='table'"
                )
            }
            if not {"works", "lines", "stats", "terms", "ft"} <= tables:
                raise ValueError("Refusing to replace an unrelated file")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / "stage"
        db = sqlite3.connect(stage)
        try:
            report = populate(db, root, glossary, bundle)
            if target.exists() and not report["matched"]:
                raise ValueError("Refusing to replace database without a catalog match")
        finally:
            db.close()
        stage.chmod(0o600)
        if bundle:
            os.link(stage, target)
        else:
            os.replace(stage, target)
    return report
