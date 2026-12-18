"""The published letters of the strings: the known-table case. The solver for random tables must not import this."""
from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

from routes.b.tables import ROLES, SLOTS, TABLES, grammar, read_rows

# The published table has a row for v and none for k. Its author writes c for k, which loses the letter. The arena's
# Latin has k and no v, so here k takes the free row.
ROW_OF = {"k": "v"}


def published_letters(alphabet: str) -> NDArray[np.int32]:
    """For each id the place of its letter in the alphabet; len(alphabet) for a row without a letter."""
    row = {c: ROW_OF.get(c, c) for c in alphabet}
    if len(set(row.values())) != len(alphabet):
        raise ValueError("two letters need the same row of the published table")
    letter = {r: alphabet.index(c) for c, r in row.items()}
    strings, out = grammar().strings, np.full(len(grammar().strings), len(alphabet), dtype=np.int32)
    groups = [(pos, t) for pos in ROLES.values() for t in TABLES]
    used = set()
    for pos, table, published, text in read_rows():
        g = groups.index((pos, table))
        i = strings.index(text, g * SLOTS, (g + 1) * SLOTS)
        if published in letter:
            out[i] = letter[published]
            used.add(published)
    if used != set(letter):
        raise ValueError(f"no row for {sorted(set(letter) - used)}")
    return out
