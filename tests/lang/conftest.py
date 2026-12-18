"""No test in this folder can score a manuscript text: the manuscript cannot be read here."""
from __future__ import annotations

import pytest

from arena.core import ivtff, units


@pytest.fixture(autouse=True)
def no_manuscript(monkeypatch: pytest.MonkeyPatch) -> None:
    def closed(*_: object) -> None:
        raise AssertionError("a test of the language models asked for the manuscript")
    monkeypatch.setattr(units, "manuscript_unit", closed)
    monkeypatch.setattr(ivtff, "read_pages", closed)
