"""The code part of the key: which written words stand for which entry of the word list.

The value of a full key, in bits, is the sum of
- for each written word, log2 P(its letters | the 4 letters before) - log2 P(its letters alone). This is what the
  neighbours say about the word. A word earns nothing by being short or frequent;
- for each different written word that is spelled, how much better or worse than usual its letters are, in itself;
- for each code, a fee, and a price when its place by frequency is far from the place of its entry in the word list.

Written words are numbered by frequency, the most frequent first. Only the first ones can be codes. entry[t] is the
entry of word t, or -1 when it is spelled.
"""
from __future__ import annotations

from typing import Any

import numpy as np
from numba import njit
from scipy.optimize import linear_sum_assignment

NO_WORD = -1e6


@njit(cache=True)
def alone(letters: Any, size: int, table: Any) -> float:
    """log2 P of some letters after a boundary sign."""
    a, out = table.shape[1], 0.0
    context = a**4 - 1
    for k in range(size):
        out += table[context, letters[k]]
        context = (context * a + letters[k]) % a**4
    return float(out)


@njit(cache=True)
def _in_place(i: int, text: Any, out: Any, size: Any, table: Any) -> float:
    """log2 P of the letters of word i after the letters of the words before it."""
    a, t = table.shape[1], text[i]
    context, unit, found, j = 0, 1, 0, i - 1
    while found < 4 and j >= 0:
        u = text[j]
        for k in range(size[u] - 1, -1, -1):
            context += unit * out[u, k]
            unit *= a
            found += 1
            if found == 4:
                break
        j -= 1
    while found < 4:
        context += unit * (a - 1)
        unit *= a
        found += 1
    value = 0.0
    for k in range(size[t]):
        value += table[context, out[t, k]]
        context = (context * a + out[t, k]) % a**4
    return float(value)


@njit(cache=True)
def _put(t: int, e: int, out: Any, size: Any, own: Any, spell: Any, words: Any) -> None:
    """Give word t the letters of entry e, or its spelling for -1. own is the cost of its letters alone."""
    letters, sizes, costs = (spell[0], spell[1], spell[2]) if e < 0 else (words[0], words[1], words[2])
    row = t if e < 0 else e
    size[t] = sizes[row]
    own[t] = costs[row]
    for k in range(sizes[row]):
        out[t, k] = letters[row, k]


@njit(cache=True)
def _touched(t: int, u: int, stamp: int, mark: Any, changed: Any, text: Any, first: Any, places: Any,
             size: Any) -> int:
    """Put into changed the places whose cost can change when words t and u get other letters."""
    count = 0
    for s in (t, u):
        if s < 0:
            continue
        for k in range(first[s], first[s + 1]):
            i, after = places[k], 0
            while i < len(text) and after < 4:
                if mark[i] != stamp:
                    mark[i] = stamp
                    changed[count] = i
                    count += 1
                i += 1
                if i < len(text) and text[i] != t and text[i] != u:
                    after += size[text[i]]
                    if after >= 4 and mark[i] != stamp:
                        mark[i] = stamp
                        changed[count] = i
                        count += 1
    return count


@njit(cache=True)
def evaluate(text: Any, entry: Any, spell: Any, words: Any, spelled: Any, coded: Any, table: Any) -> float:
    """The whole value, from nothing."""
    out, size, own = _decoded(entry, spell, words)
    value = 0.0
    for i in range(len(text)):
        value += _in_place(i, text, out, size, table) - own[text[i]]
    for t in range(len(entry)):
        value += spelled[t] if entry[t] < 0 else coded[t, entry[t]]
    return value


@njit(cache=True)
def _decoded(entry: Any, spell: Any, words: Any) -> Any:
    types = len(entry)
    out = np.zeros((types, max(spell[0].shape[1], words[0].shape[1])), np.int64)
    size, own = np.zeros(types, np.int64), np.zeros(types)
    for t in range(types):
        _put(t, entry[t], out, size, own, spell, words)
    return out, size, own


