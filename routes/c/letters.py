"""The letter part of the key: one letter for each glyph type, found by annealing on the table of the language model.

A text is a row of ids. The ids below "movable" are glyph types, and the search swaps their letters. The next ids are
letters that are known already (the words of codes). The last id is the boundary sign: it stands where a written word
is left out. key[id] is the letter of an id. The table of the model gives the shorter orders too, because a context
counts only the letters after its last boundary sign.
"""
from __future__ import annotations

from typing import Any

import numpy as np
from numba import njit

ORDER = 5
SCHEDULE = ((2, 12000, 60.0, 1.0), (3, 5000, 30.0, 0.5), (5, 2500, 15.0, 0.1))     # order, trials, hot, cold (bits)
POLISH = ((5, 2500, 3.0, 0.1),)


@njit(cache=True)
def _cost(seq: Any, key: Any, table: Any, order: int, p: int) -> float:
    """log2 P of the letter at place p, with a context of order - 1 letters. A boundary sign costs nothing."""
    boundary = len(key) - 1
    if seq[p] == boundary:
        return 0.0
    a, context = table.shape[1], 0
    for d in range(ORDER - 1, 0, -1):
        context = context * a + (a - 1 if d >= order or p < d else key[seq[p - d]])
    return float(table[context, key[seq[p]]])


@njit(cache=True)
def total(seq: Any, key: Any, table: Any, order: int) -> float:
    out = 0.0
    for p in range(len(seq)):
        out += _cost(seq, key, table, order, p)
    return out


@njit(cache=True)
def anneal(seq: Any, start: Any, movable: int, table: Any, order: int, trials: int, hot: float, cold: float,
           seed: int) -> Any:
    """The best key seen. A trial swaps the letters of two ids below movable."""
    np.random.seed(seed)
    key, n = start.copy(), len(seq)
    first = np.zeros(len(key) + 1, np.int64)
    for s in seq:
        first[s + 1] += 1
    for i in range(len(key)):
        first[i + 1] += first[i]
    fill, places = first.copy(), np.empty(n, np.int64)
    for p in range(n):
        places[fill[seq[p]]] = p
        fill[seq[p]] += 1
    old = np.empty(n)
    for p in range(n):
        old[p] = _cost(seq, key, table, order, p)
    new, mark, changed = old.copy(), np.full(n, -1, np.int64), np.empty(n, np.int64)
    score, best, best_key = 0.0, 0.0, key.copy()
    for t in range(trials):
        g, h = np.random.randint(movable), np.random.randint(movable)
        if g == h or first[g] == first[g + 1] and first[h] == first[h + 1]:
            continue
        key[g], key[h] = key[h], key[g]
        count, gain = 0, 0.0
        for s in (g, h):
            for k in range(first[s], first[s + 1]):
                for p in range(places[k], min(n, places[k] + order)):
                    if mark[p] != t:
                        mark[p] = t
                        changed[count] = p
                        count += 1
                        new[p] = _cost(seq, key, table, order, p)
                        gain += new[p] - old[p]
        heat = hot * (cold / hot) ** (t / trials)
        if gain >= 0 or gain > heat * np.log2(1.0 - np.random.random()):
            score += gain
            for k in range(count):
                old[changed[k]] = new[changed[k]]
            if score > best + 1e-9:
                best, best_key = score, key.copy()
        else:
            key[g], key[h] = key[h], key[g]
    return best_key


def climb(seq: Any, key: Any, movable: int, table: Any, schedule: Any, seed: int) -> Any:
    """Anneal by one order after the other."""
    for step, (order, trials, hot, cold) in enumerate(schedule):
        key = anneal(seq, key, movable, table, order, trials, hot, cold, seed + step)
    return key


@njit(cache=True)
def sample(table: Any, draws: Any) -> Any:
    """Letters drawn from the model, one for each number of draws."""
    a = table.shape[1]
    out, context = np.empty(len(draws), np.int64), a**4 - 1
    for i in range(len(draws)):
        whole = 0.0
        for c in range(a - 1):
            whole += 2.0 ** table[context, c]
        left, c = draws[i] * whole, 0
        while c < a - 2:
            left -= 2.0 ** table[context, c]
            if left < 0:
                break
            c += 1
        out[i] = c
        context = (context * a + c) % a**4
    return out


def share_letters(seq: Any, key: Any, extra: Any, table: Any) -> Any:
    """Give each glyph type of extra, the types that found no free letter, the letter that fits best.

    A letter with several signs pays for the choice between them, or all extra types would move to frequent letters.
    The types of extra must have the boundary sign in key when this starts. They come in the order of their counts.
    """
    key, letters = key.copy(), table.shape[1] - 1
    uses = np.bincount(seq, minlength=len(key)).astype(np.float64)
    for g in extra:
        per_letter = np.zeros(letters + 1)
        np.add.at(per_letter, key[:-1], uses[:-1])
        best, pick = -np.inf, 0
        for c in range(letters):
            key[g] = c
            n = per_letter[c]
            price = (n + uses[g]) * np.log2(n + uses[g] + 1e-9) - n * np.log2(n + 1e-9)
            if (score := total(seq, key, table, ORDER) - price) > best:
                best, pick = score, c
        key[g] = pick
    return key
