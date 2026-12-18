"""Encipher text with Naibbe-type tables, written new from the description in the published code (Greshko 2025).

random  in each of the 18 groups the 23 strings go to the letters at random. The string that stands in two sub-tables
        of single letters gets the same letter in both, so that each written word has one reading. A language with
        fewer than 23 letters leaves the other strings of each group unused.
known   the published table.

The plaintext is one row of letters without its word spaces. The spaces between the written words are the cipher's
own, and all of them stay. 17 of 36 written words take one letter, the others two. A deck of 78 cards, dealt
without putting cards back and fresh for each line, picks the sub-table of each string. A pair whose written word has
a second reading is dealt again; after 10,000 deals the two letters are written as two single letters. The published
program also deletes 3% of the written spaces; this one does not (PLAN phase 8).
"""
from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass

import numpy as np

from arena.types import KeyJson
from routes.b.key import export
from routes.b.published import published_letters
from routes.b.tables import SINGLES, SLOTS, TABLES, WEIGHTS, grammar

RANDOM, KNOWN = "naibbe-random", "naibbe-known"
FAMILIES = (RANDOM, KNOWN)
MAX_DEALS = 10000


@dataclass(frozen=True)
class Tables:
    """A drawn cipher: for each id the place of its letter, len(alphabet) for none."""
    language: str
    alphabet: str
    letters: tuple[int, ...]

    def key(self) -> KeyJson:
        return export(self.letters, self.alphabet, self.language)

    def string_of(self) -> list[dict[str, int]]:
        """For each group: letter -> id."""
        return [{self.alphabet[c]: g * SLOTS + k for k, c in enumerate(self.letters[g * SLOTS:(g + 1) * SLOTS])
                 if c < len(self.alphabet)} for g in range(3 * len(TABLES))]


def draw_tables(family: str, language: str, alphabet: str, rng: np.random.Generator) -> Tables:
    if len(alphabet) > SLOTS:
        raise ValueError(f"{language}: {len(alphabet)} letters do not fit in {SLOTS} strings")
    if family == KNOWN:
        return Tables(language, alphabet, tuple(map(int, published_letters(alphabet))))
    if family != RANDOM:
        raise ValueError(f"no such cipher family: {family}")
    slots = np.concatenate([rng.permutation(SLOTS) for _ in range(3 * len(TABLES))])
    a, b = grammar().tied
    group = b // SLOTS * SLOTS
    other = group + int(np.flatnonzero(slots[group:group + SLOTS] == slots[a])[0])
    slots[b], slots[other] = slots[other], slots[b]
    return Tables(language, alphabet, tuple(int(min(s, len(alphabet))) for s in slots))


def _deck(rng: np.random.Generator) -> Iterator[int]:
    """Sub-table numbers, 78 cards at a time."""
    cards = np.repeat(np.arange(len(WEIGHTS)), WEIGHTS)
    while True:
        yield from rng.permutation(cards).tolist()


def encipher(tables: Tables, letters: str, words_per_line: Sequence[int],
             rng: np.random.Generator) -> tuple[list[list[str]], list[str]]:
    """Written lines with these numbers of words, and the plain letters that went into each line."""
    g, where = grammar(), tables.string_of()
    start_at, end_at = len(TABLES), 2 * len(TABLES)
    written, plain, at, single_next = [], [], 0, False
    for k in words_per_line:
        line: list[str] = []
        deck, first = _deck(rng), at
        while len(line) < k:
            pair = not single_next and rng.random() >= SINGLES
            single_next = False
            if pair:
                for _ in range(MAX_DEALS):
                    i = where[start_at + next(deck)][letters[at]]
                    j = where[end_at + next(deck)][letters[at + 1]]
                    word = g.strings[i] + g.strings[j]
                    if word in g.legal and g.reading[word] == (i, j):      # the same signs can be one whole string
                        line.append(word)
                        at += 2
                        break
                else:
                    pair, single_next = False, True
            if not pair:
                line.append(g.strings[where[next(deck)][letters[at]]])
                at += 1
        written.append(line)
        plain.append(letters[first:at])
    return written, plain
