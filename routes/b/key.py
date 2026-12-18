"""The key file of an assignment of letters to the strings (SPEC section 2, hard mode)."""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray

from arena.types import KeyJson
from routes.b.tables import grammar

COST = 1        # of every unit: one whole word then costs less than two parts


def export(letters: Sequence[int] | NDArray[np.int32], alphabet: str, language: str,
           sign_of: dict[str, str] | None = None) -> KeyJson:
    """The key of an assignment id -> letter. A string without a letter gets no unit. sign_of: glyph -> written sign."""
    g, units = grammar(), []
    for i, c in enumerate(letters):
        if i == g.tied[1] or c >= len(alphabet):
            continue
        text = g.strings[i] if sign_of is None else "".join(sign_of[x] for x in g.strings[i])
        units.append({"glyphs": text, "out": alphabet[int(c)], "cost": COST, "pos": g.pos(i)})
    return {"schema_version": 2, "space_mode": "hard", "language": language, "units": units}
