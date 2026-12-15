"""Portable, per-collection text bundles and static reading trees."""

import hashlib
import json
import re
import tempfile
import urllib.request
from contextlib import ExitStack
from html import escape
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .build import build, catalog, members

VERSION = "中华佛典宝库 · 历代佛教藏经 · 201607220119"
# Keep reading packages produced by the original release.
LEGACY_VERSION = ".".join(map(str, (14, 2)))
CODES = "TXJACFGKLMPSUNB"
COUNTS = dict(
    zip(
        CODES,
        (3019, 1233, 287, 12, 11, 27, 6, 10, 26, 1, 20, 2, 3, 83, 169),
        strict=True,
    )
)
CATALOG_HASH = "f17f591ba232ab76b288d63a60dcc6a9ed7303651eee003190484bffa90db373"
FORMAT = "sutra-lens/1"
DEMO_URL = "https://github.com/lyra1990/sutra-lens/releases/download/v0.2.1/"
DEMO_HASH = "569e3094d15b70cf44d86bc61c1a955680e733cb739b434ad2a96a30f800f879"
MAX = 16 << 20


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode()


def store(archive, name, raw):
    info = ZipInfo(name)
    info.create_system = 3
    archive.writestr(info, raw, compress_type=ZIP_DEFLATED, compresslevel=2)


