"""Do words that follow a drawing mark inside a line start in a special way? Lines, features and the test.

The prediction is results/g/restart-prediction.md. It names the sheets below: those that were in the folder of
the attempt that found the pattern ("old"), and all other open sheets ("new").
"""
from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from math import comb
from pathlib import Path
from typing import Any, Literal

import numpy as np
from numpy.typing import NDArray

from arena.core.ivtff import read_pages
from arena.core.sheets import read_rows
from arena.core.units import glyph_words

Array = NDArray[Any]
Which = Literal["old", "new"]
OLD_SHEETS = frozenset("A1 A2 A3 A4 B1 B4 C2 D2 D4 E1 F2 F3 F4 G4 M2 M3 O1 O2 S1".split())
FILES = {"ZL": ("ZL3b-n.txt", "page"), "IT": ("IT2a-n.txt", "it2a"), "GC": ("GC2a-n.txt", "gc2a")}
FIRST, SPACE, MARK, OTHER = "first", "space", "mark", "other mark"
# v101 signs of GC2a, read off against ZL on the old sheets: y, then k t p f, then the benched forms.
V101 = str.maketrans({"9": "y", "(": "y", "h": "k", "k": "t", "g": "p", "j": "p", "u": "f",
                      "y": "r", "H": "K", "K": "T", "L": "T", "G": "P", "J": "P", "U": "F", "8": "d", "7": "d"})
TALL, BENCHED = "ktpf", "KTPF"
EXACT_SHEETS, FLIPS, DRAWS = 20, 200_000, 2000
MORE, FEWER = "more", "fewer"           # the predicted direction of a one-sided test


@dataclass(frozen=True)
class MarkedLine:
    """One paragraph line. kinds[i] says what stands before words[i]."""
    sheet: str
    page: str
    section: str
    language: str
    locus: str
    opens: bool              # first line of a paragraph
    words: tuple[str, ...]
    kinds: tuple[str, ...]


def cut(raw: str, v101: bool = False) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Words and what stands before each. Uncertain spaces are joined, as in the arena's text units."""
    words: list[str] = []
    kinds: list[str] = []
    before = FIRST
    for part in re.split(r"(<[-~]>)", re.sub(r"<!.*?>", "", raw)):
        if part in ("<->", "<~>"):
            if words and before != MARK:
                before = MARK if part == "<->" else OTHER
            continue
        for word in _v101_words(part) if v101 else glyph_words(part):
            words.append(word)
            kinds.append(before)
            before = SPACE
    return tuple(words), tuple(kinds)


def _v101_words(raw: str) -> list[str]:
    """Words of GC2a. Only y, d and the tall signs get their EVA letter; other signs stay as they are."""
    t = re.sub(r"<.*?>", "", raw)
    t = re.sub(r"\[([^:\]]*):[^\]]*\]", r"\1", t)
    t = re.sub(r"@\d+;", "#", t)
    return [w.translate(V101) for w in re.split(r"[.\s]+", re.sub(r"[{}',]", "", t)) if w]


def load(root: Path, which: Which, source: str = "ZL") -> list[MarkedLine]:
    """Paragraph lines of the old or the new open sheets in one transliteration."""
    name, column = FILES[source]
    pages = {p.name: p for p in read_pages(root / "data" / "open" / "text" / name)}
    out = []
    for row in read_rows(root / "data" / "sheets.csv"):
        found = pages.get(getattr(row, column))
        if row.use != "open" or (row.sheet in OLD_SHEETS) != (which == "old") or found is None:
            continue
        for line in found.lines:
            words, kinds = cut(line.raw, source == "GC")
            if line.kind.startswith("P") and words:
                out.append(MarkedLine(row.sheet, row.page, row.section, row.language, line.num, line.para_start,
                                      words, kinds))
    return out


def absent(root: Path, source: str) -> dict[str, list[str]]:
    """Open pages that a transliteration does not hold. load() leaves them out, so a run prints this list."""
    name, column = FILES[source]
    pages = {p.name for p in read_pages(root / "data" / "open" / "text" / name)}
    rows = [r for r in read_rows(root / "data" / "sheets.csv") if r.use == "open" and getattr(r, column) not in pages]
    return {"old": [r.page for r in rows if r.sheet in OLD_SHEETS],
            "new": [r.page for r in rows if r.sheet not in OLD_SHEETS]}


# A feature looks at the word before and the word after. None: not readable, so the place is left out.
Feature = Callable[[str, str], bool | None]


def _starts(first: str, second: str = "") -> Feature:
    def feature(before: str, word: str) -> bool | None:
        need = word[:2] if second else word[:1]
        if "?" in need:
            return None
        return word[0] in first and (not second or (len(word) > 1 and word[1] in second))
    return feature


def tall_with_or_without_y(before: str, word: str) -> bool | None:
    """Not in the prediction: made after the count, so it gets no p value."""
    return None if "?" in word[:2] else word[0] in TALL or (word[0] == "y" and len(word) > 1 and word[1] in TALL)


def _both_d(before: str, word: str) -> bool | None:
    return None if "?" in (before[-1:], word[0]) else before[-1:] == "d" and word[0] == "d"


def _y_not_tall(before: str, word: str) -> bool | None:
    return None if "?" in word[:2] else word[0] == "y" and (len(word) == 1 or word[1] not in TALL + BENCHED)


PRIMARY = "y + k/t/p/f"
FEATURES: dict[str, Feature] = {
    PRIMARY: _starts("y", TALL),
    "y + k/t/p/f, benched too": _starts("y", TALL + BENCHED),
    "y, then no tall sign": _y_not_tall,
    "bare k/t/p/f": _starts(TALL),
    "o + k/t/p/f": _starts("o", TALL),
    "d on both sides": _both_d}
