"""The shape of every made text comes from the manuscript, so these tests load it. They may never decode it."""
from __future__ import annotations

from collections.abc import Sequence

import pytest

from arena.judge import rule
from arena.judge.keys import Key
from arena.types import Decoded, Line
from routes.b import sources


@pytest.fixture(autouse=True)
def manuscript_is_never_decoded(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tests decode only through rule.decode. It refuses each manuscript line of three or more words."""
    units = [sources.manuscript_unit(x) for x in "AB"]
    closed = {x.words for u in units for x in (*u.solving, *u.judged) if len(x.words) > 2}
    real = rule.decode

    def guarded(key: Key, lines: Sequence[Line]) -> Decoded:
        assert not any(x.words in closed for x in lines), "a test tried to decode the manuscript"
        return real(key, lines)
    monkeypatch.setattr(rule, "decode", guarded)
