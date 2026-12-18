"""The check of the prototype's claim: paired texts, separate seeds, the judge's own decoder."""
from __future__ import annotations

from collections import Counter
from typing import Any

import pytest

from arena.types import Line
from routes.b import check, sources
from routes.b.cipher import Tables
from routes.b.tables import grammar


def test_the_shuffled_text_has_the_letters_and_the_tables_of_the_real_one() -> None:
    pair = check.made("latin", "A", 701)
    (_, real, tables), (_, mixed, same) = pair["real"], pair["shuffled"]
    assert tables == same
    a, b = Counter("".join(real)), Counter("".join(mixed))
    assert "".join(real)[:200] != "".join(mixed)[:200]
    assert ((a - b) + (b - a)).total() < 0.02 * a.total()


def test_the_solver_does_not_get_the_seed_of_the_disguise(monkeypatch: pytest.MonkeyPatch) -> None:
    signs, solver = check.seeds("latin", "A", 701)
    assert signs != solver and 701 not in (signs, solver)
    got: list[int] = []
    real_align, real_letters = check.align, check.letters_for
    monkeypatch.setattr(check, "SETTINGS", {"starts": 1, "trials": [500, 500, 500]})

    def align(words: Any, seed: int, starts: int) -> Any:
        got.append(seed)
        return real_align(words, seed, starts)

    def letters_for(lines: Any, model: Any, seed: int, settings: Any, found: Any) -> Any:
        got.append(seed)
        return real_letters(lines, model, seed, settings, found)

    monkeypatch.setattr(check, "align", align)
    monkeypatch.setattr(check, "letters_for", letters_for)
    check.one(("latin", "A", 701, "real"))
    assert got == [solver] * 3


def test_a_word_with_a_string_that_has_no_letter_gives_one_unknown_for_each_glyph() -> None:
    g, model = grammar(), sources.load("italian")
    pairs = {a + b for a in g.strings[138:276] for b in g.strings[276:]}
    i = next(i for i, s in enumerate(g.strings[:138]) if len(s) > 3 and s not in pairs)
    letters = [0] * 414
    letters[i] = len(model.alphabet)
    key = Tables("italian", model.alphabet, tuple(letters)).key()
    lines = [Line("-", "-", (g.strings[0], g.strings[i]))]
    assert check.judged_text(key, model, lines) == "a" + "?" * len(g.strings[i])
