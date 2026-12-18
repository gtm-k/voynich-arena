"""The solver: it reads a made-up cipher, its key says what the search saw, and it looks at nothing but its input."""
from __future__ import annotations

import ast
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from arena.judge.cell import check_pair, load_cell
from arena.judge.decode import decode
from arena.judge.keys import faults, parse
from arena.judge.rule import close_enough, edit_distance
from arena.types import Line
from routes.a import solver
from routes.a.tests.made import verbose
from tests.judge import fakes

ROUTE = Path(__file__).resolve().parents[1]
MODEL = fakes.load("tala")
FREE = {"space_mode": "free", "losses": [14], "starts": 4}
HARD = FREE | {"space_mode": "hard"}


def opened(lines: tuple[Line, ...], key: Any) -> str:
    assert faults(key, MODEL) == []
    return decode(parse(key, MODEL), lines).text


def test_the_made_cipher_has_one_reading() -> None:
    lines, plain, true = verbose(1)
    assert opened(lines, true) == plain


@pytest.mark.parametrize("seed", [1, 2])
def test_free_reads_what_its_hard_twin_does_not(seed: int) -> None:
    lines, plain, _ = verbose(seed)
    cut = len(lines) * 3 // 4
    rest = plain[20 * cut:]
    free, hard = (solver.solve(lines[:cut], MODEL, seed, s) for s in (FREE, HARD))
    assert (free["space_mode"], hard["space_mode"]) == ("free", "hard")
    assert edit_distance(opened(lines[cut:], free), rest) <= 0.1 * len(rest)
    assert not close_enough(opened(lines[cut:], hard), rest)


def test_units_of_four_glyphs_are_not_read() -> None:
    """A limit of the solver: its units have 1 to 3 glyphs, so "not detected" says nothing about longer ones."""
    lines, plain, true = verbose(1, sizes=(4,))
    cut = len(lines) * 3 // 4
    rest = plain[20 * cut:]
    assert opened(lines[cut:], true) == rest
    key = solver.solve(lines[:cut], MODEL, 1, FREE)
    assert not close_enough(opened(lines[cut:], key), rest)


def test_same_bytes_in_another_process() -> None:
    """Another process orders its sets of texts in another way."""
    code = ("import hashlib, json; from routes.a.tests.test_solver import MODEL, FREE, solver, verbose;"
            "print(hashlib.sha256(json.dumps(solver.solve(verbose(3, 600)[0], MODEL, 7, FREE)).encode()).hexdigest())")
    here = hashlib.sha256(json.dumps(solver.solve(verbose(3, 600)[0], MODEL, 7, FREE)).encode()).hexdigest()
    for number in ("1", "2"):
        done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True,
                              cwd=ROUTE.parents[1], env={**os.environ, "PYTHONHASHSEED": number})
        assert done.stdout.strip() == here


@pytest.mark.parametrize("settings", [FREE, HARD])
def test_the_judge_cuts_the_text_as_the_search_did(settings: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    lines, seen = verbose(4, 800)[0], {}
    real = solver._key

    def kept(sp: Any, found: Any, model: Any, mode: str) -> Any:
        cost = np.full(len(sp.strings), -1, dtype=np.int64)
        cost[found.units] = found.cost
        letter = dict(zip(found.units, found.letter, strict=True))
        seen["text"] = "".join(MODEL.alphabet[letter[u]] for u in solver.cut(sp.at, cost))
        return real(sp, found, model, mode)
    monkeypatch.setattr(solver, "_key", kept)
    assert opened(lines, solver.solve(lines, MODEL, 1, settings)) == seen["text"]


def test_text_without_meaning_gives_a_valid_key() -> None:
    """Also with more glyph types than any control has: a run with an invalid key makes a whole cell incomplete."""
    rng = np.random.default_rng(5)
    signs = [chr(0x4E00 + i) for i in range(120)]
    words = ["".join(signs[int(i * i / 120)] for i in rng.integers(120, size=5)) for _ in range(1500)]
    for settings in (FREE, HARD):
        for lines in (fakes.gibberish("A", 1).solving, fakes.lines_of(words), (Line("s", "p", ("A",)),)):
            key = solver.solve(lines, MODEL, 1, settings)
            assert "?" not in opened(lines, key) and len(key["units"]) <= 450


def test_wrong_settings_or_no_text_is_an_error() -> None:
    lines = (Line("s", "p", ("A",)),)
    for bad in ({}, FREE | {"more": 1}, FREE | {"starts": 0}, FREE | {"starts": True}, FREE | {"losses": []},
                FREE | {"losses": [-1]}, FREE | {"space_mode": "any"}):
        with pytest.raises(ValueError):
            solver.solve(lines, MODEL, 1, bad)
    with pytest.raises(ValueError, match="no text"):
        solver.solve((Line("s", "p", ()),), MODEL, 1, FREE)


def test_the_solver_opens_no_file_and_never_asks_for_the_threshold() -> None:
    """It may import numbers and the shared types, and nothing that reads the corpora, the controls or the judge."""
    allowed = {"__future__", "collections.abc", "dataclasses", "typing", "numpy", "numpy.typing", "numba",
               "arena.types"}
    for path in ROUTE.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                [node.module] if isinstance(node, ast.ImportFrom) else []
            assert all(n in allowed or str(n).startswith("routes.a.") for n in names), path.name
            assert not (isinstance(node, ast.Name) and node.id in {"open", "eval", "exec", "__import__"}), path.name
            assert not (isinstance(node, ast.Attribute) and node.attr in {"threshold", "load", "fromfile", "words"}) \
                or path.name == "spans.py", path.name


def test_the_cells_are_pairs_that_differ_in_the_space_mode_alone() -> None:
    cells = [load_cell(p) for p in sorted((ROUTE / "cells").glob("*.json"))]
    assert len(cells) == 10 and {c.route for c in cells} == {"a"}
    for free, hard in zip(cells[::2], cells[1::2], strict=True):
        check_pair(free, hard)
        assert free.settings == hard.settings | {"space_mode": "free"} and hard.settings["space_mode"] == "hard"
        assert free.family == "verbose_free" and not free.uses_model and free.threads <= 10
