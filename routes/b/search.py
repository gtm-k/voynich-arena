"""Find the letter of each string by simulated annealing on the letter model.

The text is a row of string ids. A move swaps the letters of two strings of one group, so each group stays a
permutation. The string that stands in two groups keeps one letter: a move of one of its ids makes a swap in the other
group too. The score is the sum of log2 letter probabilities of the whole row, as the judge scores an output: lines do
not restart it, "?" does. With fewer letters than strings, the surplus strings read "?" and cost what "?" costs.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from numba import njit
from numpy.typing import NDArray

from routes.b.tables import SLOTS, WEIGHTS, grammar

ORDERS = (2, 3, 5)                                  # letters that one score looks at, stage after stage
HEAT = ((9.0, 0.5), (7.0, 0.35), (4.0, 0.1))        # first and last temperature of each stage, in bits
Ints = NDArray[np.int32]


def short_table(table: Any, order: int) -> Any:
    """log2 P(last | order - 1 letters before), flat, taken from the padded rows of the model's table."""
    a = table.shape[1]
    pad = sum((a - 1) * a**k for k in range(order - 1, 4))
    return np.ascontiguousarray(table[pad:pad + a**(order - 1)]).ravel() if order < 5 else table.ravel()


@njit(cache=True)
def full_score(ids: Any, letters: Any, table: Any, a: int, order: int) -> float:
    total = 0.0
    for i in range(len(ids)):
        z = 0
        for j in range(i - order + 1, i + 1):
            z = z * a + (letters[ids[j]] if j >= 0 else a - 1)
        total += table[z]
    return total


@njit(cache=True)
def _anneal(ids: Any, letters: Any, table: Any, a: int, order: int, trials: int, hot: float, cold: float, tied: Any,
            slots: int, groups: int, seed: int) -> float:
    """Anneal letters in place, end with the best assignment seen, and return its score."""
    np.random.seed(seed)
    size, n = len(ids), len(letters)
    first = np.zeros(n + 1, np.int64)
    for x in ids:
        first[x + 1] += 1
    for i in range(n):
        first[i + 1] += first[i]
    fill, places = first.copy(), np.empty(size, np.int64)
    for i in range(size):
        places[fill[ids[i]]] = i
        fill[ids[i]] += 1
    now = np.empty(size)
    for i in range(size):
        z = 0
        for j in range(i - order + 1, i + 1):
            z = z * a + (letters[ids[j]] if j >= 0 else a - 1)
        now[i] = table[z]
    score = now.sum()
    best, save = score, letters.copy()
    new, mark, changed = now.copy(), np.full(size, -1, np.int64), np.empty(size, np.int64)
    move = np.empty(4, np.int64)
    for t in range(trials):
        base = np.random.randint(groups) * slots
        x, y = base + np.random.randint(slots), base + np.random.randint(slots)
        if letters[x] == letters[y]:
            continue
        k = 2
        move[0], move[1] = x, y
        for side in range(2):
            if x == tied[side] or y == tied[side]:
                other = tied[1 - side]
                want = letters[y] if x == tied[side] else letters[x]
                z = other // slots * slots
                while letters[z] != want:
                    z += 1
                move[2], move[3] = other, z
                k = 4
        if sum([first[move[m] + 1] - first[move[m]] for m in range(k)]) == 0:
            continue
        for m in range(0, k, 2):
            letters[move[m]], letters[move[m + 1]] = letters[move[m + 1]], letters[move[m]]
        count, gain = 0, 0.0
        for m in range(k):
            for p in range(first[move[m]], first[move[m] + 1]):
                for i in range(places[p], min(places[p] + order, size)):
                    if mark[i] == t:
                        continue
                    mark[i] = t
                    changed[count] = i
                    count += 1
                    z = 0
                    for j in range(i - order + 1, i + 1):
                        z = z * a + (letters[ids[j]] if j >= 0 else a - 1)
                    new[i] = table[z]
                    gain += new[i] - now[i]
        heat = hot * (cold / hot) ** (t / trials)
        if gain >= 0 or gain > heat * math.log2(1.0 - np.random.random()):
            score += gain
            for c in range(count):
                now[changed[c]] = new[changed[c]]
            if score > best:
                best = score
                save[:] = letters
        else:
            for m in range(0, k, 2):
                letters[move[m]], letters[move[m + 1]] = letters[move[m + 1]], letters[move[m]]
    letters[:] = save
    return float(best)


def keep_tie(letters: Ints) -> None:
    """Give the second id of the shared string the letter of the first, by a swap in its group. Changes letters."""
    a, b = grammar().tied
    base = b // SLOTS * SLOTS
    other = base + int(np.flatnonzero(letters[base:base + SLOTS] == letters[a])[0])
    letters[b], letters[other] = letters[other], letters[b]


def first_guess(ids: Ints, usual: Any) -> Ints:
    """In each group the most used string gets the most usual letter. usual: log2 frequency of each letter."""
    g = grammar()
    uses = np.bincount(ids, minlength=len(g.strings) + 1)[:-1].astype(np.float64)
    a, b = g.tied                       # one string, so its uses are shared out by the cards of its two sub-tables
    share = WEIGHTS[a // SLOTS] / (WEIGHTS[a // SLOTS] + WEIGHTS[b // SLOTS])
    uses[a], uses[b] = uses[a] * share, uses[a] * (1 - share)
    rank = np.argsort(-usual, kind="stable")
    by_rank = np.concatenate([rank, np.full(SLOTS - len(rank), len(rank))]).astype(np.int32)
    letters = np.empty(len(uses), dtype=np.int32)
    for base in range(0, len(uses), SLOTS):
        letters[base + np.argsort(-uses[base:base + SLOTS], kind="stable")] = by_rank
    keep_tie(letters)
    return letters


def search(ids: Ints, table: Any, seed: int, starts: int, trials: tuple[int, int, int]) -> tuple[float, Ints]:
    """The best score and assignment of all starts; the first of equal ones. ids: len(strings) stands for "?"."""
    table = np.asarray(table, dtype=np.float32)
    a, g = table.shape[1], grammar()
    rng, tied = np.random.default_rng(seed), np.array(g.tied)
    tables = [short_table(table, n) for n in ORDERS]
    guess = first_guess(ids, table[-1, :a - 1])
    best: tuple[float, Ints] | None = None
    for start in range(starts):
        letters = np.append(guess, np.int32(a - 1))
        for base in range(0, len(guess), SLOTS):
            for _ in range(int(rng.integers(2, 7)) if start else 0):
                i, j = base + rng.integers(SLOTS, size=2)
                letters[i], letters[j] = letters[j], letters[i]
        keep_tie(letters)
        score = -math.inf
        for n, t, (hot, cold), count in zip(ORDERS, tables, HEAT, trials, strict=True):
            score = _anneal(ids, letters, t, a, n, count, hot, cold, tied, SLOTS, len(guess) // SLOTS,
                            int(rng.integers(2**31)))
        if best is None or score > best[0]:
            best = score, letters[:-1].copy()
    assert best is not None
    return best