def export(root, out, demo=False):
    if (root / "foreader2/fodian").is_dir():
        root /= "foreader2/fodian"
    if out.resolve().is_relative_to(root.resolve()):
        raise ValueError("Choose an output outside the source tree")
    if not demo and digest((root / "toc.xml").read_bytes()) != CATALOG_HASH:
        raise ValueError(
            "Expected the 历代佛教藏经 catalog (build 201607220119). Use build for other editions."
        )
    items = catalog(root)
    if demo and set(items) != {"d01n0001.txt", "d01n0002.txt"}:
        raise ValueError("Expected the supplied demo catalog")
    version = "demo-2" if demo else VERSION
    codes = "D" if demo else CODES
    out.mkdir(parents=True, exist_ok=False)
    packs = out / "agent"
    packs.mkdir()
    rows = {c: [] for c in codes}
    seen = set()
    with ExitStack() as stack:
        archives = {
            c: stack.enter_context(
                ZipFile(packs / f"{c}.zip", "x", ZIP_DEFLATED, compresslevel=2)
            )
            for c in codes
        }
        for p in sorted(root.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in (".7z", ".txt"):
                continue
            for name, raw in members(p):
                key = name.lower()
                if key in seen or not re.fullmatch(r"[a-z]\d+n[a-z0-9]+\.txt", key):
                    raise ValueError(name)
                seen.add(key)
                dirs, label, canonical = items.pop(key, ([], "", name))
                code = canonical[:-4]
                c = code[0]
                if (demo and not dirs) or c not in codes or len(raw) > MAX:
                    raise ValueError(name)
                raw.decode("utf-8-sig")
                rec = {
                    "id": code,
                    "dirs": dirs,
                    "label": label,
                    "source": p.relative_to(root).as_posix(),
                    "member": name,
                    "sha256": digest(raw),
                }
                rows[c].append(rec)
                store(archives[c], code + ".txt", raw)
                write_text(out / "read", rec, raw)
        if items or any(len(rows[c]) != (2 if demo else COUNTS[c]) for c in codes):
            raise ValueError("Incomplete source catalog or collection set")
        for c, z in archives.items():
            store(
                z,
                "catalog.json",
                encode({"version": version, "collection": c, "works": rows[c]}),
            )
    entries = {}
    for c in codes:
        with (packs / f"{c}.zip").open("rb") as f:
            entries[c] = {
                "count": len(rows[c]),
                "sha256": hashlib.file_digest(f, "sha256").hexdigest(),
                "bytes": f.tell(),
            }
    manifest = encode({"format": FORMAT, "version": version, "packages": entries})
    (packs / "manifest.json").write_bytes(manifest)
    (packs / "SHA256SUMS").write_text(
        digest(manifest)
        + "  manifest.json\n"
        + "".join(f"{e['sha256']}  {c}.zip\n" for c, e in entries.items()),
        encoding="utf8",
    )
    navigation(out / "read", rows, demo)
    return {
        "manifest": digest(manifest),
        "counts": {c: len(v) for c, v in rows.items()},
    }


def write_text(root, r, raw):
    code = r["id"]
    dirs = r["dirs"]
    volume, number = code.split("n", 1)
    category = " · ".join(dirs[1:-1]) or ("未分部" if dirs else "未编目")
    title = r["label"].removeprefix(number).removeprefix(".txt-").strip() or code

    def clean(s):
        return re.sub(r"[^\w一-龥.-]", "_", s)[:52]

    path = Path(code[0], clean(category), volume, code + "-" + clean(title) + ".txt")
    r["path"] = path.as_posix()
    dest = root / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as f:
        f.write(raw)


def navigation(root, rows, demo):
    pages = {}
    for c, books in rows.items():
        name = next(r["dirs"][0] for r in books if r["dirs"])
        for r in sorted(books, key=lambda x: x["path"]):
            path = Path(r["path"])
            dirs = r["dirs"]
            labels = [
                c + " · " + name,
                " · ".join(dirs[1:-1]) or ("未分部" if dirs else "未编目"),
                path.parent.name,
                r["id"] + "　" + (r["label"] or "未编目"),
            ]
            base = Path()
            for part, label in zip(path.parts, labels, strict=True):
                pages.setdefault(base, {})[part] = label
                base /= part
    (root / "locations.json").write_bytes(encode(rows))
    for base, links in pages.items():
        title = (
            ("Sutra Lens · 自编检索练习" if demo else "Sutra Lens · 历代佛教藏经")
            if not base.parts
            else pages[base.parent][base.name]
        )
        md = ["# " + title, ""]
        html = [
            '<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'
            + escape(title)
            + "</title><style>body{max-width:44rem;margin:6vh auto;padding:0 5%;background:#faf8f1;color:#362e25;font:18px/1.8 serif}a{color:#864122}li{padding:.35em;border-bottom:1px solid #ddd6c5}ul{list-style:none;padding:0}</style><main><h1>"
            + escape(title)
            + "</h1>"
        ]
        if base.parts:
            md += ["[上一级](../README.md)", ""]
            html += ['<a href="../index.html">上一级</a>']
        else:
            note = (
                "自编演示 · MIT"
                if demo
                else "中华佛典宝库 · 历代佛教藏经 · 构建 201607220119 · 本地阅读，未确认再分发许可"
            )
            md += [note, "", "[来源与 SHA-256](locations.json)", ""]
            html += ["<p>" + note + '</p><a href="locations.json">来源与 SHA-256</a>']
        html += ["<ul>"]
        for part, label in sorted(links.items()):
            leaf = part.endswith(".txt")
            md.append(f"- [{label}]({part}" + ("" if leaf else "/README.md") + ")")
            html.append(
                '<li><a href="'
                + part
                + ("" if leaf else "/index.html")
                + '">'
                + escape(label)
                + "</a></li>"
            )
        (root / base / "README.md").write_text("\n".join(md) + "\n", encoding="utf8")
        (root / base / "index.html").write_text(
            "\n".join(html + ["</ul></main></html>"]), encoding="utf8"
        )


def transfer(folder, name, dest, limit):
    if folder is None:
        stream = urllib.request.urlopen(DEMO_URL + name, timeout=60)
    else:
        stream = (folder / name).open("rb")
    with stream, dest.open("xb") as f:
        if folder is None and not stream.url.startswith("https://"):
            raise ValueError("HTTPS required")
        while chunk := stream.read(1 << 20):
            limit -= len(chunk)
            if limit < 0:
                raise ValueError("Oversized file")
            f.write(chunk)
    with dest.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def unpack(path, root, c, version, count, records):
    with ZipFile(path) as z:
        names = z.namelist()
        if (
            len(names) != count + 1
            or len(set(names)) != len(names)
            or any(
                i.file_size > MAX or i.compress_type != ZIP_DEFLATED
                for i in z.infolist()
            )
            or sum(i.file_size for i in z.infolist()) > 2 << 30
        ):
            raise ValueError("Invalid ZIP inventory")
        data = json.loads(z.read("catalog.json"))
        if (
            data["version"] != version
            or data["collection"] != c
            or len(data["works"]) != count
        ):
            raise ValueError("Package version or count mismatch")
        for r in data["works"]:
            code = r["id"]
            name = code + ".txt"
            if (
                not re.fullmatch(c + r"[0-9]+n[A-Za-z0-9]{1,32}", code)
                or name.lower() in records
                or r["member"].lower() != name.lower()
                or not isinstance(r["dirs"], list)
                or not all(isinstance(d, str) for d in r["dirs"])
                or not isinstance(r["label"], str)
                or not isinstance(r["source"], str)
            ):
                raise ValueError("Invalid work identifier")
            raw = z.read(name)
            if digest(raw) != r["sha256"]:
                raise ValueError("Text digest mismatch")
            with (root / name).open("xb") as f:
                f.write(raw)
            records[name.lower()] = r


def install(target, folder=None, selection="T", demo=False, sha256=None):
    if target.exists():
        raise ValueError("Database exists. Choose another --db")
    if folder is None and not demo:
        raise ValueError(
            "《历代佛教藏经》未提供公开下载。请用 --from 指定本地 agent 目录。"
        )
    version = "demo-2" if demo else VERSION
    codes = "D" if demo else CODES
    selected = codes if selection == "all" or demo else selection.upper().split(",")
    if not set(selected) <= set(codes) or len(set(selected)) != len(selected):
        raise ValueError("Unknown or duplicate collection")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        root = Path(tmp)
        manifest = root / "manifest.json"
        actual = transfer(folder, manifest.name, manifest, 65536)
        if (folder is None and actual != DEMO_HASH) or (sha256 and actual != sha256):
            raise ValueError("Manifest digest mismatch")
        if folder is not None and not sha256:
            with (folder / "SHA256SUMS").open("rb") as f:
                if f.readline(128) != f"{actual}  manifest.json\n".encode():
                    raise ValueError("Manifest digest mismatch")
        data = json.loads(manifest.read_bytes())
        accepted = (version,) if demo else (version, LEGACY_VERSION)
        if (
            data["format"] != FORMAT
            or data["version"] not in accepted
            or set(data["packages"]) != set(codes)
        ):
            raise ValueError("Unsupported or incomplete manifest")
        records = {}
        for c in selected:
            entry = data["packages"][c]
            path = root / f"{c}.zip"
            if (
                entry["count"] != (2 if demo else COUNTS[c])
                or not 0 < entry["bytes"] <= 512 << 20
            ):
                raise ValueError("Invalid package size")
            if (
                transfer(folder, path.name, path, entry["bytes"]) != entry["sha256"]
                or path.stat().st_size != entry["bytes"]
            ):
                raise ValueError("Package digest mismatch")
            unpack(path, root, c, data["version"], entry["count"], records)
            path.unlink()
        metadata = {
            "version": version,
            "selected": list(selected),
            "manifest_sha256": actual,
        }
        return build(root, target, bundle={"records": records, "metadata": metadata})
