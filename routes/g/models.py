"""Bits per symbol and per glyph of every model on the validation sheets, with paired bootstrap intervals over sheets.

Settings (n-gram order, classes and smoothing of the hidden-unit model) are chosen inside the fit sheets:
one sheet in four is held out, by a hash order. The validation sheets play no part in a choice.
"""
from __future__ import annotations

import hashlib
from collections.abc import Sequence
from concurrent.futures import Executor
from typing import Any

import numpy as np

from routes.g.link import DRAWS, Array, interval, sheet_weights
from routes.g.ngram import LineStart, NGram, PageLine
from routes.g.segmental import Segmental
from routes.g.text import GLine, stream

ORDERS = (1, 2, 3, 4, 5)
MODES: tuple[LineStart, ...] = ("reset", "carry", "blind")
CLASSES = (1, 4, 8, 16, 32)
STRENGTHS = (10.0, 100.0, 1000.0)
STARTS = 3
BEYOND = ((32, 3.0), (64, 3.0))  # checked after the grid, on the inner split; also 64 classes at the chosen strength
LONG = 300
PLACES = ("1", "2", "3", "rest")


def inner_split(lines: Sequence[GLine]) -> tuple[list[GLine], list[GLine]]:
    def rank(sheet: str) -> bytes:
        return hashlib.sha256(f"voynich-g-inner-v1:{sheet}".encode()).digest()
    held = set(sorted({ln.sheet for ln in lines}, key=rank)[::4])
    return [ln for ln in lines if ln.sheet not in held], [ln for ln in lines if ln.sheet in held]


def pairs(lines: Sequence[GLine]) -> list[PageLine]:
    return [(ln.page, stream(ln)) for ln in lines]


def ngram_bits(fit: list[PageLine], test: list[PageLine], order: int, mode: LineStart) -> list[float]:
    return NGram(order, mode).fit(fit).bits(test)


def segmental_bits(fit: list[str], test: list[str], classes: int, strength: float, seed: int) -> tuple[float, Array]:
    """Penalised likelihood of the final parameters on the fit text, and bits of the test lines."""
    model = Segmental(classes, strength)
    return model.fit(fit, seed)[-1], model.bits(test)


def long_fit(fit: list[str], held: list[str], classes: int, strength: float, seed: int) -> list[dict[str, float]]:
    """One setting fitted for 300 rounds: objective and bits per symbol of the held-out lines on the way."""
    model, marks = Segmental(classes, strength), []
    size = sum(map(len, held))
    trace = model.fit(fit, seed, LONG, lambda n: marks.append((n, float(model.bits(held).sum()) / size)))
    return [{"rounds": n, "objective": trace[n], "held_bits_per_symbol": b} for n, b in marks]


def beyond_grid(inner: list[str], held: list[str], chosen: tuple[int, float], seed: int,
                pool: Executor) -> dict[str, Any]:
    """Would a larger model, less smoothing or longer fitting score better? Inside the fit sheets only.
    This is reported beside the result and changes no choice."""
    size = sum(map(len, held))
    settings = [*BEYOND, (64, chosen[1])]
    jobs = [pool.submit(segmental_bits, inner, held, k, s, seed) for k, s in settings]
    path = pool.submit(long_fit, inner, held, *chosen, seed)
    return {"inner_bits_per_symbol": {f"{k} classes, strength {s:g}": float(job.result()[1].sum()) / size
                                      for (k, s), job in zip(settings, jobs, strict=True)},
            "chosen_setting_by_rounds": path.result()}


def starts_of(lines: Sequence[GLine]) -> list[str]:
    """How each line starts: after a line that runs on, after another line of the page, or as its first."""
    out = []
    for before, ln in zip([None, *lines[:-1]], lines, strict=True):
        same = before is not None and before.page == ln.page
        out.append("first of page" if not same else "continuation" if before and before.runs_on else "other start")
    return out


def start_gains(fit: Sequence[GLine], judged: Sequence[GLine], order: int, seed: int) -> dict[str, Any]:
    """Where the n-gram gains from the line start. Differences in bits for each line; above zero: reset is better.
    The split by kind of start is exploratory: it was chosen after the main result was seen."""
    by = {m: NGram(order, m).fit(pairs(fit)).symbol_bits(pairs(judged)) for m in MODES}
    sheets, kinds = sorted({ln.sheet for ln in judged}), np.array(starts_of(judged))
    at = np.array([sheets.index(ln.sheet) for ln in judged])
    weights = sheet_weights(len(sheets), DRAWS, seed)

    def mean(values: Array, use: Array) -> dict[str, Any]:
        lines = np.maximum(weights @ np.bincount(at[use], minlength=len(sheets)), 1)
        return interval(weights @ np.bincount(at[use], values[use], len(sheets)) / lines)

    total = {m: np.array([sum(x) for x in by[m]]) for m in MODES}
    every = np.ones(len(judged), dtype=bool)
    cuts = {"1": slice(0, 1), "2": slice(1, 2), "3": slice(2, 3), "rest": slice(3, None)}
    place = {p: np.array([sum(b[cuts[p]]) - sum(r[cuts[p]]) for b, r in zip(by["blind"], by["reset"], strict=True)])
             for p in PLACES}
    return {"order": order, "unit": "bits for each line",
            "by_start": {k: {"starts": int((kinds == k).sum()),
                             "carry_minus_reset": mean(total["carry"] - total["reset"], kinds == k),
                             "blind_minus_reset": mean(total["blind"] - total["reset"], kinds == k)}
                         for k in ("continuation", "other start", "first of page") if (kinds == k).any()},
            "blind_minus_reset_by_place": {p: mean(v, every) for p, v in place.items()},
            "blind_minus_reset_for_each_line": mean(total["blind"] - total["reset"], every)}


