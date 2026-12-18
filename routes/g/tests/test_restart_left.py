"""Known truth for the check of the last sign before a mark. Made lines only; no count on the manuscript."""
from __future__ import annotations

from pathlib import Path

import pytest

from routes.g import restart_left as left
from routes.g.restart import FIRST, MARK, OTHER, SPACE, MarkedLine


def line(words: str, marks: tuple[int, ...] = (), sheet: str = "S", others: tuple[int, ...] = ()) -> MarkedLine:
    ws = tuple(words.split())
    kinds = tuple(MARK if i in marks else OTHER if i in others else SPACE if i else FIRST for i in range(len(ws)))
    return MarkedLine(sheet, "p", "H", "A", "1", False, ws, kinds)


def test_places_name_the_last_sign_and_its_class() -> None:
    got = left.places([line("dan ykol kaS ol yt", (1,), others=(4,))])
    assert [(p.sign, p.clash, p.mark, p.word) for p in got] == [
        ("n", True, True, "ykol"), ("l", False, False, "kaS"), ("S", False, False, "ol")]
    assert all(left.Place("S", 0, sign, False, "ol").clash for sign in "nrdsm")


def test_unreadable_places_are_left_out_and_counted() -> None:
    lines = [line("da? ykol dan y?ol", (1, 3)), line("dan ykol ol", (1,))]
    assert len(left.places(lines)) == 3
    assert left.unreadable(lines) == {"last sign before: marks": 1, "last sign before: hits": 1,
                                      "start of the word: marks": 1}


def test_an_effect_of_the_last_sign_goes_away() -> None:
    """y stands before a tall sign after n and only there. Both marks stand after n."""
    got = left.controlled(left.places([line("dan ykol kan ykol kan ykol kan", (1, 3), f"S{i}") for i in range(6)]),
                          left.by_sheet, left.by_sign)
    assert got["same marks, any last sign"]["excess_points"] == 75
    assert got["same last sign"]["excess_points"] == 0 and got["change_points"] == -75
    assert got["words"] == "goes away" and got["p_exchange_exploratory"] == 1


def test_an_effect_of_the_mark_stays() -> None:
    got = left.controlled(left.places([line("dan ykol dan kol dan", (1,), f"S{i}") for i in range(6)]),
                          left.by_sheet, left.by_sign)
    assert got["same last sign"]["excess_points"] == 100 and got["change_points"] == 0
    assert got["words"] == "stays"
    assert got["p_exchange_exploratory"] == pytest.approx(2 ** -6)


def test_marks_without_a_partner_are_named_and_leave_the_baseline_too() -> None:
    places = left.places([line("dam ykol dan ykar dan ol", (1, 3), f"S{i}") for i in range(6)])
    got = left.controlled(places, left.by_sheet, left.by_sign)
    assert got["marks not compared"] == {"marks": 6, "hits": 6, "by last sign": {"m": [6, 6]}}
    assert got["same marks, any last sign"]["places"] == got["same last sign"]["places"] == 6
    assert (got["same marks, any last sign"]["spaces"], got["same last sign"]["spaces"]) == (18, 6)


def test_the_same_sign_on_another_sheet_is_no_partner() -> None:
    """S1 has a mark after n and a space after l. S2 has them the other way round."""
    places = [left.Place("S1", 0, "n", True, "ykol"), left.Place("S1", 0, "l", False, "ol"),
              left.Place("S2", 1, "l", True, "ol"), left.Place("S2", 1, "n", False, "ykol")]
    got = left.controlled(places, left.by_sheet, left.by_sign)
    assert got == {"marks not compared": {"marks": 2, "hits": 1, "by last sign": {"l": [1, 0], "n": [1, 1]}},
                   "words": "no marks to compare"}


def many(sheet: str, sign: str, mark: bool, hits: int, others: int) -> list[left.Place]:
    return [left.Place(sheet, 0, sign, mark, w) for w in ["ykol"] * hits + ["ol"] * others]


def test_two_unequal_sheets_by_hand() -> None:
    """After n, S1 has 1 hit at 1 mark and 1 at 3 spaces: surplus 1 - 2/4, weight 3/4. S2 has 2 at 4 marks and 0 at 4
    spaces: surplus 2 - 4 * 2/8, weight 2. So 1.5 / 2.75 = 6/11. Two more spaces after l on S1 give the baseline
    (2/3 + 1) / (5/6 + 2) = 10/17. The only deal with as many hits has chance 1/2 on S1 and 15/70 on S2."""
    places = [*many("S1", "n", True, 1, 0), *many("S1", "n", False, 1, 2), *many("S1", "l", False, 0, 2),
              *many("S2", "n", True, 2, 2), *many("S2", "n", False, 0, 4)]
    got = left.controlled(places, left.by_sheet, left.by_sign)
    assert got["same last sign"]["excess_points"] == round(600 / 11, 2)
    assert got["same marks, any last sign"]["excess_points"] == round(1000 / 17, 2)
    assert got["change_points"] == round(600 / 11 - 1000 / 17, 2)
    assert got["p_exchange_exploratory"] == pytest.approx(1 / 2 * 15 / 70)
    assert got["words"] == "too few sheets for an interval"


