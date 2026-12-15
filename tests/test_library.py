import shutil
import subprocess
from pathlib import Path

import pytest

from sutra_lens.build import build
from sutra_lens.library import run

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


@pytest.fixture
def library(tmp_path):
    db = tmp_path / "非 ASCII #.sqlite"
    build(EXAMPLES / "demo", db, EXAMPLES / "terms.tsv")
    return db


def test_coverage(library):
    stats = run(library, "stats")
    assert stats["lines"] == 9
    assert stats["catalog"] == stats["matched"] == 2
    assert (
        run(library, "search", "雜阿含經", scope="term")["hits"][0]["work"]["source"]
        == "自编练习词表"
    )
    assert len(run(library, "search", "杂阿含经", scope="title")["hits"]) == 2


def test_modes(library):
    q = "查大正藏雜阿含經先核對經號"
    assert not run(library, "search", q, exact=True)["hits"]
    hit = run(library, "search", q)["hits"][0]
    assert hit["match"] == "normalized"
    assert hit["text"] == "　　查大正藏《杂阿含经》，先核对经号。"
    assert (
        run(library, "search", "查大正藏《杂阿含经》，", exact=True)["hits"][0]["match"]
        == "verbatim"
    )
    assert not run(library, "search", "查大正藏长阿含经")["hits"]
    assert not run(library, "search", "号。同名")["hits"]
    assert len(run(library, "search", "查大正藏", work="D01n0002")["hits"]) == 1
    assert run(library, "search", "查大正藏", limit=1)["next_offset"] == 1
    assert len(run(library, "search", "查大正藏", offset=1)["hits"]) == 2


def test_context(library):
    hit = run(library, "search", "先核对经号")["hits"][0]
    ctx = run(library, "context", hit["ref"], radius=1)
    assert ctx["before"][0]["ref"].startswith("D01n0001:2@")
    assert ctx["after"][0]["text"].strip().startswith("同名")
    assert run(library, "related", work="D01n0001")["candidates"][0]["id"] == "D01n0002"
    assert not run(library, "compare", hit["ref"], other="D01n0002:3")["aligned"]
    with pytest.raises(ValueError):
        run(library, "context", "D01n0001:3")


def test_revision(library, tmp_path):
    root = shutil.copytree(EXAMPLES / "demo", tmp_path / "copy")
    ref = run(library, "search", "先核对经号")["hits"][0]["ref"]
    build(root, library)
    assert run(library, "context", ref)["anchor"]["ref"] == ref
    (root / "D/D01n0002.txt").unlink()
    (root / "D/D01n0001.txt").write_text("修订", encoding="utf8")
    assert build(root, library)["missing"] == ["d01n0002.txt"]
    with pytest.raises(ValueError, match="digest"):
        run(library, "context", ref)
    (root / "D/D01n0001.txt").write_bytes(b"\xff")
    with pytest.raises(UnicodeDecodeError):
        build(root, library)
    assert run(library, "search", "修订")["hits"]


def test_archive(tmp_path):
    exe = shutil.which("7zz") or shutil.which("7z")
    if not exe:
        pytest.skip("needs 7-Zip")
    shutil.copy(EXAMPLES / "demo/toc.xml", tmp_path)
    subprocess.run(
        [exe, "a", str(tmp_path / "D.7z"), "D01n0001.txt", "D01n0002.txt"],
        cwd=EXAMPLES / "demo/D",
        check=True,
    )
    assert build(tmp_path, tmp_path / "db")["matched"] == 2


def test_numbered_references(tmp_path):
    (tmp_path / "toc.xml").write_text(
        '<TOC><BOOK NAME="demo"><DIR NAME="T01">'
        + "".join(
            f'<ITEM FILE="T01n000{i}.txt">000{i}练习{i}</ITEM>' for i in range(1, 5)
        )
        + "</DIR></BOOK></TOC>",
        encoding="utf8",
    )
    for i in range(1, 5):
        (tmp_path / f"T01n000{i}.txt").write_text(
            f"No. {i} [Nos. 2-3, 4(2)]", encoding="utf8"
        )
    db = tmp_path / "db"
    build(tmp_path, db)
    results = run(db, "related", work="T01n0001")
    assert [r["number"] for r in results["candidates"]] == ["0002", "0003"]
    assert results["heading"]["ref"].startswith("T01n0001:1@")


def test_protect_unrelated_file(tmp_path):
    target = tmp_path / "notes"
    target.write_bytes(b"keep me")
    with pytest.raises(Exception, match="not a database|unrelated"):
        build(EXAMPLES / "demo", target)
    assert target.read_bytes() == b"keep me"