@njit(cache=True)
def gains(text: Any, first: Any, places: Any, entry: Any, spell: Any, words: Any, spelled: Any, coded: Any,
          table: Any) -> Any:
    """[t, e] = what it brings to read word t as entry e and not as spelled, while all other words stay as they are."""
    can, entries = coded.shape
    out, size, own = _decoded(entry, spell, words)
    mark, changed = np.full(len(text), -1, np.int64), np.empty(len(text), np.int64)
    result = np.empty((can, entries))
    for t in range(can):
        count = _touched(t, -1, t, mark, changed, text, first, places, size)
        base = 0.0
        for e in range(-1, entries):
            _put(t, e, out, size, own, spell, words)
            value = spelled[t] if e < 0 else coded[t, e]
            for k in range(count):
                i = changed[k]
                value += _in_place(i, text, out, size, table) - own[text[i]]
            if e < 0:
                base = value
            else:
                result[t, e] = value - base
        _put(t, entry[t], out, size, own, spell, words)
    return result


@njit(cache=True)
def refine(text: Any, first: Any, places: Any, start: Any, spell: Any, words: Any, spelled: Any, coded: Any,
           table: Any, trials: int, hot: float, cold: float, seed: int) -> Any:
    """Anneal the entries. A trial gives word t another entry (or none); the word that had it gets the old one of t."""
    np.random.seed(seed)
    can, entries = coded.shape
    entry = start.copy()
    out, size, own = _decoded(entry, spell, words)
    holder = np.full(entries, -1, np.int64)
    for t in range(can):
        if entry[t] >= 0:
            holder[entry[t]] = t
    old = np.empty(len(text))
    for i in range(len(text)):
        old[i] = _in_place(i, text, out, size, table) - own[text[i]]
    new, mark, changed = old.copy(), np.full(len(text), -1, np.int64), np.empty(len(text), np.int64)
    score, best, best_entry = 0.0, 0.0, entry.copy()
    for trial in range(trials):
        t = np.random.randint(can)
        kind = np.random.random()
        if kind < 0.1:
            e = -1
        elif kind < 0.5:
            e = np.random.randint(entries)
        else:                                          # an entry with a place near the place of the word
            e = int((t + 2) * 2.0 ** np.random.normal(0.0, 1.0)) - 2
        was = entry[t]
        if e == was or e < -1 or e >= entries:
            continue
        u = holder[e] if e >= 0 else -1
        count = _touched(t, u, trial, mark, changed, text, first, places, size)
        _put(t, e, out, size, own, spell, words)
        gain = (spelled[t] if e < 0 else coded[t, e]) - (spelled[t] if was < 0 else coded[t, was])
        if u >= 0:
            _put(u, was, out, size, own, spell, words)
            gain += (spelled[u] if was < 0 else coded[u, was]) - coded[u, e]
        for k in range(count):
            i = changed[k]
            new[i] = _in_place(i, text, out, size, table) - own[text[i]]
            gain += new[i] - old[i]
        heat = hot * (cold / hot) ** (trial / trials)
        if gain >= 0 or gain > heat * np.log2(1.0 - np.random.random()):
            score += gain
            for k in range(count):
                old[changed[k]] = new[changed[k]]
            entry[t] = e
            if u >= 0:
                entry[u] = was
            if was >= 0:
                holder[was] = u
            if e >= 0:
                holder[e] = t
            if score > best + 1e-9:
                best, best_entry = score, entry.copy()
        else:
            _put(t, was, out, size, own, spell, words)
            if u >= 0:
                _put(u, e, out, size, own, spell, words)
    return best_entry


def assign(gain: Any, types: int) -> Any:
    """The best choice of at most one word for each entry. A word whose best gain is not above zero stays spelled."""
    can, entries = gain.shape
    entry = np.full(types, -1, np.int64)
    rows, columns = linear_sum_assignment(np.hstack([gain, np.zeros((can, can))]), maximize=True)
    for t, e in zip(rows, columns, strict=True):
        if e < entries and gain[t, e] > 0:
            entry[t] = e
    return entry
