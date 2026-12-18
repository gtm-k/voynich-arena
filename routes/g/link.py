"""The edge link: information between the last glyph of a word and the first glyph of the next.

Every number is an observed value minus the mean of a null, and every bootstrap draw repeats that
subtraction, because resampled sheets raise the plain mutual information of both by about the same amount.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
from numpy.typing import NDArray

from routes.g.text import CERTAIN, KINDS, LINE_END, GLine

Array = NDArray[Any]
MIN_SUPPORT = 100
SHUFFLES = 100
MATCHES = 50
DRAWS = 2000


@dataclass(frozen=True)
class Junctions:
    """One entry for each place where two words meet. left and right are word numbers."""
    glyphs: str
    sheets: tuple[str, ...]
    line_of: Array   # line number of each word
    first: Array     # first glyph of each word, -1 when it is not readable
    last: Array
    left: Array
    right: Array
    kind: Array      # index in KINDS
    sheet: Array
    stratum: Array
    label: Array     # section and language of the page
    position: Array  # 0 first junction of the line, 1 middle, 2 last, 3 line end


def junctions(lines: Sequence[GLine]) -> Junctions:
    glyphs = "".join(sorted({c for ln in lines for w in ln.words for c in (w[0], w[-1])} - {"?"}))
    sheets = tuple(sorted({ln.sheet for ln in lines}))
    strata, labels = sorted({ln.stratum for ln in lines}), sorted({ln.label for ln in lines})
    words: list[str] = []
    line_of: list[int] = []
    rows: list[tuple[int, ...]] = []
    start = 0
    for i, ln in enumerate(lines):
        words += ln.words
        line_of += [i] * len(ln.words)
        here = (sheets.index(ln.sheet), strata.index(ln.stratum), labels.index(ln.label))
        end = start + len(ln.words)
        for j, gap in enumerate(ln.gaps):
            position = 0 if j == 0 else 2 if j == len(ln.gaps) - 1 else 1
            rows.append((start + j, start + j + 1, KINDS.index(gap), *here, position))
        if ln.runs_on and i + 1 < len(lines) and lines[i + 1].page == ln.page:
            rows.append((end - 1, end, KINDS.index(LINE_END), *here, 3))
        start = end
    cols = np.array(rows, dtype=np.int64).reshape(-1, 7).T
    return Junctions(glyphs, sheets, np.array(line_of), np.array([glyphs.find(w[0]) for w in words]),
                     np.array([glyphs.find(w[-1]) for w in words]), *cols)


def count_tables(sheet: Array, a: Array, b: Array, sheets: int, g: int) -> Array:
    """Pair counts [sheet, g * g]. A pair with a glyph that is not readable is left out."""
    ok = (a >= 0) & (b >= 0)
    cell = (sheet[ok] * g + a[ok]) * g + b[ok]
    return np.bincount(cell, minlength=sheets * g * g).reshape(sheets, g * g).astype(np.float64)


def _xlogx(x: Array) -> Array:
    return x * np.log2(np.where(x > 0, x, 1.0))


def information(tables: Array, g: int) -> Array:
    """Mutual information in bits of count tables [..., g * g]; NaN for an empty table."""
    t = tables.reshape(*tables.shape[:-1], g, g)
    n = t.sum((-1, -2))
    total = (_xlogx(t).sum((-1, -2)) - _xlogx(t.sum(-1)).sum(-1) - _xlogx(t.sum(-2)).sum(-1) + _xlogx(n))
    return np.where(n > 0, total / np.where(n > 0, n, 1.0), np.nan)


def sheet_weights(sheets: int, draws: int, seed: int) -> Array:
    """Row 0 is the sample itself; each other row is one bootstrap draw of sheets."""
    drawn = np.random.default_rng(seed).multinomial(sheets, np.full(sheets, 1 / sheets), size=draws)
    return np.vstack([np.ones(sheets), drawn]).astype(np.float64)


def excess(weights: Array, observed: Array, null: Array, g: int) -> Array:
    """Mean information of the observed tables minus that of the null tables, for each row of weights.
    observed and null are [sheet, repeat, g * g]."""
    sheets, split = observed.shape[0], observed.shape[1]
    both = np.concatenate([observed, null], axis=1)
    flat, out = both.reshape(sheets, -1), []
    for k in range(0, len(weights), 40):
        info = information((weights[k:k + 40] @ flat).reshape(-1, both.shape[1], g * g), g)
        out.append(info[:, :split].mean(1) - info[:, split:].mean(1))
    return np.concatenate(out)


def interval(values: Array) -> dict[str, Any]:
    """Row 0 is the value; the others give the 95% percentile interval. Empty draws are counted."""
    drawn = values[1:][np.isfinite(values[1:])]
    low, high = np.percentile(drawn, [2.5, 97.5])
    return {"value": float(values[0]), "low": float(low), "high": float(high),
            "bootstrap_mean": float(drawn.mean()), "draws_used": int(len(drawn))}


def shuffled_words(line_of: Array, rng: np.random.Generator) -> Array:
    """A new word order in which every word stays in its line."""
    return np.lexsort((rng.random(len(line_of)), line_of))


def link_draws(j: Junctions, kinds: Sequence[str], weights: Array, seed: int) -> tuple[Array, dict[str, Any]]:
    """Edge link of some kinds of junction taken together, with the in-line shuffle as null.
    Words move inside their line; the gaps keep their places and kinds."""
    g, s = len(j.glyphs), len(j.sheets)
    use = np.isin(j.kind, [KINDS.index(k) for k in kinds])
    left, right, sheet = j.left[use], j.right[use], j.sheet[use]
    seen = count_tables(sheet, j.last[left], j.first[right], s, g)
    rng, null = np.random.default_rng(seed), np.empty((s, SHUFFLES, g * g))
    for k in range(SHUFFLES):
        order = shuffled_words(j.line_of, rng)
        null[:, k] = count_tables(sheet, j.last[order[left]], j.first[order[right]], s, g)
    total, expected = seen.sum(0).reshape(g, g), null.sum(0).mean(0).reshape(g, g)
    info: dict[str, Any] = {"junctions": int(total.sum()), "dropped_unreadable": int(use.sum() - total.sum()),
                            "sheets": int((seen.sum(1) > 0).sum())}
    if total.sum() < MIN_SUPPORT:
        return np.full(len(weights), np.nan), info
    info |= {"plain_information": float(information(seen.sum(0), g)),
             "first_glyph_entropy": float(-_xlogx(total.sum(0) / total.sum()).sum()),
             "largest_pairs": _pairs(total, expected, j.glyphs)}
    return excess(weights, seen[:, None], null, g), info


def _pairs(total: Array, expected: Array, glyphs: str) -> list[dict[str, Any]]:
    """The eight pairs whose count differs most from the shuffles."""
    g, change = len(glyphs), np.abs(total - expected).ravel()
    return [{"pair": glyphs[c // g] + " " + glyphs[c % g], "count": int(total.ravel()[c]),
             "shuffled": round(float(expected.ravel()[c]), 1)} for c in np.argsort(-change, kind="stable")[:8]]


def _codes(*columns: Array) -> Array:
    return np.unique(np.column_stack(columns), axis=0, return_inverse=True)[1].ravel()


def _pick(code: Array, quota: Array, rng: np.random.Generator) -> Array:
    """Random members of each code, as many as its quota."""
    order = np.lexsort((rng.random(len(code)), code))
    ranked = code[order]
    rank = np.arange(len(code)) - np.searchsorted(ranked, ranked)
    return order[rank < quota[ranked]]


def matched_draws(j: Junctions, kind: str, weights: Array, seed: int,
                  by: Literal["page", "sheet"] = "page") -> tuple[Array, Array, dict[str, Any]]:
    """Matched link at this kind and at certain spaces, on samples of equal size that agree in left glyph,
    in place in the line (first, middle, last junction; a line end is matched without it), and in section
    and language: those of the page, or with by="sheet" those that hold most words of the sheet.

    This is not the edge link of link_draws. The null deals the right glyphs anew inside each sheet and
    place, 50 times, so it keeps both sets of glyphs. The samples are matched once, before the bootstrap:
    in a draw of sheets their sizes can differ, and the intervals are conditional on these matches."""
    g, s = len(j.glyphs), len(j.sheets)
    a, b = j.last[j.left], j.first[j.right]
    ok = (a >= 0) & (b >= 0)
    one = np.flatnonzero(ok & (j.kind == KINDS.index(kind)))
    two = np.flatnonzero(ok & (j.kind == KINDS.index(CERTAIN)))
    place = np.zeros_like(j.position) if kind == LINE_END else j.position
    both = np.concatenate([one, two])
    code = _codes((j.label if by == "page" else j.stratum)[both], place[both], a[both])
    c1, c2 = code[:len(one)], code[len(one):]
    codes = int(code.max(initial=-1)) + 1
    quota = np.minimum(np.bincount(c1, minlength=codes), np.bincount(c2, minlength=codes))
    info = {"of": int(len(one)), "matched": int(quota.sum()), "sheets": int(len(np.unique(j.sheet[one])))}
    if quota.sum() < MIN_SUPPORT:
        return np.full(len(weights), np.nan), np.full(len(weights), np.nan), info
    rng, result = np.random.default_rng(seed), []
    for members, own in ((one, c1), (two, c2)):
        seen, null = np.empty((s, MATCHES, g * g)), np.empty((s, MATCHES, g * g))
        for k in range(MATCHES):
            m = members[_pick(own, quota, rng)]
            block = _codes(j.sheet[m], place[m])
            held = np.argsort(block, kind="stable")
            dealt = np.empty_like(m)
            dealt[held] = m[np.lexsort((rng.random(len(m)), block))]
            seen[:, k] = count_tables(j.sheet[m], a[m], b[m], s, g)
            null[:, k] = count_tables(j.sheet[m], a[m], b[dealt], s, g)
        result.append(excess(weights, seen, null, g))
    return result[0], result[1], info


def inside_pairs(lines: Sequence[GLine], j: Junctions) -> tuple[Array, Array, Array]:
    """Sheet, glyph and next glyph of every neighbour pair inside a word, over the edge glyphs."""
    rows = [(j.sheets.index(ln.sheet), j.glyphs.find(x), j.glyphs.find(y))
            for ln in lines for w in ln.words for x, y in zip(w, w[1:], strict=False)]
    cols = np.array(rows, dtype=np.int64).reshape(-1, 3).T
    return cols[0], cols[1], cols[2]


def inside_share(lines: Sequence[GLine], j: Junctions, weights: Array) -> dict[str, Any]:
    """For each kind: its pairs as a mixture of two references, pairs inside words and pairs across certain
    spaces. share_like_inside is the fitted weight of the first reference, not a count of pairs.
    pairs_nearer_inside is such a count: the pairs that are more likely inside a word than at a space.
    Both references leave out the sheet that is judged. "inside" is a check that should give about 1."""
    g, s, steps = len(j.glyphs), len(j.sheets), np.linspace(0, 1, 101)
    a, b = j.last[j.left], j.first[j.right]
    sure = j.kind == KINDS.index(CERTAIN)
    isheet, ia, ib = inside_pairs(lines, j)
    chance = []
    for table in (count_tables(isheet, ia, ib, s, g), count_tables(j.sheet[sure], a[sure], b[sure], s, g)):
        rest = (table.sum(0) - table).reshape(s, g, g) + 0.5
        chance.append(rest / rest.sum(-1, keepdims=True))
    groups = {k: (j.sheet[j.kind == i], a[j.kind == i], b[j.kind == i]) for i, k in enumerate(KINDS)}
    groups["inside"] = (isheet, ia, ib)
    out: dict[str, Any] = {}
    for name, (sheet, x, y) in groups.items():
        table = count_tables(sheet, x, y, s, g).reshape(s, g, g)
        n = table.sum()
        if n < MIN_SUPPORT:
            out[name] = {"junctions": int(n), "status": "no support"}
            continue
        fit = np.stack([(table * np.log2(p * chance[0] + (1 - p) * chance[1])).sum((1, 2)) for p in steps], 1)
        score = (table * np.log2(chance[0] / chance[1])).sum((1, 2))
        size = np.maximum(weights @ table.sum((1, 2)), 1)
        out[name] = {"junctions": int(n), "pairs_nearer_inside": int(table[chance[0] > chance[1]].sum()),
                     "share_like_inside": interval(steps[np.argmax(weights @ fit, axis=1)]),
                     "bits_for_inside_over_space": interval((weights @ score) / size)}
    return out