def test_exactly_half_of_the_baseline_is_not_settled() -> None:
    """Twelve sheets, each with a mark and a space after n and a space after l. One sheet has a hit at the mark only,
    two have hits at the mark and at the space after n. So 1/12 against 1/6. Rounded, 8.33 is under half of 16.67."""
    hits = [(1, 0), (1, 1), (1, 1), *[(0, 0)] * 9]
    places = [p for i, (m, s) in enumerate(hits) for p in (
        *many(f"S{i}", "n", True, m, 1 - m), *many(f"S{i}", "n", False, s, 1 - s), *many(f"S{i}", "l", False, 0, 1))]
    got = left.controlled(places, left.by_sheet, left.by_sign)
    assert got["same last sign"]["excess_points"] == 8.33 and got["same marks, any last sign"]["excess_points"] == 16.67
    assert got["words"] == "not settled"


def test_a_line_without_an_ordinary_space_gives_no_share() -> None:
    got = left.study([line("dan ykol", (1,))])
    assert got["spaces weighted to the last signs at marks"] == {
        "marks": 0, "marks without such a space": 1, "percent_at_marks": None, "percent_at_spaces_weighted": None}


def test_spaces_weighted_to_the_signs_at_the_marks() -> None:
    """Spaces: n 1 of 2, l 0 of 2. Marks: three after n and one after l, so 3/4 of 50%."""
    places = [left.Place("S", 0, s, m, w) for s, m, w in (
        ("n", False, "ykol"), ("n", False, "ol"), ("l", False, "ol"), ("l", False, "kol"),
        ("n", True, "ol"), ("n", True, "ol"), ("n", True, "ykol"), ("l", True, "ol"), ("g", True, "ykol"))]
    assert left.weighted(places, left.by_sign_only) == {"marks": 4, "marks without such a space": 1,
                                                        "percent_at_marks": 25.0, "percent_at_spaces_weighted": 37.5}


def test_share_of_y_among_tall_starts() -> None:
    places = left.places([line("dan ykol dan kol dan ytol kar ol", (1,), f"S{i}") for i in range(6)])
    got = left.share_of_y(places)
    assert got["clash"]["after marks"] == {"tall starts": 6, "with y": 6, "percent": 100.0}
    assert got["clash"]["at spaces"] == {"tall starts": 12, "with y": 6, "percent": 50.0}
    assert got["no clash"]["at spaces"] == {"tall starts": 6, "with y": 0, "percent": 0.0}
    assert got["no clash"]["after marks"] == {"tall starts": 0, "with y": 0, "percent": None}
    assert got["clash"]["difference_points"] == 50 and got["no clash"]["difference_points"] is None


def test_the_study_uses_lines_with_marks_only() -> None:
    lines = [line("dan ykol dan kol dar ol tol", (1,), f"S{i}") for i in range(6)]
    got = left.study(lines)
    assert got == left.study([*lines, line("dan ytol dar ytol")])
    assert got["readable marks"] == 6
    assert got["by last sign"] == {"n": [6, 6, 6, 0], "never before a mark": [0, 0, 24, 0]}
    assert got["same sheet and last sign"]["words"] == got["same line and last sign"]["words"] == "stays"


@pytest.mark.parametrize(("fine", "low", "change_low", "change_high", "coarse", "word"), [
    (8.0, 2.0, -3.0, 1.0, 9.0, "stays"), (5.0, 2.0, -6.0, -1.0, 9.0, "shrinks"), (9.0, 2.0, 1.0, 3.0, 7.0, "grows"),
    (4.0, -1.0, -9.0, -1.0, 9.0, "goes away"), (6.0, -1.0, -9.0, 1.0, 9.0, "not settled")])
def test_words_for_the_change(fine: float, low: float, change_low: float, change_high: float, coarse: float,
                              word: str) -> None:
    assert left.in_words(fine, low, change_low, change_high, coarse) == word


def test_the_run_refuses_without_a_committed_plan(monkeypatch: pytest.MonkeyPatch) -> None:
    def no_count(root: Path, which: str, source: str = "ZL") -> list[MarkedLine]:
        raise AssertionError("the count started")
    monkeypatch.setattr(left, "load", no_count)
    for status, log in ((" M routes/g/restart_left.py", "abc"), ("", "")):
        monkeypatch.setattr(left, "git", lambda *a, s=status, g=log: s if a[0] == "status" else g)
        assert left.main() == 1
