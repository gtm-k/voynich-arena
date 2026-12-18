"""No test of this route can reach a manuscript text: both ways to it are closed, also inside the controls."""
from __future__ import annotations

import pytest

from arena.controls import draw, make
from arena.core import ivtff, units


@pytest.fixture(autouse=True)
def no_manuscript(monkeypatch: pytest.MonkeyPatch) -> None:
    def closed(*_: object) -> None:
        raise AssertionError("a test of route C asked for the manuscript")
    for module, name in ((units, "manuscript_unit"), (make, "manuscript_unit"), (ivtff, "read_pages")):
        monkeypatch.setattr(module, name, closed)
    assert not hasattr(draw, "manuscript_unit")
