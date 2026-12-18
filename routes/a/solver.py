"""The solver of Route A: units of 1 to 3 glyphs, each with one letter, found without any knowledge of the key.

1. A first dictionary is found from the glyph strings alone (dictionary.py).
2. Annealing gives a letter to each unit of that cut, from several starts (mapping.py).
3. The best starts are refined: a segmental hidden Markov model finds units and letters together (hidden.py), and
   annealing repairs the letters on the new cut.
4. The start with the most probable text wins. Its score is the text in bits less the size of the dictionary.

The key is static, as the judge wants it: each unit has one letter and one cost. "space_mode" is the only difference
between the solver that ignores written spaces and its twin that keeps to them.
Settings: space_mode ("free" or "hard"); losses, one first dictionary for each (see dictionary.py); starts, the number
of random starts for each first dictionary.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from arena.types import KeyJson, LangModel, Line, Settings
from routes.a.dictionary import cut, first_dictionary
from routes.a.hidden import expected
from routes.a.letters import ORDER, Letters, letters
from routes.a.mapping import anneal, score
from routes.a.spans import Spans, spans

MICRO = 1_000_000
MOST_UNITS = 450             # in a key
SPARE = 20.0                 # the highest cost of a unit, in bits; also of a glyph that no unit of the cut uses
FIRST_UNITS = 90             # kept from a first dictionary, and the single glyphs
ROUNDS = 24                  # for a first dictionary
REFINED = 2                  # starts that are refined
PASSES = 6                   # of the hidden Markov model
Plan = tuple[tuple[int, int, float, float], ...]                                   # order, steps, hot, cold
SEARCH: Plan = ((2, 32000, 25.0, 1.0), (3, 18000, 12.0, 0.5), (5, 10000, 6.0, 0.1))
REPAIR: Plan = ((5, 12000, 4.0, 0.1),)


@dataclass(frozen=True)
class Found:
    """A dictionary with letters. Units are places in Spans.strings, and only those that the cut of the text uses."""
    bits: float                  # log2 probability of the text, less the size of the dictionary; higher is better
    units: NDArray[np.int64]
    letter: NDArray[np.int64]
    cost: NDArray[np.int64]      # in millionths of a bit


def _costs(p: NDArray[np.float64], single: NDArray[np.bool_], most: int) -> NDArray[np.int64]:
    """Costs of the most probable strings and of all single glyphs, in millionths of a bit; -1 for the others."""
    keep = single.copy()
    keep[np.argsort(-p, kind="stable")[:most]] = True
    bits = -np.log2(np.clip(p, 2.0 ** -SPARE, 1.0))
    return np.where(keep, np.round(bits * MICRO), -1).astype(np.int64)


def _assign(sp: Spans, cost: NDArray[np.int64], lt: Letters, rng: np.random.Generator, plan: Plan,
            guess: NDArray[np.int64] | None = None) -> Found:
    """Cut the text with these costs, and find a letter for each unit that the cut uses."""
    units, path, uses = np.unique(cut(sp.at, cost), return_inverse=True, return_counts=True)
    path = path.astype(np.int32)
    if guess is None:        # frequent units get frequent letters, two units to a letter, with some disorder
        order = np.argsort(-(np.log(lt.single) + 0.5 * rng.standard_normal(lt.size)), kind="stable")
        letter = np.empty(len(units), dtype=np.int64)
        letter[np.argsort(-uses, kind="stable")] = order[(np.arange(len(units)) // 2) % lt.size]
    else:
        letter = guess[units]
    for n, steps, hot, cold in plan:
        letter = anneal(path, letter, lt.flat, lt.size, n, lt.offset(n), steps, hot, cold, int(rng.integers(2**31)))
    bits = score(path, letter, lt.flat, lt.size, ORDER, lt.offset(ORDER))
    glyph_bits = np.log2(sum(len(s) == 1 for s in sp.strings) + 1)
    size = sum(2 + len(sp.strings[u]) * glyph_bits for u in units)
    return Found(float(bits - size), units, letter, cost[units])


def _refine(sp: Spans, lt: Letters, old: Found, single: NDArray[np.bool_], rng: np.random.Generator) -> Found:
    """Learn units and letters together, from a dictionary with letters. Every string of the text may come back in."""
    cost = np.full(len(sp.strings), -1, dtype=np.int64)
    cost[old.units] = old.cost
    writes = np.zeros((len(sp.strings), lt.size))
    writes[old.units, old.letter] = np.bincount(cut(sp.at, cost), minlength=len(cost))[old.units]
    prior, noise = sp.count / sp.count.sum(), 0.01
    glyph_share = sp.count[sp.at[:, 0]] / sp.glyphs
    for t in range(PASSES):
        writes /= np.maximum(writes.sum(axis=0), 1e-9)
        mix = 0.1 * 0.5 ** t
        writes = (1 - mix) * writes + mix * prior[:, None]
        _, writes, lost = expected(sp.at, writes.astype(np.float32), (noise * glyph_share).astype(np.float32),
                                   lt.triple, lt.single)
        noise = max(lost / sp.glyphs, 1e-4)
        writes = np.maximum(writes - min(t, 2), 0)       # a few uses less each time, so chance strings die out
    total = writes.sum(axis=1)
    p = np.where(total >= 1, total, 0) / max(total.sum(), 1)
    most = min(int((total >= 1).sum()), MOST_UNITS - int(single.sum()))
    return _assign(sp, _costs(p, single, most), lt, rng, REPAIR, np.argmax(writes + 1e-6 * lt.single, axis=1))


def _key(sp: Spans, found: Found, model: LangModel, mode: str) -> KeyJson:
    units = [{"glyphs": sp.strings[u], "out": model.alphabet[int(c)], "cost": int(m) / MICRO, "pos": "any"}
             for u, c, m in zip(found.units, found.letter, found.cost, strict=True)]
    have = {u["glyphs"] for u in units}
    units += [{"glyphs": s, "out": "", "cost": SPARE, "pos": "any"}
              for s in sp.strings if len(s) == 1 and s not in have]
    return {"schema_version": 2, "space_mode": mode, "language": model.name, "units": units}


def _checked(settings: Settings) -> tuple[str, list[float], int]:
    if set(settings) != {"space_mode", "losses", "starts"}:
        raise ValueError("the settings are space_mode, losses and starts")
    mode, losses, starts = settings["space_mode"], settings["losses"], settings["starts"]
    if mode not in ("free", "hard"):
        raise ValueError("space_mode must be free or hard")
    if isinstance(starts, bool) or not isinstance(starts, int) or starts < 1:
        raise ValueError("starts must be a whole number, 1 or more")
    if not isinstance(losses, list) or not losses or not all(type(x) in (int, float) and x >= 0 for x in losses):
        raise ValueError("losses must be a list of numbers, 0 or more")
    return mode, losses, starts


def solve(lines: Sequence[Line], model: LangModel, seed: int, settings: Settings) -> KeyJson:
    """The key of the most probable reading among all starts. The same arguments give the same bytes."""
    mode, losses, starts = _checked(settings)
    sp, lt, rng = spans(lines, mode == "free"), letters(model), np.random.default_rng(seed)
    single = np.array([len(s) == 1 for s in sp.strings])
    found: list[Found] = []
    for loss in losses:
        cost = _costs(first_dictionary(sp.at, sp.count, single, loss, ROUNDS), single, FIRST_UNITS)
        found += [_assign(sp, cost, lt, rng, SEARCH) for _ in range(starts)]
    found = sorted(found, key=lambda x: -x.bits)[:REFINED]
    found += [_refine(sp, lt, x, single, rng) for x in found]
    return _key(sp, max(found, key=lambda x: x.bits), model, mode)