def score(lines: Sequence[GLine], bits: dict[str, Array], against: list[tuple[str, str]], seed: int) -> dict[str, Any]:
    """Bits of each model, and differences (first minus second; below zero: the first is better).
    Per symbol: glyphs, spaces and line ends all count. Per glyph: the same bits, divided by glyphs only."""
    sheets = sorted({ln.sheet for ln in lines})
    at = np.array([sheets.index(ln.sheet) for ln in lines])
    weights = sheet_weights(len(sheets), DRAWS, seed)
    symbols = np.bincount(at, [len(stream(ln)) for ln in lines], len(sheets))
    glyphs = np.bincount(at, [sum(map(len, ln.words)) for ln in lines], len(sheets))
    totals = {name: np.bincount(at, b, len(sheets)) for name, b in bits.items()}

    def rates(size: Array) -> tuple[dict[str, Any], dict[str, Any]]:
        return ({k: interval(weights @ v / (weights @ size)) for k, v in totals.items()},
                {f"{a} - {b}": interval(weights @ (totals[a] - totals[b]) / (weights @ size)) for a, b in against})

    symbol, glyph = rates(symbols), rates(glyphs)
    return {"lines": len(lines), "symbols": int(symbols.sum()), "glyphs": int(glyphs.sum()), "sheets": sheets,
            "symbols_by_sheet": symbols.tolist(), "glyphs_by_sheet": glyphs.tolist(),
            "bits_by_sheet": {k: np.round(v, 2).tolist() for k, v in totals.items()},
            "bits_per_symbol": symbol[0], "differences": symbol[1],
            "bits_per_glyph": glyph[0], "differences_per_glyph": glyph[1]}


def compare(lines: Sequence[GLine], seed: int, pool: Executor) -> dict[str, Any]:
    """One table: all models on one stream."""
    fit = [ln for ln in lines if ln.split == "fit"]
    judged = [ln for ln in lines if ln.split == "validation"]
    inner, held = inner_split(fit)
    size = sum(len(stream(ln)) for ln in held)
    grid = [(k, s) for k in CLASSES for s in STRENGTHS]
    texts = [[stream(ln) for ln in part] for part in (inner, held, fit, judged)]
    tries = [pool.submit(segmental_bits, texts[0], texts[1], k, s, seed) for k, s in grid]
    orders = [pool.submit(ngram_bits, pairs(inner), pairs(held), n, "reset") for n in ORDERS]
    inner_seg = [float(t.result()[1].sum()) / size for t in tries]
    inner_gram = [float(np.sum(t.result())) / size for t in orders]
    classes, strength = grid[int(np.argmin(inner_seg))]
    best = ORDERS[int(np.argmin(inner_gram))]
    extra = beyond_grid(texts[0], texts[1], (classes, strength), seed, pool)
    finals = [pool.submit(segmental_bits, texts[2], texts[3], classes, strength, seed + i) for i in range(STARTS)]
    grams = {f"{n}-gram {m}": pool.submit(ngram_bits, pairs(fit), pairs(judged), n, m) for n in ORDERS for m in MODES}
    bits: dict[str, Array] = {name: np.array(job.result()) for name, job in grams.items()}
    bits["hidden units"] = max((f.result() for f in finals), key=lambda r: r[0])[1]
    against = [(f"{n}-gram reset", f"{n}-gram {m}") for n in ORDERS[1:] for m in ("carry", "blind")]
    against += [("hidden units", f"{n}-gram reset") for n in ORDERS]
    return {"beyond_the_grid": extra, "line_starts": start_gains(fit, judged, 3, seed),
            "chosen": {"classes": classes, "strength": strength, "ngram_order": best},
            "inner_sheets_held": sorted({ln.sheet for ln in held}),
            "inner_bits_per_symbol": {"hidden units": {f"{k} classes, strength {s:g}": v for (k, s), v in
                                                       zip(grid, inner_seg, strict=True)},
                                      "n-gram reset": dict(zip(map(str, ORDERS), inner_gram, strict=True))},
            "restarts_bits_per_symbol": [float(f.result()[1].sum() / sum(map(len, texts[3]))) for f in finals],
            "fit": {"lines": len(fit), "symbols": sum(map(len, texts[2])), "sheets": len({x.sheet for x in fit})},
            **score(judged, bits, against, seed)}
