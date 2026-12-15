import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_reader_entry_points():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    intro = readme.split("\n## ", 1)[0]
    assert intro.split("\n\n")[1] == "查阅汉文佛典，核对原文与出处，对读不同译本。"
    assert "[我想读经](#我想读经)" in intro
    assert "[让 AI 帮我查经](#让-ai-帮我查经)" in intro
    assert "历代翻译、校勘、整理与传承这些典籍的大德" in readme


def test_no_personal_ownership_of_texts():
    possessive = re.compile(
        r"(?:自己|你|您|我|个人)的(?:本地|电子|汉文|佛教)*(?:佛典|经文|经典|藏经|资料)"
        r"|\b(?:your|my|our|their) (?:own )?(?:(?:Chinese|Buddhist|digital|local) )*"
        r"(?:texts?|scriptures?|sutras?|canon|collection|edition|material)\b",
        re.IGNORECASE,
    )
    for name in (
        "README.md",
        "QUICKSTART.md",
        "EDITIONS.md",
        "sutra_lens/SKILL.md",
        "sutra_lens/editions.py",
        "examples/reading/README.md",
        "examples/reading/index.html",
    ):
        assert not possessive.search((ROOT / name).read_text(encoding="utf-8")), name
