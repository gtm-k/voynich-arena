"""Decoder for the known-table case: the published letters of the published strings. Nothing is searched but the signs.

The arena hides which sign is which glyph, so align.py has to find that first. Setting: sign_starts.
"""
from __future__ import annotations

from collections.abc import Sequence

from arena.types import KeyJson, LangModel, Line, Settings
from routes.b.align import align, signs_of
from routes.b.key import export
from routes.b.published import published_letters


def solve(lines: Sequence[Line], model: LangModel, seed: int, settings: Settings) -> KeyJson:
    alignment = align([x.words for x in lines], seed, settings["sign_starts"])
    return export(published_letters(model.alphabet), model.alphabet, model.name, signs_of(alignment))
