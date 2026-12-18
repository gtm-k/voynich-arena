"""Known truth for the restart test. No test counts a feature on a new sheet."""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations, product
from pathlib import Path

import numpy as np
import pytest

from arena.core.files import sha256
from arena.core.sheets import read_rows
from arena.core.units import manuscript_unit
from routes.g import restart_run
from routes.g.restart import (
    FEATURES,
    FEWER,
    FILES,
    FIRST,
    MARK,
    OLD_SHEETS,
    OTHER,
    PRIMARY,
    SPACE,
    MarkedLine,
    absent,
    compare,
    cut,
    exchange_p,
    flip_p,
    load,
    same_line_and_length,
    same_place,
    surplus,
    tally,
)
from routes.g.restart_made import HALF_EFFECT, HALF_EFFECT_POINTS, found, plant, pour, trial

ROOT = Path(__file__).resolve().parents[3]


def line(words: str, marks: tuple[int, ...] = (), sheet: str = "S", opens: bool = False) -> MarkedLine:
    ws = tuple(words.split())
    kinds = tuple(MARK if i in marks else SPACE if i else FIRST for i in range(len(ws)))
    return MarkedLine(sheet, "p", "H", "A", "1", opens, ws, kinds)


@pytest.mark.parametrize(("raw", "words", "kinds"), [
    ("<%>dan<->yk,ol.ol<!x.y>", ("dan", "ykol", "ol"), (FIRST, MARK, SPACE)),
    ("<->dan<~>ytol.<->,ckhy<->", ("dan", "ytol", "Ky"), (FIRST, OTHER, MARK)),
    ("[y:o]kol<->?ol", ("ykol", "?ol"), (FIRST, MARK)),
])
def test_cut(raw: str, words: tuple[str, ...], kinds: tuple[str, ...]) -> None:
    assert cut(raw) == (words, kinds)


def test_v101_signs_for_the_feature() -> None:
    assert cut("8am.9hoe,9<->9k1.(g9.4ohc9", v101=True)[0] == ("dam", "ykoey", "yt1", "ypy", "4okcy")


def test_old_and_new_sheets_do_not_mix() -> None:
    open_sheets = {r.sheet for r in read_rows(ROOT / "data" / "sheets.csv") if r.use == "open"}
    for source in FILES:
        assert {ln.sheet for ln in load(ROOT, "old", source)} <= OLD_SHEETS
        new = {ln.sheet for ln in load(ROOT, "new", source)}
        assert new and new <= open_sheets - OLD_SHEETS


def test_the_old_sheets_are_those_of_the_first_attempt() -> None:
    """Its folder held the solving parts of both manuscript texts."""
    sheet = {r.page: r.sheet for r in read_rows(ROOT / "data" / "sheets.csv")}
    assert {sheet[ln.page] for layout in "AB" for ln in manuscript_unit(layout).solving} == OLD_SHEETS


def test_pages_that_a_file_does_not_hold_are_named() -> None:
    for source in FILES:
        gone = absent(ROOT, source)
        assert not {ln.page for ln in load(ROOT, "new", source)} & set(gone["new"])
    assert absent(ROOT, "ZL") == {"old": [], "new": []} and any(absent(ROOT, "IT").values())


def test_features() -> None:
    f = FEATURES
    assert f[PRIMARY]("", "ykol") and not f[PRIMARY]("", "yKol") and not f[PRIMARY]("", "y")
    assert f["y + k/t/p/f, benched too"]("", "yKol")
    assert f[PRIMARY]("", "y?ol") is None
    assert f["bare k/t/p/f"]("", "t") and not f["bare k/t/p/f"]("", "yt")
    assert f["d on both sides"]("chod", "dar") and not f["d on both sides"]("chor", "dar")
    assert f["y, then no tall sign"]("", "y") and not f["y, then no tall sign"]("", "ykol")


def test_exchange_p_is_the_share_of_all_deals() -> None:
    """Two lines, listed out: 1 of 2 marks is a hit among 5 places, and 1 of 1 among 3."""
    table = np.array([[2, 1, 3, 1], [1, 1, 2, 0]])
    deals = [len({0, 1} & set(a)) + (b == 0) for a, b in product(combinations(range(5), 2), range(3))]
    assert exchange_p(table) == pytest.approx(np.mean([x >= 2 for x in deals]))


