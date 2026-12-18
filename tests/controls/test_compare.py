"""The measures of the comparison table, on texts with a known answer."""
from __future__ import annotations

import json

import numpy as np
import pytest

from arena.controls import compare
from arena.controls.negatives import unchanged_share
from arena.core.units import ROOT
from arena.types import Line

PHASE_2 = {"german", "italian", "latin", "latin_abbr"}      # the snapshot need not hold languages of later phases


def text(*lines: str) -> list[Line]:
    return [Line("s", "p", tuple(x.split())) for x in lines]


def test_second_order_entropy() -> None:
    assert compare.second_order_entropy(text("ababab", "ababab")) == pytest.approx(0, abs=1e-9)
    assert compare.second_order_entropy(text("aabba")) == pytest.approx(1)      # after a: a, b; after b: b, a


def test_word_counts() -> None:
    t = text("ab ab abc", "x ab y")
    assert compare.word_length(t) == pytest.approx(11 / 6)
    assert compare.used_once(t) == 3 / 4
    assert compare.adjacent_repeats(t) == 1 / 4         # the line end is no neighbour


def test_edge_link_finds_a_planted_link_and_no_link() -> None:
    rng = np.random.default_rng(1)
    linked, free = [], []
    for _ in range(600):
        last, words = "a", []
        for _ in range(8):
            new = str(rng.choice(["a", "b"]))
            words.append(last + "x" + new)          # a word starts as the word before it ends
            last = new
        linked.append(" ".join(words))
        free.append(" ".join("".join(rng.choice(["a", "b"], 3)) for _ in range(8)))
    assert compare.edge_link(text(*linked)) > 0.5
    assert abs(compare.edge_link(text(*free))) < 0.01


def test_expected_overlap_of_draws_agrees_with_a_simulation() -> None:
    assert compare.shared_with_other_draws(1000, 100, draws=1) == 0
    rng, total, words, draws = np.random.default_rng(1), 1000, 100, 5
    shares = []
    for _ in range(4000):
        starts = rng.integers(total - words + 1, size=draws)
        others = {p for s in starts[1:] for p in range(s, s + words)}
        shares.append(sum(p in others for p in range(starts[0], starts[0] + words)) / words)
    assert compare.shared_with_other_draws(total, words, draws) == pytest.approx(np.mean(shares), abs=0.015)


def test_share_of_copies_without_a_change_is_counted() -> None:
    assert 0 < unchanged_share("A", [1]) < 0.5


def test_committed_table_is_complete() -> None:
    found = json.loads((ROOT / "results/p2/negatives.json").read_text(encoding="utf-8"))
    table = found["layouts"]
    assert "dirty" not in found["commit"]
    assert found["commit"] in (ROOT / "results/p2/negatives.md").read_text(encoding="utf-8")
    for part in ("control_draws", "nomenclator_code_words"):
        assert set(found[part]) >= PHASE_2
    assert list(table) == ["A", "B"]
    for texts in table.values():
        assert list(texts) == ["manuscript", "markov", "copying", "scrambled"]
        assert all(list(t) == list(compare.MEASURES) for t in texts.values())
