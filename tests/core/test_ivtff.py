from __future__ import annotations

from pathlib import Path

import pytest

from arena.core import ivtff

HEAD = "#=IVTFF Eva- 2.0 M 5\n# comment\n<f1r>      <! $Q=A $B=1 $I=T $L=A $H=@ $X=V>\n"


def parse(tmp_path: Path, body: str, head: str = HEAD) -> list[ivtff.Page]:
    p = tmp_path / "t.txt"
    p.write_text(head + body, encoding="utf-8")
    return ivtff.read_pages(p)


def words(tmp_path: Path, raw: str, comma: ivtff.Mode = "split", gap: ivtff.Mode = "split") -> list[str]:
    return parse(tmp_path, f"<f1r.1,@P0>   {raw}\n")[0].lines[0].words(comma, gap)


def test_header_values(tmp_path: Path) -> None:
    page = parse(tmp_path, "<f1r.1,@P0>  daiin\n")[0]
    assert page.name == "f1r"
    assert page.var == {"Q": "A", "B": "1", "I": "T", "L": "A", "H": "@", "X": "V"}
    assert page.lines[0].kind == "P0"


def test_uncertain_spaces(tmp_path: Path) -> None:
    assert words(tmp_path, "or,y.kair") == ["or", "y", "kair"]
    assert words(tmp_path, "or,y.kair", comma="join") == ["ory", "kair"]


def test_markup(tmp_path: Path) -> None:
    assert words(tmp_path, "<%>odar.{c'y}.[cth:oto]res<!@254;><$>") == ["odar", "cy", "cthres"]
    assert words(tmp_path, "da@221;in<->shol<~>dy") == ["da?in", "shol", "dy"]
    assert words(tmp_path, "da<->in", gap="join") == ["dain"]


def test_paragraph_marks(tmp_path: Path) -> None:
    a, b = parse(tmp_path, "<f1r.1,@P0>  <%>dy\n<f1r.2,=Pt>  ol<$>\n")[0].lines
    assert (a.para_start, a.para_end, b.para_start, b.para_end) == (True, False, False, True)


def test_v101_keeps_letter_case(tmp_path: Path) -> None:
    head = HEAD.replace("Eva-", "v101")
    page = parse(tmp_path, "<f1r.1,@P0>  8aM.8am\n", head)[0]
    assert page.lines[0].words() == ["8aM", "8am"]


@pytest.mark.parametrize("bad", [
    "<f1r.1,@P0  daiin\n",              # broken locus
    "<f2r.1,@P0>  daiin\n",             # locus of another page
    "stray text\n",
    "<f1r>   <! $Q=A $B=1>\n",          # page twice
])
def test_unreadable_line_is_an_error(tmp_path: Path, bad: str) -> None:
    with pytest.raises(ivtff.IvtffError):
        parse(tmp_path, bad)


def test_missing_format_line(tmp_path: Path) -> None:
    with pytest.raises(ivtff.IvtffError):
        parse(tmp_path, "", "<f1r>  <! $Q=A $B=1>\n")


@pytest.mark.parametrize("bad", ["$L=AB", "$L=", "$LL=A"])
def test_page_variable_must_be_one_character(tmp_path: Path, bad: str) -> None:
    with pytest.raises(ivtff.IvtffError):
        parse(tmp_path, "<f1r.1,@P0>  daiin\n", HEAD.replace("$L=A", bad))
