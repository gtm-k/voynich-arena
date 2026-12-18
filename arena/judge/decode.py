"""Apply a key to lines of glyphs, as section 2 of the scoring contract says.

The lowest total cost wins. Among equal totals the path whose first unit is longer wins, then the one whose
first unit stands earlier in the list, then the same for the next unit. The costs of the rest of the text are
worked out from right to left, so the best first unit can be picked from left to right.

In hard mode a written word is one of: a code; one "word" unit; a "start" unit and then an "end" unit that
together make the whole word; or a row of "any" units. An unknown glyph is a step of one glyph that costs 1000,
gives "?", and stands after all units in the list. It can take the place of an "any" unit only.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Sequence

from arena.judge.keys import MICRO, Key
from arena.types import Decoded, Line

UNKNOWN = 1000 * MICRO
UNKNOWN_STEP = -1            # in a path: one glyph that no unit covers

Table = dict[str, tuple[int, int]]          # glyphs -> (cost, place in the list)


def _table(key: Key, pos: str) -> Table:
    return {u.glyphs: (u.cost, i) for i, u in enumerate(key.units) if u.pos == pos}


def _row(text: str, units: Table, lengths: list[int]) -> tuple[int, list[int]]:
    """Cost and path for a text that is cut into "any" units. lengths is in rising order."""
    n = len(text)
    best, pick, step = [0] * (n + 1), [UNKNOWN_STEP] * n, [1] * n
    for i in range(n - 1, -1, -1):
        cost = UNKNOWN + best[i + 1]
        for size in lengths:
            if i + size > n:
                break
            hit = units.get(text[i:i + size])
            if hit is not None and hit[0] + best[i + size] <= cost:     # "<=": the longer unit wins a tie
                cost, pick[i], step[i] = hit[0] + best[i + size], hit[1], size
        best[i] = cost
    path, i = [], 0
    while i < n:
        path.append(pick[i])
        i += step[i]
    return best[0], path


class _Cutter:
    """Cuts one text (a joined line or a written word) and remembers the answer."""

    def __init__(self, key: Key) -> None:
        self.key = key
        self.any, self.word = _table(key, "any"), _table(key, "word")
        self.start, self.end = _table(key, "start"), _table(key, "end")
        self.lengths = sorted({len(g) for g in self.any})
        self.seen: dict[str, list[int]] = {}

    def path(self, text: str) -> list[int]:
        if text not in self.seen:
            self.seen[text] = self._cut(text)
        return self.seen[text]

    def _cut(self, text: str) -> list[int]:
        cost, path = _row(text, self.any, self.lengths)
        if not self.key.hard or not text:
            return path
        first = path[0]
        size = 1 if first == UNKNOWN_STEP else len(self.key.units[first].glyphs)
        place = len(self.key.units) if first == UNKNOWN_STEP else first
        ways = [((cost, -size, place), path)]
        if text in self.word:
            price, i = self.word[text]
            ways.append(((price, -len(text), i), [i]))
        for k in range(1, len(text)):
            if text[:k] in self.start and text[k:] in self.end:
                (a, i), (b, j) = self.start[text[:k]], self.end[text[k:]]
                ways.append(((a + b, -k, i), [i, j]))
        return min(ways, key=lambda way: way[0])[1]


def decode(key: Key, lines: Sequence[Line]) -> Decoded:
    """Letters that the key makes of the lines, with the counts that rule D needs."""
    cutter = _Cutter(key)
    codes = {c.word: i for i, c in enumerate(key.codes)} if key.hard else {}
    out: list[str] = []
    glyphs = covered = empty = 0
    by_unit: Counter[str] = Counter()
    for line in lines:
        for text in line.words if key.hard else ("".join(line.words),):
            glyphs += len(text)
            if text in codes:
                code = key.codes[codes[text]]
                out.append(code.out)
                covered += len(text)
                empty += 0 if code.out else len(text)
                by_unit[f"code {codes[text]}"] += len(code.out)
                continue
            for i in cutter.path(text):
                if i == UNKNOWN_STEP:
                    out.append("?")
                    continue
                unit = key.units[i]
                out.append(unit.out)
                covered += len(unit.glyphs)
                empty += 0 if unit.out else len(unit.glyphs)
                by_unit[f"unit {i}"] += len(unit.out)
    return Decoded("".join(out), glyphs, covered, empty, dict(by_unit))
