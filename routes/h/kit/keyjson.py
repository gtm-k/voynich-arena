"""How a key is read from JSON: the same reading as in the public scorer (python -m arena score).

Numbers keep every decimal that was written, and a field that stands twice is an error.
"""
from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation
from typing import Any

from arena.judge.attempt import _no_repeats


def read_key(text: str) -> Any:
    """The value of a JSON text. Raises ValueError with the fault of the text."""
    try:
        return json.loads(text, object_pairs_hook=_no_repeats, parse_float=Decimal)
    except (ValueError, InvalidOperation, RecursionError) as e:
        raise ValueError(f"the file is not good JSON: {type(e).__name__}: {e}"[:300]) from None