# Fewer bare tall signs were predicted. A pair of signs is no property of one word, so dealing words says nothing on it.
TAILS: dict[str, str | None] = {"bare k/t/p/f": FEWER, "d on both sides": None}
Key = Callable[[MarkedLine, int], Any]


def same_place(ln: MarkedLine, i: int) -> Any:
    """Place in the line: words before it (6 or more are one class) and words after it (5 or more are one class)."""
    return min(i, 6), min(len(ln.words) - 1 - i, 5)


def same_line_and_length(ln: MarkedLine, i: int) -> Any:
    return ln.page, ln.locus, len(ln.words[i])


def tally(lines: Iterable[MarkedLine], feature: Feature, kind: str = MARK,
          key: Key | None = None) -> tuple[list[str], Array]:
    """For each class (a line, if no other key is given) with places of this kind and ordinary spaces: its sheet, and
    places, hits there, spaces, hits there. A class never holds two sheets."""
    classes: dict[Any, list[int]] = {}
    for n, ln in enumerate(lines):
        for i, (what, word) in enumerate(zip(ln.kinds, ln.words, strict=True)):
            seen = feature(ln.words[i - 1] if i else "", word) if what in (kind, SPACE) else None
            if seen is not None:
                row = classes.setdefault((ln.sheet, key(ln, i) if key else n), [0, 0, 0, 0])
                at = 0 if what == kind else 2
                row[at] += 1
                row[at + 1] += seen
    used = [(sheet, row) for (sheet, _), row in classes.items() if row[0] and row[2]]
    return [sheet for sheet, _ in used], np.array([row for _, row in used], dtype=np.int64).reshape(-1, 4)


def surplus(table: Array) -> Array:
    """Hits after marks minus the number expected when the words of the line are dealt to its places at random."""
    m, hm, s, hs = table.T
    return np.asarray(hm - m * (hm + hs) / (m + s))


def flip_p(by_sheet: Array, seed: int = 0) -> float:
    """One-sided: share of sign flips of whole sheets whose sum is at least the observed sum."""
    d = by_sheet[np.abs(by_sheet) > 1e-12]
    if not len(d):
        return 1.0
    if len(d) <= EXACT_SHEETS:
        sums = np.zeros(1)
        for x in d:
            sums = np.concatenate([sums + x, sums - x])
        return float((sums >= d.sum() - 1e-9).mean())
    signs = np.random.default_rng(seed).integers(0, 2, (FLIPS, len(d)), dtype=np.int8) * 2 - 1
    return float(((signs @ d >= d.sum() - 1e-9).sum() + 1) / (FLIPS + 1))


def exchange_p(table: Array, tail: str = MORE) -> float:
    """One-sided and exact: chance of at least this many hits after marks when words change places inside lines.
    Tail "fewer": the chance of at most this many."""
    chance = np.ones(1)
    for m, hm, s, hs in table.tolist():
        h = hm + hs
        if h:
            chance = np.convolve(chance, [comb(h, k) * comb(m + s - h, m - k) / comb(m + s, m) for k in range(m + 1)])
    hits = int(table[:, 1].sum())
    return float(min((chance[hits:] if tail == MORE else chance[:hits + 1]).sum(), 1.0))


def compare(lines: Sequence[MarkedLine], feature: Feature, kind: str = MARK, seed: int = 0,
            tail: str | None = MORE) -> dict[str, Any]:
    return summary(*tally(lines, feature, kind), seed, tail)


def summary(names: Sequence[str], table: Array, seed: int = 0, tail: str | None = MORE) -> dict[str, Any]:
    """Counts, the excess in percentage points inside classes, and both tests in the predicted direction (none
    without a tail)."""
    if not len(table):
        return {"places": 0}
    sheets = sorted(set(names))
    at = np.array([sheets.index(s) for s in names])
    d = np.bincount(at, surplus(table), len(sheets))
    m, hm, s, hs = table.T
    size = np.bincount(at, m * s / (m + s), len(sheets))
    drawn = np.random.default_rng(seed).multinomial(len(sheets), np.full(len(sheets), 1 / len(sheets)), DRAWS)
    low, high = np.percentile(100 * (drawn @ d) / (drawn @ size), [2.5, 97.5])
    out = {"lines": len(table), "sheets": len(sheets), "places": int(m.sum()), "hits": int(hm.sum()),
           "spaces": int(s.sum()), "hits_at_spaces": int(hs.sum()),
           "percent": round(100 * float(hm.sum() / m.sum()), 2),
           "percent_at_spaces": round(100 * float(hs.sum() / s.sum()), 2),
           "excess_points": round(100 * float(d.sum() / size.sum()), 2),
           "by_sheet": {x: [int(v) for v in np.array([m, hm, s, hs])[:, at == i].sum(1)]
                        for i, x in enumerate(sheets)}}
    if len(sheets) >= 5:
        out |= {"low": round(float(low), 2), "high": round(float(high), 2),
                "low_not_rounded": float(low), "high_not_rounded": float(high)}
    if tail:
        way = d if tail == MORE else -d
        out |= {"p_direction": tail, "p_sheet_flip": flip_p(way, seed), "p_exchange": exchange_p(table, tail)}
        if len(sheets) >= 5:
            out["p_exchange_without_strongest_sheet"] = exchange_p(table[at != int(np.argmax(way))], tail)
    return out


def by_group(lines: Sequence[MarkedLine], field: str) -> dict[str, list[MarkedLine]]:
    out: defaultdict[str, list[MarkedLine]] = defaultdict(list)
    for ln in lines:
        out[getattr(ln, field)].append(ln)
    return dict(sorted(out.items()))