def test_the_lower_tail_finds_a_missing_feature() -> None:
    """No hit at 2 of 4 places while all 2 others are hits: 1 of 6 deals. Two such lines: 1 of 36."""
    table = np.array([[2, 0, 2, 2], [2, 0, 2, 2]])
    assert exchange_p(table, FEWER) == pytest.approx(1 / 36) and exchange_p(table) == 1
    lines = [line("a b kol kar b", (1, 4), f"S{i}") for i in range(6)]
    found = compare(lines, FEATURES["bare k/t/p/f"], tail=FEWER)
    assert found["p_direction"] == FEWER and found["p_exchange"] == pytest.approx(6 ** -6)
    assert found["p_sheet_flip"] == pytest.approx(1 / 64) and found["p_exchange_without_strongest_sheet"] < 0.001


def test_a_pair_feature_gets_no_p_value() -> None:
    lines = [line("chod dar ol", (1,), f"S{i}") for i in range(6)]
    marks, starts = restart_run.all_features(lines), restart_run.all_features(lines, FIRST)
    assert marks["d on both sides"]["hits"] == 6 and "d on both sides" not in starts
    assert not [k for k in marks["d on both sides"] if k.startswith("p_")]
    assert "p_exchange" in marks[PRIMARY] and "p_exchange" not in starts[PRIMARY]


def test_classes_for_place_and_length() -> None:
    """The mark stands at place 2 of 3 words; only the second line has an ordinary space at that place."""
    lines = [line("a ykol b", (1,)), line("a ykar b"), line("a b c ykol")]
    assert tally(lines, FEATURES[PRIMARY], key=same_place)[1].tolist() == [[1, 1, 1, 1]]
    assert tally([line("a ykol dain ykar ol", (1,))], FEATURES[PRIMARY], key=same_line_and_length)[1].tolist() == [
        [1, 1, 2, 1]]


def test_counts_made_after_the_result() -> None:
    lines = [line("a ykol b kar d", (1,)), line("a b ytol d", (2,))]
    assert restart_run.after_the_count(lines)["k/t/p/f, with or without y"] == [2, 2, 5, 1]
    assert restart_run.beside(lines) == {"marks": 1, "hits one space earlier": 0, "hits at the mark": 1,
                                         "hits one space later": 0}
    assert restart_run.places(lines)[MARK] == {"words before": {1: 1, 2: 1}, "words after the next word": {1: 1, 3: 1}}
    assert restart_run.equal_marks(lines, [lines[0]]) == {"lines": 2, "equal": 2, "none in either": 0}


def test_levels_of_made_texts() -> None:
    got = found([(0.5, 0.004), (0.01, 0.015), (0.5, 0.04), (0.5, 0.2)])
    assert (got["found_by_exchange"], got["found_by_exchange_at_0.01"], got["found_by_exchange_at_0.02"]) == (3, 1, 2)
    assert 100 * HALF_EFFECT == pytest.approx(HALF_EFFECT_POINTS)


def test_flip_p_is_the_share_of_all_flips() -> None:
    d = np.array([2.0, 1.0, -0.5, 0.0])
    sums = [a * 2 + b * 1 + c * 0.5 for a, b, c in product((1, -1), repeat=3)]
    assert flip_p(d) == np.mean([x >= 2.5 for x in sums])
    many = np.r_[np.ones(21), np.zeros(4)]
    assert flip_p(many) < 0.0001


def test_surplus_is_zero_when_hits_follow_the_places() -> None:
    assert surplus(np.array([[1, 1, 3, 3], [2, 1, 4, 2]])) == pytest.approx([0, 0])


def test_lines_without_both_kinds_of_place_do_not_count() -> None:
    found = compare([line("dan ykol", (1,)), line("dan ol ykol"), line("dan ykol ol", (1,))], FEATURES[PRIMARY])
    assert (found["lines"], found["places"], found["hits"], found["spaces"]) == (1, 1, 1, 1)


