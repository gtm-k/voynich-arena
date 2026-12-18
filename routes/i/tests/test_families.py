"""The generators use only the specified split, retain line order and never reuse a source position."""
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from arena.controls import negatives
from arena.controls.ciphers import Cipher
from arena.lang import language
from routes.b.cipher import RANDOM, draw_tables, encipher
from routes.i.families import (
    FAMILIES,
    NATIVE,
    Unavailable,
    cyclic,
    draw,
    free_line,
    learn,
    naibbe_lines,
    nearest,
    scramble,
)
from routes.i.lines import Line, Text
from routes.i.report import compare
from routes.i.score import measure


def example() -> Text:
    return Text((Line.words(("ab", "ab", "ba"), "fit"), Line.words(("ab", "ac", "cab"), "fit"),
                 Line("fit", "ab?x", ".--"), Line("fit", "ax", ","), Line("fit", "ax", "|")),
                (Line.words(("ab", "bcdefg", "ab"), "left"), Line.words(("i", "naba", "ab"), "right")))


def test_cyclic_no_second_pass_nearest_tie_and_nonempty() -> None:
    words = cyclic(("a", "bb", "cc", "dddd"), 2)
    assert next(words) == "cc"
    assert [next(words) for _ in range(3)] == ["dddd", "a", "bb"]
    with pytest.raises(Unavailable):
        next(words)
    source = iter(("aa", "bbbb", "c", "dd"))
    prefix, pending = nearest(4, source.__next__)
    assert prefix == ["aa"] and pending == "bbbb"
    assert nearest(1, source.__next__, pending) == (["bbbb"], None)
    assert nearest(3, source.__next__) == (["c", "dd"], None)


def test_free_line_finishes_a_unit_and_can_cut_inside_one() -> None:
    cipher = Cipher("latin", True, {"a": ("XYZ",)})
    letters = iter("aaaa")
    rng = np.random.default_rng(22)
    assert free_line(6, (2,), letters, cipher, rng) == ["XY", "ZX", "YZ"]
    assert free_line(1, (1,), letters, cipher, rng) == ["XYZ"]  # both excess glyphs in one word
    assert "".join(letters) == "a"


def test_naibbe_matches_route_b_on_exact_cuts() -> None:
    tables = draw_tables(RANDOM, "latin", language("latin").alphabet, np.random.default_rng(73))
    letters = "abcdefghi" * 30
    expected, plain = encipher(tables, letters, [5, 12, 4], np.random.default_rng(336))
    targets = [len("".join(words)) for words in expected]
    source = iter(letters)
    assert naibbe_lines(targets, source, tables, np.random.default_rng(336)) == expected
    assert "".join(source) == letters[len("".join(plain)):]


def test_only_clean_fit_lines_supply_generator_parameters() -> None:
    text = example()
    assert learn(text.fit) == learn(text.fit[:2])
    assert learn(text.fit).lengths == (2, 2, 2, 2, 2, 3)
    x = Line.words(("bcdefg", "bcdefg"), "v")
    made = scramble(x, 44)
    assert made == scramble(x, 44) and made.marks == x.marks
    assert made.glyphs[:6] == made.glyphs[6:]
    assert sorted(made.glyphs[:6]) == list("bcdefg")
    assert scramble(text.fit[3], 44).marks == ","


def test_moving_validation_spaces_changes_no_fit() -> None:
    text = example()
    moved = replace(text, validation=tuple(replace(x, marks=x.marks[1:] + x.marks[:1])
                                            for x in text.validation))
    assert moved.validation != text.validation
    for form in ("raw", "composite"):
        assert measure(text.form(form)).model == measure(moved.form(form)).model
    for name in FAMILIES:
        for form in ("raw", "composite") if name == "shuffled" else ("raw",):
            source, other = text.form(form), moved.form(form)
            a = draw(name, source, learn(text.fit), 89)
            b = draw(name, other, learn(other.fit), 89)
            assert a.start == b.start
            assert a.text.fit == b.text.fit
            assert measure(a.text).model == measure(b.text).model
            if name not in NATIVE and name != "shuffled":
                assert measure(a.text.form("composite")).model == measure(b.text.form("composite")).model
            for made, target in [(a.text.fit, source.fit), (a.text.validation, source.validation)]:
                assert [x.sheet for x in made] == [x.sheet for x in target]


def test_strict_ranks_and_missing_draws() -> None:
    values = [0.49, 0.499999999999, 0.5, 0.500000000001] * 5
    row = compare(0.5, values)
    assert row.below == 10
    assert (row.low, row.median, row.high) == (0.49, 0.4999999999995, 0.500000000001)
    for other in (values[:-1], [None, *values[1:]]):
        result = compare(0.5, other)
        assert result.below is None and result.reason
    assert compare(None, values).below is None


def test_learning_counts_like_the_project_generators(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = [("ab", "cab", "ab"), ("ab", "abc", "x"), ("cab", "xx", "ac"), ("q",), ("abd", "ab", "xy"), ("b", "cb"),
            ("q", "cab"), ("xx", "xxy"), ("zzzz", "a"), ("ab", "a", "zzz"), ("abc", "abc", "b"), ("ca", "cab", "q")]
    monkeypatch.setattr(negatives, "manuscript_unit",
                        lambda _: SimpleNamespace(solving=[SimpleNamespace(words=x) for x in rows]))
    ours = learn(tuple(Line.words(x, "fit") for x in rows))
    assert ours.transitions == negatives._chain.__wrapped__("made up")
    assert ours.habit == negatives._habit.__wrapped__("made up")
    assert ours.habit.shares[0] > 0 and ours.habit.shares[1] > 0 and sum(ours.habit.shares) < 1
