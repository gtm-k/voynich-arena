"""No test of the judge or the runner may open the manuscript text.

The guard works in the process of the test. The workers of a run are other processes: they use the made-up sources of
tests/judge/fakes.py, which read no file.
"""
from __future__ import annotations

import builtins
import io
from collections.abc import Iterator
from typing import Any

import pytest


@pytest.fixture(autouse=True)
def no_manuscript(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    real = io.open

    def guarded(file: Any, *args: Any, **kwargs: Any) -> Any:
        if "data/open" in str(file).replace("\\", "/"):
            raise AssertionError(f"a test opened the manuscript text: {file}")
        return real(file, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", guarded)
    monkeypatch.setattr(io, "open", guarded)
    yield
