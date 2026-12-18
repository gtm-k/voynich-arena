"""The strings of the Naibbe tables and the grammar of its written words. No letter is in here.

The string list is naibbe_tables.csv of github.com/greshko/naibbe-cipher (licence and citation: LICENSE-naibbe.txt).
It has 414 strings: 23 in each of 6 sub-tables for each of 3 roles. A written word is one "word" string (one letter),
or a "start" string and an "end" string (two letters). The file also holds a letter for each string, and its row order
shows the same letters. So this module leaves the letters out and sorts the strings of each group. What a solver gets
from here is: the strings, the role and the sub-table of each, and the weights of the sub-tables.

Glyphs are written as in arena/core/units.py (ch, sh and the bench signs are one glyph each).
"""
from __future__ import annotations

import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from arena.core.units import SIGNS

CSV = Path(__file__).with_name("naibbe_tables.csv")
ROLES = {"unigram": "word", "prefix": "start", "suffix": "end"}      # name in the file -> "pos" of a key
TABLES = ("alpha", "beta1", "beta2", "beta3", "gamma1", "gamma2")
WEIGHTS = (28, 14, 11, 11, 7, 7)            # cards of each sub-table in the deck of 78
SLOTS = 23                                  # strings in a group
SINGLES = 17 / 36                           # share of written words that stand for one letter


def one_glyph_each(eva: str) -> str:
    for letters, sign in SIGNS:
        eva = eva.replace(letters, sign)
    return eva


def read_rows() -> list[tuple[str, str, str, str]]:
    """(pos, sub-table, letter, string) of each row. Only published.py may use the letter."""
    with CSV.open(encoding="utf-8-sig", newline="") as f:
        rows = [(*r["code"].split("_"), r["glyphs"]) for r in csv.DictReader(f)]
    return [(ROLES[role], table, letter, one_glyph_each(text)) for role, table, letter, text in rows]


@dataclass(frozen=True)
class Grammar:
    """An id is a place in "strings": group * SLOTS + place in the sorted group. Groups 0-5 are the "word" sub-tables,
    6-11 "start", 12-17 "end"."""
    strings: tuple[str, ...]
    tied: tuple[int, int]               # the two ids of the one string that stands in two "word" groups
    reading: dict[str, tuple[int, ...]]     # written word -> ids, read as the judge reads it
    legal: frozenset[str]               # written words with one reading only

    @property
    def glyphs(self) -> str:
        return "".join(sorted(set("".join(self.strings))))

    def weight(self, i: int) -> float:
        return WEIGHTS[i // SLOTS % len(TABLES)] / sum(WEIGHTS)

    def pos(self, i: int) -> str:
        return ("word", "start", "end")[i // SLOTS // len(TABLES)]


@cache
def grammar() -> Grammar:
    """The grammar does not depend on the order of the rows in the file, nor on the letters there."""
    groups: defaultdict[tuple[str, str], list[str]] = defaultdict(list)
    for pos, table, _, text in read_rows():
        groups[pos, table].append(text)
    names = [(pos, t) for pos in ROLES.values() for t in TABLES]
    if sorted(groups) != sorted(names) or any(len(groups[x]) != SLOTS for x in names):
        raise ValueError("the string list does not have 23 strings in each group")
    strings = [s for x in names for s in sorted(groups[x])]
    n = len(TABLES) * SLOTS
    twice = [s for s, k in Counter(strings[:n]).items() if k > 1]
    if len(twice) != 1 or strings[:n].count(twice[0]) != 2 or len(set(strings[n:2 * n])) != n or \
            len(set(strings[2 * n:])) != n:
        raise ValueError("one string, and only one, must stand in two sub-tables of one role")
    first = strings.index(twice[0])
    splits: defaultdict[str, list[tuple[int, int]]] = defaultdict(list)
    for i in range(n, 2 * n):
        for j in range(2 * n, 3 * n):
            splits[strings[i] + strings[j]].append((i, j))
    # Every reading of two strings costs the same, and the judge then takes the longest first string.
    reading: dict[str, tuple[int, ...]] = {w: max(p, key=lambda x: len(strings[x[0]])) for w, p in splits.items()}
    whole = {s: (strings.index(s),) for s in strings[:n]}
    legal = frozenset(w for w, p in splits.items() if len(p) == 1 and w not in whole) | frozenset(whole)
    return Grammar(tuple(strings), (first, strings.index(twice[0], first + 1)), reading | whole, legal)
