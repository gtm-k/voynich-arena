"""SPEC section 3, "Text unit": the glyph table, the order of the sheets, the size and the judged part."""
from __future__ import annotations

import csv
import hashlib
import json
import re

import pytest

from arena.core import units
from arena.core.sheets import open_pages, read_rows
from arena.types import Line


@pytest.mark.parametrize(("raw", "words"), [
    ("<%>fachys.ykal.[cth:oto]res.y<$>", ("faCys", "ykal", "Tres", "y")),
    ("ckhar.or,y.cphy<->cfhol.shody<~>chol", ("Kar", "ory", "Py", "Fol", "Sody", "Col")),
    ("{c'y}.{cto}{ck}eo.{ikh}y", ("cy", "ctockeo", "ikhy")),
    ("{ckhh}y.{cthh}", ("Khy", "Th")),
    ("d?n.???.@192;chy<!@254; a remark>", ("d?n", "???", "\ue0c0Cy")),
    ("[@152;:d]ain.[?:o]l.cHy", ("\ue098ain", "?l", "Cy")),
    ("c,hol.s,,h", ("Col", "S")),
    ("<!only a remark>", ()),
])
def test_glyph_table(raw: str, words: tuple[str, ...]) -> None:
    assert units.glyph_words(raw) == words


@pytest.mark.parametrize("layout", units.LAYOUTS)
def test_unit_follows_the_contract(layout: str) -> None:
    u = units.manuscript_unit(layout)
    lines = u.solving + u.judged
    rows = {r.page: r for r in read_rows(units.ROOT / "data/sheets.csv")}
    assert {x.page for x in lines} <= open_pages(rows.values())
    assert {rows[x.page].language for x in lines} == {layout}
    order = list(dict.fromkeys(x.sheet for x in lines))
    assert order == sorted(order, key=units.text_key)
    total, judged = units.count(lines), units.count(u.judged)
    assert 6000 < total <= units.MAX_WORDS
    assert judged >= max(1500, total / 4)
    assert not {x.sheet for x in u.solving} & {x.sheet for x in u.judged}
    first = u.judged[0].sheet
    assert judged - units.count([x for x in u.judged if x.sheet == first]) < max(1500, total / 4)   # the shortest run
    assert all(w and " " not in w for x in lines for w in x.words)


def test_judged_part_has_at_least_1500_words() -> None:
    lines = [Line(f"s{i}", f"p{i}", ("a",) * 500) for i in range(8)]
    solving, judged = units.split_judged(lines)
    assert (len(solving), len(judged)) == (5, 3)
    with pytest.raises(units.UnitError):
        units.split_judged(lines[:2])


def test_committed_facts_agree_with_the_code() -> None:
    facts = json.loads((units.ROOT / "results/p2/units.json").read_text(encoding="utf-8"))
    assert facts == units.describe()
    assert facts["of_these_on_a_sheet_that_counts_as_a_or_b"] == ["f65r", "f65v", "f116v"]
    assert len(facts["open_pages_without_currier_language"]) == 27


@pytest.mark.parametrize("layout", units.LAYOUTS)
def test_pages_agree_with_a_second_count(layout: str) -> None:
    """The whole page list of the layout and the cut, rebuilt from the two files without the code of arena."""
    words: dict[str, int] = {}
    for row in (units.ROOT / "data/open/text/ZL3b-n.txt").read_text(encoding="utf-8").split("\n"):
        if m := re.match(r"<(f\w+)\.\w+,[^>]*>(.*)", row):
            text = re.sub(r"<!.*?>|<[%$]>", "", m[2]).replace("<->", ".").replace("<~>", ".")
            words[m[1]] = words.get(m[1], 0) + sum(bool(w.strip()) for w in text.split("."))
    with (units.ROOT / "data/sheets.csv").open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["use"] == "open" and r["language"] == layout]
    rows.sort(key=lambda r: hashlib.sha256(("voynich-text-v1:" + r["sheet"]).encode()).hexdigest())
    pages, total = [], 0
    for r in rows:
        if total + words[r["page"]] > 8000:
            break
        pages.append(r)
        total += words[r["page"]]
    sheets = list(dict.fromkeys(r["sheet"] for r in pages))
    tail = 0
    while sum(words[r["page"]] for r in pages if r["sheet"] in sheets[len(sheets) - tail:]) < max(1500, total / 4):
        tail += 1
    u = units.manuscript_unit(layout)
    parts = [[r["page"] for r in pages if (r["sheet"] in sheets[-tail:]) == judged] for judged in (False, True)]
    assert [list(dict.fromkeys(x.page for x in part)) for part in (u.solving, u.judged)] == parts
    assert units.count(u.solving + u.judged) == total


def test_text_hash_is_over_the_glyphs_alone() -> None:
    lines = [Line("s", "p", ("ab", "c")), Line("t", "q", ("d",))]
    assert units.text_sha256(lines) == hashlib.sha256(b"ab c\nd").hexdigest()


def test_unknown_layout() -> None:
    with pytest.raises(units.UnitError):
        units.manuscript_unit("C")
