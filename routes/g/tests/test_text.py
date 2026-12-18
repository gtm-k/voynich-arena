"""The parser keeps the words of arena.core.ivtff and adds the kind of each gap."""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from arena.core.ivtff import read_pages
from routes.g.text import ALPHABET, CERTAIN, GAP, UNCERTAIN, GLine, collapse, load, merge_uncertain, split_line, stream

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize(("raw", "words", "gaps"), [
    ("<%>sory.or,y<!a.b>.dan<$>", ("sory", "or", "y", "dan"), (CERTAIN, UNCERTAIN, CERTAIN)),
    ("dam<->sochey<~>dar", ("dam", "sochey", "dar"), (GAP, GAP)),
    ("<->dam.,or.<->,y", ("dam", "or", "y"), (CERTAIN, GAP)),
    ("oteo[s:r],ro[l,y:@194;]y.@130;tol.{c'y}", ("oteos", "rol", "yy", "?tol", "cy"),
     (UNCERTAIN, UNCERTAIN, CERTAIN, CERTAIN)),
    ("<!only a note>", (), ()),
])
def test_split_line(raw: str, words: tuple[str, ...], gaps: tuple[str, ...]) -> None:
    assert split_line(raw) == (words, gaps)


def test_words_agree_with_the_shared_reader() -> None:
    """On the real file, so that no line is cut in another way than in the other routes."""
    for page in read_pages(ROOT / "data" / "open" / "text" / "ZL3b-n.txt"):
        for line in page.lines:
            words, gaps = split_line(line.raw)
            assert list(words) == line.words(), line.num
            assert len(gaps) == max(len(words) - 1, 0)


def test_load_takes_open_paragraph_lines_and_ends_runs_at_paragraphs() -> None:
    lines = load(ROOT)
    assert len(lines) > 3000
    assert {ln.split for ln in lines} == {"fit", "validation"}
    assert not {ln.sheet for ln in lines if ln.split == "fit"} & {ln.sheet for ln in lines if ln.split != "fit"}
    assert {ln.label for ln in lines if ln.page == "f1r"} == {"T/A"}  # its sheet counts as H/A
    first = [ln for ln in lines if ln.page == "f1r"]
    assert first[0].runs_on and not first[5].runs_on  # line 6 ends the first paragraph
    for here, after in zip(lines, [*lines[1:], None], strict=True):
        assert not here.runs_on or (after is not None and after.page == here.page)
    assert set("".join(map(stream, lines))) <= set(ALPHABET)


def test_streams_and_merging() -> None:
    line = GLine("S", "p", "H/A", "H/A", "A", "1", "fit", ("chor", "y", "dain", "ol"), (UNCERTAIN, CERTAIN, GAP), False)
    assert stream(line) == "chor,y.dain.ol\n"
    merged = merge_uncertain([line])[0]
    assert (merged.words, merged.gaps) == (("chory", "dain", "ol"), (CERTAIN, GAP))
    assert collapse([line])[0].words == ("Cor", "y", "daI", "ol")


def test_route_g_uses_no_judge_and_no_language_model() -> None:
    """A limited check: it reads the import statements only. It finds a slip, not a hidden way around it.
    One name is allowed, in one file: make_negative writes the texts without meaning and gives no score."""
    for path in (ROOT / "routes" / "g").glob("*.py"):
        names: set[str] = set()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names |= {a.name for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                names |= {f"{node.module}.{a.name}" for a in node.names}
        if path.name == "restart_made.py":
            names.discard("arena.controls.negatives.make_negative")
        assert not [n for n in names if re.match(r"arena\.(judge|lang|runner|controls)\b", n)], path.name
