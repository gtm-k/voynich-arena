"""Which letter each unit stands for, for a fixed cut of the text: simulated annealing on the letter model.

The score is the probability of the units, in bits: the letters under the letter model, and the choice between the
units of one letter. Without the second part all units would move to a few frequent letters.
"""
from __future__ import annotations

from typing import Any

import numpy as np
from numba import njit


@njit(cache=True)  # type: ignore[untyped-decorator]
def _xlog(n: int) -> float:
    return n * np.log2(n) if n > 0 else 0.0


@njit(cache=True)  # type: ignore[untyped-decorator]
def score(path: Any, letter: Any, flat: Any, size: int, order: int, offset: int) -> float:
    """Bits of the text: letters in context, and the choice of the unit. path holds unit numbers without gaps."""
    base, n = size + 1, len(path)
    uses, mass = np.zeros(len(letter), dtype=np.int64), np.zeros(size, dtype=np.int64)
    total = 0.0
    for j in range(n):
        z = 0
        for k in range(j - order + 1, j + 1):
            z = z * base + (letter[path[k]] if k >= 0 else size)
        total += flat[offset + z]
        uses[path[j]] += 1
    for u in range(len(letter)):
        total += _xlog(uses[u])
        mass[letter[u]] += uses[u]
    for a in range(size):
        total -= _xlog(mass[a])
    return total


@njit(cache=True)  # type: ignore[untyped-decorator]
def anneal(path: Any, letter: Any, flat: Any, size: int, order: int, offset: int, steps: int, hot: float,
           cold: float, seed: int) -> Any:
    """The best letters found. A step swaps the letters of two units, or gives one unit another letter."""
    np.random.seed(seed)
    base, n, units = size + 1, len(path), len(letter)
    letter = letter.copy()
    first = np.zeros(units + 1, dtype=np.int64)
    for u in path:
        first[u + 1] += 1
    for u in range(units):
        first[u + 1] += first[u]
    fill, place = first.copy(), np.empty(n, dtype=np.int64)
    for j in range(n):
        place[fill[path[j]]] = j
        fill[path[j]] += 1
    uses = first[1:] - first[:-1]
    mass = np.zeros(size, dtype=np.int64)
    for u in range(units):
        mass[letter[u]] += uses[u]
    text = np.full(n + order - 1, size, dtype=np.int64)          # the letters, after a row of boundary signs
    now = np.empty(n)
    for j in range(n):
        text[j + order - 1] = letter[path[j]]
    for j in range(n):
        z = 0
        for k in range(j, j + order):
            z = z * base + text[k]
        now[j] = flat[offset + z]
    new, mark, touched = now.copy(), np.full(n, -1, dtype=np.int64), np.empty(n, dtype=np.int64)
    total = best = 0.0
    found = letter.copy()
    pair = np.empty(2, dtype=np.int64)
    for r in range(steps):
        u = np.random.randint(units)
        w = np.random.randint(units) if r % 2 else -1
        old = letter[u]
        to = letter[w] if w >= 0 else np.random.randint(size)
        if old == to:
            continue
        moved = uses[u] - (uses[w] if w >= 0 else 0)
        gain = _xlog(mass[old]) + _xlog(mass[to]) - _xlog(mass[old] - moved) - _xlog(mass[to] + moved)
        pair[0], pair[1] = u, w
        members = 2 if w >= 0 else 1
        for m in range(members):
            put = to if m == 0 else old
            for q in range(first[pair[m]], first[pair[m] + 1]):
                text[place[q] + order - 1] = put
        hit = 0
        for m in range(members):
            for q in range(first[pair[m]], first[pair[m] + 1]):
                for j in range(place[q], min(place[q] + order, n)):
                    if mark[j] != r:
                        mark[j] = r
                        touched[hit] = j
                        hit += 1
                        z = 0
                        for k in range(j, j + order):
                            z = z * base + text[k]
                        new[j] = flat[offset + z]
                        gain += new[j] - now[j]
        heat = hot * (cold / hot) ** (r / steps)
        if gain >= 0 or gain > heat * np.log2(1.0 - np.random.random()):
            letter[u] = to
            if w >= 0:
                letter[w] = old
            mass[old] -= moved
            mass[to] += moved
            total += gain
            for h in range(hit):
                now[touched[h]] = new[touched[h]]
            if total > best + 1e-9:
                best = total
                found[:] = letter
        else:
            for m in range(members):
                put = old if m == 0 else to
                for q in range(first[pair[m]], first[pair[m] + 1]):
                    text[place[q] + order - 1] = put
    return found