def test_made_text_keeps_the_layout_and_a_planted_rule_is_found() -> None:
    layout = [line("a b c d e f", (3,), f"S{i % 9}") for i in range(200)]
    made = pour(layout, "markov", 3)
    assert [x.kinds for x in made] == [x.kinds for x in layout] and made[0].words != layout[0].words
    changed = [(a, b) for a, b in zip(made, plant(made, 1.0, 4), strict=True)]
    assert all(a.words[:3] == b.words[:3] and restart_run.is_hit(b.words[3]) for a, b in changed)
    assert trial(layout, "markov", 0.12, 5)[1] < 0.05
    assert np.median([trial(layout, "markov", 0.0, s)[1] for s in range(6, 11)]) > 0.05


def test_verdict_follows_the_prediction() -> None:
    good = {"places": 100, "sheets": 5, "p_exchange": 0.05, "p_exchange_without_strongest_sheet": 0.05,
            "high": 5.85, "high_not_rounded": 9.0}
    for change, word in (({}, "confirmed"), ({"places": 99}, "too few marks"), ({"sheets": 4}, "too few marks"),
                         ({"p_exchange": 0.051}, "not confirmed"),
                         ({"p_exchange": 0.2, "high_not_rounded": 5.85}, "not confirmed"),
                         ({"p_exchange": 0.2, "high_not_rounded": 5.8501}, "not confirmed"),
                         ({"p_exchange": 0.2, "high_not_rounded": 5.8499},
                          "not confirmed, and an effect of half the size is unlikely"),
                         ({"p_exchange_without_strongest_sheet": 0.06}, "confirmed, but it rests on one sheet")):
        assert restart_run.verdict({**good, **change}) == word


def test_shifted_marks_take_the_next_ordinary_space() -> None:
    ln = line("a b c d e", (2, 3))
    assert restart_run.shifted([ln], -1)[0].kinds == (FIRST, MARK, OTHER, OTHER, SPACE)
    assert restart_run.shifted([ln], 1)[0].kinds == (FIRST, SPACE, OTHER, OTHER, MARK)


def test_divided_words_are_seen() -> None:
    words = Counter({"cholkaiin": 2, "kaiin": 5})
    found = restart_run.divided([line("chol ykaiin dan", (1,))], words)
    assert found["y + tall after mark"] == {"places": 1, "both parts joined": 0, "joined without the y": 1,
                                            "second part without the y": 1, "second part as written": 0}
    assert restart_run.vocabulary([line("a b c d", (2,))]) == Counter("ad")


def test_marks_of_the_first_attempt_must_be_the_same_file(tmp_path: Path) -> None:
    (tmp_path / "marks.tsv").write_text("other", encoding="utf-8")
    with pytest.raises(ValueError, match="not the file"):
        restart_run.agreement(tmp_path / "marks.tsv", [])
    assert sha256(ROOT / restart_run.FIRST_MARKS) == restart_run.FIRST_MARKS_SHA256


def test_the_run_refuses_without_a_committed_prediction(monkeypatch: pytest.MonkeyPatch) -> None:
    """The count on new sheets does not start. (The loader is replaced; the real one parses the whole open file.)"""
    def no_new(root: Path, which: str, source: str = "ZL") -> list[MarkedLine]:
        assert which == "old"
        return []
    monkeypatch.setattr(restart_run, "load", no_new)
    monkeypatch.setattr(restart_run, "ProcessPoolExecutor", ThreadPoolExecutor)
    for status, log in ((" M routes/g/restart.py", "abc"), ("", "")):
        monkeypatch.setattr(restart_run, "git", lambda *a, s=status, g=log: s if a[0] == "status" else g)
        assert restart_run.main(["run"]) == 1


def test_the_whole_study_runs_on_a_made_layout(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(restart_run, "made_texts", lambda *a: {})
    layout = [MarkedLine(f"S{i % 9}", "p", "H", "AB"[i % 2], str(i), i % 5 == 0, tuple("abcdef"),
                         (FIRST, SPACE, MARK, SPACE, SPACE, MARK)) for i in range(180)]
    made = plant(pour(layout, "copying", 7), 0.2, 8)
    with ThreadPoolExecutor(1) as pool:
        found = restart_run.study(made, pour(layout, "markov", 9), made, made, pool)
    assert found["verdict"] == "confirmed" and found["primary"]["places"] > 350
    assert found["one_space_earlier"]["p_exchange"] > 0.01
    assert found["by_transliteration"]["GC read at the marks of ZL"]["hits"] == found["primary"]["hits"]
