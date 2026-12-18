"""Solver for random Naibbe-type tables. The string list, with its groups, is given; the letters are not.

1. align.py finds which sign is which glyph of the list.
2. Each written word is cut into strings as the judge will cut it. A word that the grammar cannot make becomes "?".
3. search.py finds the letters by the letter model alone.
4. The key has one unit for each string. Strings without a letter get no unit.

Settings, all needed: starts and trials of the letter search, sign_starts of the sign step. The number of steps is
fixed, so the same arguments give the same key on every machine.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np

from arena.types import KeyJson, LangModel, Line, Settings
from routes.b.align import align, signs_of
from routes.b.key import export
from routes.b.search import Ints, search
from routes.b.tables import SLOTS, grammar


def to_ids(lines: Sequence[Line], alignment: Mapping[str, str]) -> Ints:
    """The strings of all written words in order; len(strings) stands for a word outside the grammar."""
    g, table = grammar(), str.maketrans(dict(alignment))
    unknown = (len(g.strings),)
    return np.array([i for x in lines for w in x.words for i in g.reading.get(w.translate(table), unknown)],
                    dtype=np.int32)


def letters_for(lines: Sequence[Line], model: LangModel, seed: int, settings: Settings,
                alignment: Mapping[str, str]) -> tuple[float, Ints]:
    """Steps 2 and 3: the score of the solving part and the letter of each string."""
    if len(model.alphabet) > SLOTS:
        raise ValueError(f"{model.name}: {len(model.alphabet)} letters do not fit in {SLOTS} strings")
    a, b, c = settings["trials"]
    return search(to_ids(lines, alignment), model.table(), seed, settings["starts"], (a, b, c))


def solve(lines: Sequence[Line], model: LangModel, seed: int, settings: Settings) -> KeyJson:
    alignment = align([x.words for x in lines], seed, settings["sign_starts"])
    _, letters = letters_for(lines, model, seed, settings, alignment)
    return export(letters, model.alphabet, model.name, signs_of(alignment))
