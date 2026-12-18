"""The quick bookkeeping of the two searches gives the same numbers as a count from nothing."""
from __future__ import annotations

from collections import Counter

import numpy as np
import pytest

from arena.controls.draw import edit_glyph
from arena.lang import load
from routes.c import codes, letters
from routes.c.solver import _Search, _slips, _Text
from routes.c.tests.texts import known_text

SETTINGS = {"starts": 1, "keep": 1, "code_trials": 3000, "error": 0.05, "codes": True}


def test_the_letter_score_is_the_score_of_the_language_model() -> None:
    model = load("hebrew")
    text = known_text("simple", 200, 0.0, 1).plain
    place = {c: i for i, c in enumerate(model.alphabet)}
    row = np.array([place[c] for c in text])
    key = np.arange(len(model.alphabet) + 1)
    assert letters.total(row, key, model.table(), 5) == pytest.approx(model.log2prob(text), abs=1e-2)


def test_annealing_returns_a_key_that_is_not_worse_and_keeps_every_letter_once() -> None:
    known, model = known_text("simple", 1500, 0.0, 2), load("hebrew")
    search = _Search(_Text(known.lines), model, 1, SETTINGS)
    row = search.row(np.full(len(search.text.types), -1), np.zeros(len(search.text.types), bool))
    start = search._first_key(row, 0)
    key = letters.anneal(row, start, search.movable, search.table, 3, 3000, 30.0, 0.5, 5)
    assert letters.total(row, key, search.table, 3) > letters.total(row, start, search.table, 3)
    assert sorted(key[:search.movable]) == sorted(start[:search.movable])


def test_gains_and_refinement_agree_with_the_full_value() -> None:
    known, model = known_text("nomenclator", 1200, 0.05, 3), load("hebrew")
    search = _Search(_Text(known.lines), model, 1, SETTINGS)
    text, rng = search.text, np.random.default_rng(4)
    key = np.append(rng.permutation(search.letters), [*range(search.letters), search.letters])
    spell, value = search.spelled(key)
    entry = np.full(len(text.types), -1)
    entry[:5] = [7, 3, -1, 60, 99]
    rest = spell, search.words, value, search.coded, search.table
    gain = codes.gains(text.ids, text.first, text.places, entry, *rest)
    for t, e in ((2, 0), (9, 50), (20, 12)):
        other = entry.copy()
        other[t] = e
        step = codes.evaluate(text.ids, other, *rest) - codes.evaluate(text.ids, entry, *rest)
        assert gain[t, e] == pytest.approx(step, abs=1e-3)
    better = codes.refine(text.ids, text.first, text.places, entry, *rest, 3000, 6.0, 0.2, 5)
    assert codes.evaluate(text.ids, better, *rest) > codes.evaluate(text.ids, entry, *rest)
    used = better[better >= 0]
    assert len(set(used)) == len(used)


def test_an_entry_goes_to_one_word_and_no_word_gets_one_that_costs_more_than_it_brings() -> None:
    gain = np.array([[5.0, 4.0], [4.5, -1.0], [-2.0, -3.0]])
    assert codes.assign(gain, 4).tolist() == [1, 0, -1, -1]


@pytest.mark.parametrize("word", ["a", "ab", "aab"])
def test_the_chances_of_a_slip_are_those_of_the_controls(word: str) -> None:
    glyphs, rng, n = "abc", np.random.default_rng(5), 20000
    want, got = _slips(word, glyphs), Counter(edit_glyph(word, glyphs, rng) for _ in range(n))
    assert sum(want.values()) == pytest.approx(1) and set(got) == set(want)
    assert all(abs(got[w] / n - p) < 0.02 for w, p in want.items())
