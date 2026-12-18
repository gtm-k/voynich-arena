"""The share of windows of 40 letters that the model works also have."""
from __future__ import annotations

import json

import numpy as np
import pytest

from arena.core.units import ROOT
from arena.lang import overlap

PHASE_2 = ("german", "italian", "latin", "latin_abbr")      # the snapshot need not hold languages of later phases


def slow_share(text: str, known: list[str]) -> float:
    seen = {k[i:i + 40] for k in known for i in range(len(k) - 39)}
    mine = [text[i:i + 40] for i in range(len(text) - 39)]
    return sum(w in seen for w in mine) / len(mine)


def test_share_found_agrees_with_plain_sets() -> None:
    rng = np.random.default_rng(1)
    a, b, c = ("".join(rng.choice(list("abɴ"), 2000)) for _ in range(3))
    text = c[:500] + a[100:300] + c[500:] + b[:39] + c[:30] + b[700:745]
    assert overlap.share_found(text, [a, b]) == pytest.approx(slow_share(text, [a, b]))
    assert overlap.share_found(a, [a]) == 1 and overlap.share_found(c, [a, b]) == 0
    assert overlap.share_found("ab", [a]) == 0
    assert overlap.share_found(a[-20:] + b[:20], [a, b]) == 0       # no window crosses two works


def test_a_copy_with_reading_errors_is_found_and_other_text_is_not() -> None:
    rng = np.random.default_rng(2)
    model, text = rng.integers(20, size=60_000), rng.integers(20, size=20_000)
    copy = model[30_000:32_000].copy()
    wrong = rng.random(len(copy)) < 0.15
    copy[wrong] = rng.integers(20, size=wrong.sum())
    text[6000:8000] = copy
    (block, start, end), = overlap.shared_passages(text, model, 20)
    assert block == 3 and 30_000 <= start < 30_400 and 31_600 < end <= 32_000
    assert overlap.shared_passages(text[:6000], model, 20) == []


def test_committed_shares_cover_every_work_and_stay_under_two_percent() -> None:
    found = json.loads((ROOT / "results/p2/overlap.json").read_text(encoding="utf-8"))
    assert list(found) == ["windows", "passages"]
    for name in PHASE_2:
        sizes = json.loads((ROOT / "data/corpora" / name / "frozen.json").read_text(encoding="utf-8"))["words_by_role"]
        for role in ("calibration", "controls"):
            for table in found.values():
                assert set(table[name][role]) == set(sizes[role])
                share = sum(table[name][role][w] * n for w, n in sizes[role].items()) / sum(sizes[role].values())
                assert share < 0.02, (name, role, share)
