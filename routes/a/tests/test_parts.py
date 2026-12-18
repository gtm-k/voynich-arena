"""The parts of the search against slow and simple versions of themselves."""
from __future__ import annotations

import itertools
import math

import numpy as np

from arena.types import Line
from routes.a.dictionary import MICRO_UNKNOWN, cut, first_dictionary
from routes.a.hidden import expected
from routes.a.letters import ORDER, letters
from routes.a.mapping import anneal, score
from routes.a.spans import blocks, spans
from tests.judge import fakes

MODEL = fakes.load("tala")
LETTERS = letters(MODEL)
TEXT = (Line("s", "p", ("ABA", "CA")), Line("s", "p", ("BB",)))


def test_free_units_cross_spaces_and_never_a_line_end() -> None:
    assert blocks(TEXT, free=True) == ["ABACA", "BB"]
    assert "AC" in spans(TEXT, free=True).strings and "AB" in spans(TEXT, free=True).strings
    assert not {"CAB", "ABB"} & set(spans(TEXT, free=True).strings)


def test_hard_units_stay_inside_a_word() -> None:
    assert blocks(TEXT, free=False) == ["ABA", "CA", "BB"]
    assert "AC" not in spans(TEXT, free=False).strings


def test_spans_are_counted_where_they_stand() -> None:
    sp = spans(TEXT, free=True)
    for k, s in enumerate(sp.strings):
        assert sp.count[k] == sum(b[i:i + len(s)] == s for b in ("ABACA", "BB") for i in range(len(b)))
        assert (sp.at[:, len(s) - 1] == k).sum() == sp.count[k]


def test_padded_contexts_are_the_shorter_orders() -> None:
    v = LETTERS.size
    assert math.isclose(LETTERS.single.sum(), 1) and np.allclose(LETTERS.triple.sum(axis=2), 1, atol=1e-5)
    text = "talasa"
    ids = np.array([MODEL.alphabet.index(c) for c in text], dtype=np.int32)
    same = np.arange(v, dtype=np.int64)
    used = np.bincount(ids, minlength=v)
    assert math.isclose(score(ids, same, LETTERS.flat, v, ORDER, LETTERS.offset(ORDER)), MODEL.log2prob(text),
                        rel_tol=1e-6)
    alone = score(ids, same, LETTERS.flat, v, 1, LETTERS.offset(1))
    raw = np.exp2(LETTERS.flat[LETTERS.offset(1):LETTERS.offset(1) + v].astype(float))
    assert math.isclose(alone, float((used * np.log2(raw)).sum()), rel_tol=1e-6)


def test_two_units_of_one_letter_pay_for_the_choice() -> None:
    path = np.array([0, 1, 0, 1], dtype=np.int32)
    args = (LETTERS.flat, LETTERS.size, ORDER, LETTERS.offset(ORDER))
    one = score(np.zeros(4, dtype=np.int32), np.array([3]), *args)
    assert math.isclose(score(path, np.array([3, 3]), *args), one - 4, rel_tol=1e-6)


def test_annealing_never_loses_the_start() -> None:
    rng = np.random.default_rng(1)
    path, start = rng.integers(30, size=2000).astype(np.int32), rng.integers(LETTERS.size, size=30)
    args = (LETTERS.flat, LETTERS.size, ORDER, LETTERS.offset(ORDER))
    for seed in (1, 2):
        got = anneal(path, start, *args, 3000, 5.0, 0.1, seed)
        assert score(path, got, *args) >= score(path, start, *args)
        assert (got == anneal(path, start, *args, 3000, 5.0, 0.1, seed)).all()


def test_the_cut_is_the_cheapest_and_prefers_the_longer_first_unit() -> None:
    sp = spans((Line("s", "p", ("ABAB",)),), free=True)

    def units(costs: dict[str, int]) -> list[str]:
        cost = np.array([costs.get(s, -1) for s in sp.strings], dtype=np.int64)
        return [sp.strings[u] for u in cut(sp.at, cost)]
    assert units({"A": 1, "B": 1, "AB": 2}) == ["AB", "AB"]
    assert units({"A": 1, "B": 1, "AB": 3}) == ["A", "B", "A", "B"]
    assert units({"A": 1, "AB": 2, "ABA": 1}) == ["AB", "AB"]        # no unit for the last B after "ABA"
    assert MICRO_UNKNOWN == 1000 * 10**6


def test_the_first_dictionary_finds_planted_units() -> None:
    rng = np.random.default_rng(2)
    units = ["AB", "CD", "EFA", "G", "BE", "DDC"]
    text = "".join(units[i] for i in rng.integers(len(units), size=3000))
    sp = spans((Line("s", "p", (text,)),), free=True)
    p = first_dictionary(sp.at, sp.count, np.array([len(s) == 1 for s in sp.strings]), 14, 24)
    best = {sp.strings[k] for k in np.argsort(-p)[:len(units)]}
    assert best == set(units)


def test_the_hidden_model_sums_every_reading() -> None:
    """Likelihood and expected uses against a sum over all cuts and all letters of a short text."""
    sp = spans((Line("s", "p", ("ABA",)), Line("s", "p", ("B",))), free=True)
    k, rng = 3, np.random.default_rng(3)
    single = rng.dirichlet(np.ones(k))
    triple = rng.dirichlet(np.ones(k), size=(k, k)).astype(np.float32)
    writes = rng.random((len(sp.strings), k)).astype(np.float32)
    noise = rng.random(sp.glyphs).astype(np.float32) * 0.1
    total, uses, lost = 0.0, np.zeros(writes.shape), 0.0

    def walk(i: int, a: int, b: int, p: float, used: list[tuple[int, int]], dropped: int) -> None:
        nonlocal total, lost
        if i == sp.glyphs:
            total += p
            lost += p * dropped
            for u, c in used:
                uses[u, c] += p
            return
        walk(i + 1, a, b, p * noise[i], used, dropped + 1)
        for size in range(1, 4):
            if i + size <= sp.glyphs and (u := sp.at[i, size - 1]) >= 0:
                for c in range(k):
                    walk(i + size, b, c, p * triple[a, b, c] * writes[u, c], [*used, (u, c)], dropped)
    for a, b in itertools.product(range(k), repeat=2):
        walk(0, a, b, single[a] * single[b], [], 0)
    bits, got, got_lost = expected(sp.at, writes, noise, triple, single)
    assert math.isclose(bits, math.log2(total), rel_tol=1e-5)
    assert np.allclose(got, uses / total, rtol=1e-4) and math.isclose(got_lost, lost / total, rel_tol=1e-4)
