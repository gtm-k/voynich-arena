"""Identify a physical gap from unspaced readings. Only the open page determines tolerance."""

import re
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache

from arena.core.units import SIGNS

Flanks = tuple[str, str]
Page = tuple[str, ...]
Position = tuple[int, int]
SIGN = re.compile("|".join(s for s, _ in SIGNS) + "|.")
REVERSED = re.compile("|".join(s[::-1] for s, _ in SIGNS) + "|.")
WIDTH = 6


def flanks(text: str, at: int) -> Flanks:
    return text[max(0, at - WIDTH) : at], text[at : at + WIDTH]


def outward(text: str, at: int) -> Flanks:
    # One omitted bench can expose three more characters at the outer edge.
    return text[max(0, at - WIDTH - 3) : at][::-1], text[at : at + WIDTH + 3]


@lru_cache(maxsize=200_000)
def side(truth: str, seen: str, left: bool) -> tuple[int, bool]:
    """Minimum cost through one sign edit, and whether every best path keeps the centre.

    Both strings run outwards. Clip only AFTER editing. A shorter reading must reach
    the line edge. Test indels even where a substitution gives the same reading.
    """
    if truth[:WIDTH] == seen:
        return 0, True
    signs = REVERSED if left else SIGN
    need = min(3, len(truth))
    # At most one edit. Before that edit the two prefixes have to agree.
    reachable = valid = False
    for m in signs.finditer(truth):
        i, end = m.span()
        if i >= WIDTH or truth[:i] != seen[:i]:
            break
        if seen[i:] == truth[end : end + WIDTH - i]:
            if not i:
                return 1, False
            reachable = True
            valid |= len(seen) >= need
        # Try every sign length that could have produced the supplied characters.
        # A cut through a bench at character six can expose just its prefix.
        for size in (1, 2, 3):
            k = i + size
            if k > len(seen):
                break
            if size > 1 and not signs.fullmatch(seen[i:k]):
                if k != WIDTH or not any((s[::-1] if left else s).startswith(seen[i:k]) for s, _ in SIGNS):
                    continue
            if seen[k:] == truth[i : i + WIDTH - k]:
                if not i:
                    return 1, False
                reachable = True
                valid |= len(seen) - size >= need
            if seen[k:] == truth[end : end + WIDTH - k]:
                reachable = True
                valid |= len(seen) - size >= need
    # An extra final sign at the edge has no following truth sign.
    if len(truth) < len(seen) and seen.startswith(truth):
        extra = seen[len(truth) :]
        if signs.fullmatch(extra) or (
            len(seen) == WIDTH and any((s[::-1] if left else s).startswith(extra) for s, _ in SIGNS)
        ):
            return 1, True
    return (1, valid) if reachable else (2, False)


def fit(truth: Flanks, observed: Flanks) -> tuple[int, bool]:
    a, b = observed
    if truth[0][:WIDTH] == a:
        return side(truth[1], b, False)
    if truth[1][:WIDTH] == b:
        return side(truth[0], a, True)
    return 2, False


@dataclass
class Index:
    streams: dict[Position, Flanks]
    by_side: dict[tuple[int, str], list[Position]]
    tolerance: dict[Position, int]

    def candidates(self, reading: Flanks) -> set[Position]:
        # A single edit always leaves the other flank intact.
        return set(self.by_side.get((0, reading[0]), ())).union(self.by_side.get((1, reading[1]), ()))


@lru_cache(maxsize=8)
def index(page: Page) -> Index:
    """Precompute directed collision distances, capped at two, without any replies.

    Moving across one sign takes at most two edits: omit it on one side and
    insert it on the other. Thus even a unique interior gap allows at most one.
    Use the same ceiling for an isolated two-sign line.
    """
    result = Index({}, defaultdict(list), {})
    for n, line in enumerate(page):
        for m in SIGN.finditer(line):
            if m.start():
                pos = n, m.start()
                stream = result.streams[pos] = outward(line, m.start())
                for i, s in enumerate(stream):
                    result.by_side[i, s[:WIDTH]].append(pos)
    for pos, stream in result.streams.items():
        reading = stream[0][:WIDTH], stream[1][:WIDTH]
        limit = 1
        for other in result.candidates(reading):
            if other == pos:
                continue
            a, b = result.streams[other]
            cost, _ = fit(stream, (a[:WIDTH], b[:WIDTH]))
            limit = min(limit, cost - 1)
            if limit < 0:
                break
        result.tolerance[pos] = limit
    return result


@lru_cache(maxsize=100_000)
def resolve(page: Page, observed: Flanks) -> Position | None:
    """Even an unsafe or out-of-tolerance competitor can tie or beat the proposed gap."""
    book = index(page)
    reading = observed[0][::-1].replace("?", "*"), observed[1].replace("?", "*")
    best, winner = 2, None
    for pos in book.candidates(reading):
        cost, safe = fit(book.streams[pos], reading)
        if cost < best:
            best = cost
            winner = pos if safe and cost <= book.tolerance[pos] else None
        elif cost == best:
            winner = None
    return winner


def split(page: Page, pos: Position, signs: tuple[str, ...]) -> int | None:
    """Find the unique best cut, then verify the page address and both physical boxes."""
    book = index(page)
    if book.tolerance.get(pos, -1) < 0:
        return None
    stream = book.streams[pos]
    text = "".join(signs)
    offset = 0
    best, winner = 2, None
    for i, sign in enumerate(signs[:-1]):
        offset += len(sign)
        a, b = flanks(text, offset)
        cost, safe = fit(stream, (a[::-1].replace("?", "*"), b.replace("?", "*")))
        if cost < best:
            best = cost
            winner = (i, a, b) if safe else None
        elif cost == best:
            winner = None
    if winner is None or best > book.tolerance[pos]:
        return None
    i, a, b = winner
    # Neither a fragment of a bench nor a box spanning several signs is a target sign.
    if not a or not b or REVERSED.findall(a[::-1])[0][::-1] != signs[i] or SIGN.findall(b)[0] != signs[i + 1]:
        return None
    return i if resolve(page, (a, b)) == pos else None
