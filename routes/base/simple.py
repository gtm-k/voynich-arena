"""Solver for simple substitution: hill climbing with restarts on the 5-gram table of the language.

Each glyph type stands for one letter. With no more glyph types than letters, no two types share a letter. With
more types than letters some must share, and a type may then move to any letter. The score is then the probability
of the glyphs, not of the letters alone: a letter with several signs has to pay for the choice between them.
Without that price all types would move to a few frequent letters.
Settings: restarts (default 20).
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
from numba import njit

from arena.types import KeyJson, LangModel, Line, Settings

ORDER = 5
SAMPLE = 20000               # letters drawn from the model to estimate its letter frequencies
NOISE = 0.7                  # spread of the random change to the log frequencies before each restart


@njit(cache=True)
def _score(grams: Any, counts: Any, uses: Any, key: Any, table: Any) -> float:
    """Sum of log2 probabilities of the text under a key. Each different 5-gram is looked up once.

    The price of shared letters is the sum over letters of n log2 n, with n the uses of all signs of the letter.
    The part that does not depend on the key is left out.
    """
    a, total = table.shape[1], 0.0
    per_letter = np.zeros(a)
    for g in range(len(uses)):
        per_letter[key[g]] += uses[g]
    for n in per_letter:
        if n > 0:
            total -= n * np.log2(n)
    for r in range(len(counts)):
        context = ((key[grams[r, 0]] * a + key[grams[r, 1]]) * a + key[grams[r, 2]]) * a + key[grams[r, 3]]
        total += counts[r] * table[context, key[grams[r, 4]]]
    return total


@njit(cache=True)
def _taken(key: Any, types: int, letter: int) -> bool:
    """Some glyph type has this letter already."""
    for g in range(types):
        if key[g] == letter:
            return True
    return False


@njit(cache=True)
def _climb(grams: Any, counts: Any, uses: Any, key: Any, table: Any, moves: Any, shared: bool) -> float:
    """Take every move that helps, in the given order, until a whole round brings nothing. Changes key.

    A move (g, h, -1) swaps the letters of two glyph types; (g, -1, l) gives type g the letter l.
    """
    types, best, again = len(uses), _score(grams, counts, uses, key, table), True
    while again:
        again = False
        for m in range(len(moves)):
            g, h, letter = moves[m]
            old_g = key[g]
            if h >= 0:
                old_h = key[h]
                if old_g == old_h:
                    continue
                key[g], key[h] = old_h, old_g
            else:
                if letter == old_g or (not shared and _taken(key, types, letter)):
                    continue
                key[g] = letter
            now = _score(grams, counts, uses, key, table)
            if now > best + 1e-6:
                best, again = now, True
            else:
                key[g] = old_g
                if h >= 0:
                    key[h] = old_h
    return best


@njit(cache=True)
def _sample(table: Any, letters: int, draws: Any) -> Any:
    """How often each letter comes up in a text drawn from the model."""
    a = table.shape[1]
    count, context = np.zeros(letters), a**4 - 1
    for i in range(len(draws)):
        total = 0.0
        for c in range(letters):
            total += 2.0 ** table[context, c]
        left, c = draws[i] * total, 0
        while c < letters - 1:
            left -= 2.0 ** table[context, c]
            if left < 0:
                break
            c += 1
        count[c] += 1
        context = (context * a + c) % a**4
    return count


def solve(lines: Sequence[Line], model: LangModel, seed: int, settings: Settings) -> KeyJson:
    """The best key of all restarts; the first of equal ones."""
    text = "".join(w for line in lines for w in line.words)
    restarts = settings.get("restarts", 20)
    if isinstance(restarts, bool) or not isinstance(restarts, int) or restarts < 1:
        raise ValueError("restarts must be a whole number, 1 or more")
    if not text:
        raise ValueError("there is no text to solve")
    table = np.asarray(model.table(), dtype=np.float32)
    a, letters = table.shape[1], len(model.alphabet)
    if a != letters + 1:
        raise ValueError("the table must have one column for each letter and one for the boundary sign")
    types = sorted(set(text), key=lambda g: (-text.count(g), g))
    rng = np.random.default_rng(seed)
    place = {g: i for i, g in enumerate(types)}
    n = len(types)
    ids = np.array([n] * (ORDER - 1) + [place[g] for g in text], dtype=np.int64)
    grams, counts = np.unique(np.lib.stride_tricks.sliding_window_view(ids, ORDER), axis=0, return_counts=True)
    uses = np.array([text.count(g) for g in types], dtype=np.float64)
    usual = np.log(_sample(table, letters, rng.random(SAMPLE)) + 1)
    swaps = [(g, h, -1) for g in range(n) for h in range(g + 1, n)]
    moves = np.array(swaps + [(g, -1, c) for g in range(n) for c in range(letters)], dtype=np.int64)
    best_score, best_key = -np.inf, np.zeros(n + 1, dtype=np.int64)
    for restart in range(restarts):
        order = np.argsort(-(usual + (NOISE * rng.standard_normal(letters) if restart else 0)), kind="stable")
        key = np.full(n + 1, a - 1, dtype=np.int64)            # the last place is the boundary sign
        key[:n] = [order[i % letters] for i in range(n)]
        score = _climb(grams, counts.astype(np.float64), uses, key, table, rng.permutation(moves), n > letters)
        if score > best_score:
            best_score, best_key = score, key
    units = [{"glyphs": g, "out": model.alphabet[int(best_key[i])], "cost": 1, "pos": "any"}
             for i, g in enumerate(types)]
    return {"schema_version": 2, "space_mode": "hard", "language": model.name, "units": units}
