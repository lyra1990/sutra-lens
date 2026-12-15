import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pytest

from sutra_lens.editions import digest, export, install
from sutra_lens.library import run

ROOT = Path(__file__).resolve().parents[1] / "examples/demo"


@pytest.fixture
def packs(tmp_path):
    dest = tmp_path / "edition"
    export(ROOT, dest, demo=True)
    return dest / "agent"


def test_roundtrip(packs, tmp_path):
    target = tmp_path / "library"
    report = install(target, packs, demo=True)
    assert report["matched"] == 2 and report["version"] == "demo-2"
    hit = run(target, "search", "杂阿含经")["hits"][0]
    assert run(target, "context", hit["ref"])["anchor"]["text"] == hit["text"]
    for row in json.loads((packs.parent / "read/locations.json").read_bytes())["D"]:
        raw = (ROOT / row["source"]).read_bytes()
        assert (packs.parent / "read" / row["path"]).read_bytes() == raw
        assert run(target, "info", work=row["id"])["sha256"] == digest(raw)
    with pytest.raises(ValueError, match="exists"):
        install(target, packs, demo=True)


def test_damage(packs, tmp_path):
    db = tmp_path / "index"
    with pytest.raises(ValueError, match="公开下载"):
        install(db)
    with pytest.raises(ValueError, match="manifest|Manifest"):
        install(db, packs)
    with pytest.raises(ValueError, match="Manifest digest"):
        install(db, packs, demo=True, sha256="wrong")
    (packs / "D.zip").write_bytes(b"broken")
    with pytest.raises(ValueError, match="Package digest"):
        install(db, packs, demo=True)
    assert not db.exists()


def test_unsafe_id(packs, tmp_path):
    path = packs / "D.zip"
    with ZipFile(path) as z:
        content = {name: z.read(name) for name in z.namelist()}
    content["catalog.json"] = content["catalog.json"].replace(b"D01n0001", b"../escape")
    with ZipFile(path, "w", ZIP_DEFLATED) as z:
        for name, data in content.items():
            z.writestr(name, data)
    manifest = packs / "manifest.json"
    data = json.loads(manifest.read_bytes())
    data["packages"]["D"].update(
        bytes=path.stat().st_size, sha256=digest(path.read_bytes())
    )
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="identifier"):
        install(tmp_path / "db", packs, demo=True, sha256=digest(manifest.read_bytes()))
    assert not (tmp_path / "escape.txt").exists()


def test_reading_example_matches_export(packs):
    read = packs.parent / "read"
    example = ROOT.parent / "reading"
    for path in read.rglob("*"):
        if path.is_file():
            assert path.read_bytes() == (example / path.relative_to(read)).read_bytes()


def test_legacy_stats_preserve_index(packs, tmp_path):
    import sqlite3

    from sutra_lens.editions import LEGACY_VERSION, VERSION

    db = tmp_path / "index"
    report = install(db, packs, demo=True)
    report["version"] = LEGACY_VERSION
    with sqlite3.connect(db) as conn:
        conn.execute("update stats set report = ?", (json.dumps(report),))
    conn.close()
    before = db.read_bytes()
    assert run(db, "stats") == dict(report, version=VERSION)
    assert db.read_bytes() == before
