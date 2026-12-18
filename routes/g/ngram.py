"""Witten-Bell n-gram over the symbols of a line, with three ways to treat the line start.

reset: the history starts anew at each line. carry: it runs on from the line before on the same page.
blind: like carry, but a line end looks like a space in the history, so the model cannot see line starts.
The line end is a symbol that every mode must predict, so all modes have the same denominator.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterator, Sequence
from math import log2
from typing import Literal

from routes.g.text import ALPHABET

LineStart = Literal["reset", "carry", "blind"]
PageLine = tuple[str, str]  # page name, stream of one line


def histories(lines: Sequence[PageLine], order: int, mode: LineStart) -> Iterator[tuple[int, str, str]]:
    """Line number, history and next symbol, for every symbol. The history is at most order - 1 long."""
    page, past = None, "\n"
    for i, (name, text) in enumerate(lines):
        if mode == "reset" or name != page:
            page, past = name, "\n"
        for c in text:
            seen = past[-(order - 1):] if order > 1 else ""
            yield i, seen.replace("\n", ".") if mode == "blind" else seen, c
            past = past[-8:] + c


class NGram:
    def __init__(self, order: int, mode: LineStart) -> None:
        self.order, self.mode = order, mode
        self.counts: dict[str, Counter[str]] = defaultdict(Counter)

    def fit(self, lines: Sequence[PageLine]) -> NGram:
        for _, seen, c in histories(lines, self.order, self.mode):
            for k in range(len(seen) + 1):
                self.counts[seen[len(seen) - k:]][c] += 1
        return self

    def prob(self, seen: str, c: str) -> float:
        """Each longer history is mixed with the shorter one; the shortest with equal chances."""
        p = 1 / len(ALPHABET)
        for k in range(len(seen) + 1):
            here = self.counts.get(seen[len(seen) - k:])
            if here:
                p = (here[c] + len(here) * p) / (here.total() + len(here))
        return p

    def symbol_bits(self, lines: Sequence[PageLine]) -> list[list[float]]:
        """Bits for each symbol of each line."""
        out: list[list[float]] = [[] for _ in lines]
        for i, seen, c in histories(lines, self.order, self.mode):
            out[i].append(-log2(self.prob(seen, c)))
        return out

    def bits(self, lines: Sequence[PageLine]) -> list[float]:
        """Bits for each line."""
        return [sum(line) for line in self.symbol_bits(lines)]
