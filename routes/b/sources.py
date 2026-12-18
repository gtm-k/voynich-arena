"""The inputs of a cell of this route, in the form that arena/runner.py asks for (its "sources").

Only the control and the twin are new, because only they use the cell's cipher. The rest is the arena's own.
"""
from __future__ import annotations

import numpy as np

from arena import runner
from arena.controls.draw import copying_error, fill, plaintext, stream
from arena.controls.make import word_counts
from arena.controls.negatives import mixed_plaintext
from arena.lang import language as language_info
from arena.types import Control, Negative
from routes.b.cipher import FAMILIES, Tables, draw_tables, encipher
from routes.b.tables import grammar

load = runner.load
manuscript_unit = runner.manuscript_unit


def _draw(family: str, language: str, rng: np.random.Generator) -> Tables:
    if family not in FAMILIES:
        raise ValueError(f"no such cipher family: {family}")
    return draw_tables(family, language, language_info(language).alphabet, rng)


def make_control(family: str, language: str, layout: str, error: float, seed: int) -> Control:
    rng = stream("control", family, language, layout, f"{error:g}", seed)
    unit = manuscript_unit(layout)
    tables, counts = _draw(family, language, rng), word_counts(unit)
    written, plain = encipher(tables, "".join(plaintext(language, sum(counts), rng)), counts, rng)
    lines, n = copying_error(written, error, grammar().glyphs, rng), len(unit.solving)
    return Control(fill(unit, lines), language, family, error, tables.key(), tuple(plain[:n]), tuple(plain[n:]), seed)


def make_negative(family: str, cell_family: str, language: str, layout: str, error: float, seed: int) -> Negative:
    if family != "twin":
        return runner.make_negative(family, cell_family, language, layout, error, seed)
    rng = stream("negative", family, cell_family, language, layout, f"{error:g}", seed)
    unit = manuscript_unit(layout)
    tables, counts = _draw(cell_family, language, rng), word_counts(unit)
    written, _ = encipher(tables, "".join(mixed_plaintext(language, sum(counts), rng)), counts, rng)
    return Negative(fill(unit, copying_error(written, error, grammar().glyphs, rng)), family, seed)
