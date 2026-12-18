"""Which written sign is which glyph of the string list?

The arena gives every run new signs, so the strings of the list cannot be looked up in the text. This step finds the
glyph of each sign from the shape of the words alone. First it compares runs of three signs (with the word ends) with
the runs that the grammar makes when every letter is equally frequent. Then it swaps signs as long as more written
words of the text are words of the grammar. No language model and no letter takes part.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Sequence
from typing import Any

import numpy as np
from numba import njit

from routes.b.tables import SINGLES, SLOTS, grammar

NO_GLYPH = 0xF100       # signs that fit no glyph of the list are shown as characters from here on
NO_SIGN = 0xF000        # glyphs of the list that have no sign in the text get these signs in the key
SMOOTH = 1e-4


def expected_threes(glyphs: str) -> Any:
    """log P(third | first two) over glyph places; place len(glyphs) is the word edge."""
    g, n = grammar(), len(glyphs)
    place, counts = {c: i for i, c in enumerate(glyphs)}, np.zeros((n + 1,) * 3)
    for word in sorted(g.legal):
        ids = g.reading[word]
        if len(ids) == 1:
            weight = SINGLES * sum(g.weight(i) for i, s in enumerate(g.strings[:6 * SLOTS]) if s == word) / SLOTS
        else:
            weight = (1 - SINGLES) * g.weight(ids[0]) * g.weight(ids[1]) / SLOTS**2
        row = [n, n, *(place[c] for c in word), n]
        for a, b, c in zip(row, row[1:], row[2:], strict=False):
            counts[a, b, c] += weight
    single = counts.sum(axis=(0, 1)) / counts.sum() + SMOOTH
    single /= single.sum()
    pairs = counts.sum(axis=0) + 0.01 * single
    pairs /= pairs.sum(axis=1, keepdims=True)
    full = counts + 0.001 * pairs[None]
    return np.log2(full / full.sum(axis=2, keepdims=True))


@njit(cache=True)
def _value(threes: Any, counts: Any, key: Any, table: Any) -> float:
    total = 0.0
    for r in range(len(counts)):
        total += counts[r] * table[key[threes[r, 0]], key[threes[r, 1]], key[threes[r, 2]]]
    return total


@njit(cache=True)
def _climb(threes: Any, counts: Any, key: Any, table: Any, swaps: Any) -> float:
    """Take every swap that helps until a round brings nothing. Changes key."""
    best, again = _value(threes, counts, key, table), True
    while again:
        again = False
        for r in range(len(swaps)):
            a, b = swaps[r]
            key[a], key[b] = key[b], key[a]
            now = _value(threes, counts, key, table)
            if now > best + 1e-6:
                best, again = now, True
            else:
                key[a], key[b] = key[b], key[a]
    return best


def _table(signs: Sequence[str], shown: Sequence[str]) -> dict[int, str]:
    return {ord(s): g for s, g in zip(signs, shown, strict=True)}


def _legal(words: Sequence[tuple[str, int]], table: dict[int, str]) -> int:
    known = grammar().legal
    return sum(k for w, k in words if w.translate(table) in known)


def _polish(words: Sequence[tuple[str, int]], signs: Sequence[str], shown: list[str]) -> int:
    """Swap signs while more written words become words of the grammar. Changes shown; returns their number."""
    holds: defaultdict[str, list[tuple[str, int]]] = defaultdict(list)
    for w in words:
        for s in set(w[0]):
            holds[s].append(w)
    total = _legal(words, _table(signs, shown))
    again = total < sum(k for _, k in words)
    while again:
        again = False
        for a in range(len(signs)):
            for b in range(a):
                touched = list({w[0]: w for s in (a, b) for w in holds[signs[s]]}.values())
                before = _legal(touched, _table(signs, shown))
                shown[a], shown[b] = shown[b], shown[a]
                gain = _legal(touched, _table(signs, shown)) - before
                if gain > 0:
                    total, again = total + gain, True
                else:
                    shown[a], shown[b] = shown[b], shown[a]
    return total


def align(lines: Sequence[Sequence[str]], seed: int, starts: int) -> dict[str, str]:
    """Sign -> glyph of the list, or a private character for a sign that gets none. Same arguments, same answer."""
    counted = Counter(w for line in lines for w in line)
    words = sorted(counted.items(), key=lambda x: (-x[1], x[0]))
    uses = Counter("".join(w for line in lines for w in line))
    signs = sorted(uses, key=lambda s: (-uses[s], s))
    glyphs = grammar().glyphs
    n, size = len(glyphs), max(len(glyphs), len(signs))
    known = expected_threes(glyphs)
    table = np.full((size + 1,) * 3, np.log2(SMOOTH))
    places = [*range(n), size]                              # the word edge moves to the last place
    table[np.ix_(places, places, places)] = known
    place = {s: i for i, s in enumerate(signs)}
    threes: Counter[tuple[int, int, int]] = Counter()
    for w, k in words:
        row = [size, size, *(place[s] for s in w), size]
        for x in zip(row, row[1:], row[2:], strict=False):
            threes[x] += k
    rows = np.array(sorted(threes), dtype=np.int64)
    counts = np.array([threes[x] for x in sorted(threes)], dtype=np.float64)
    usual = np.exp2(known[:, :, :n]).mean(axis=(0, 1))
    rank = [*np.argsort(-usual, kind="stable").tolist(), *range(n, size)]
    swaps = np.array([(a, b) for a in range(size) for b in range(a)], dtype=np.int64)
    rng, found = np.random.default_rng(seed), []
    for start in range(starts):
        key = np.array([*rank, size], dtype=np.int64)
        if start:
            order = np.argsort(np.arange(size) + rng.normal(0, 4, size), kind="stable")
            key[:size] = key[:size][order]
        found.append((_climb(rows, counts, key, table, rng.permutation(swaps)), key))
    found.sort(key=lambda x: -x[0])
    best, answer = -1, [""] * len(signs)
    for _, key in found[:3]:
        shown = [glyphs[k] if k < n else chr(NO_GLYPH + int(k)) for k in key[:len(signs)]]
        free = [c for c in glyphs if c not in shown]        # glyphs without a sign can still be swapped in
        extra = [chr(NO_SIGN + i) for i in range(len(free))]
        shown += free
        legal = _polish(words, [*signs, *extra], shown)
        if legal > best:
            best, answer = legal, shown[:len(signs)]
    return dict(zip(signs, answer, strict=True))


def signs_of(alignment: dict[str, str]) -> dict[str, str]:
    """Glyph -> sign, for every glyph of the list."""
    back = {g: s for s, g in alignment.items()}
    return {g: back.get(g, chr(NO_SIGN + i)) for i, g in enumerate(grammar().glyphs)}
