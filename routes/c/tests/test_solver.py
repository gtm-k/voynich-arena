"""The solver on texts whose key is known, and its duties toward the arena."""
from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from arena.judge.cell import load_cell
from arena.judge.decode import decode
from arena.judge.disguise import disguise, restore
from arena.judge.keys import faults, parse
from arena.judge.rule import close_enough
from arena.lang import load
from routes.c import __main__ as entry
from routes.c import reference, solver
from routes.c.tests.texts import Known, known_text, noise_text

HERE = Path(__file__).resolve().parents[1]
SETTINGS = {"starts": 2, "keep": 1, "code_trials": 15000, "error": 0.05, "codes": True}


class NoThreshold:
    """The language model without the parts that a solver must not use."""

    def __init__(self, name: str) -> None:
        model = load(name)
        self.name, self.alphabet, self.words, self.table = model.name, model.alphabet, model.words, model.table

    def threshold(self, letters: int) -> float | None:
        raise AssertionError("the solver asked for T")


def solved(known: Known, **settings: Any) -> dict[str, Any]:
    model = NoThreshold(known.cipher.language)
    key = solver.solve(known.lines, model, 1, {**SETTINGS, **settings})     # type: ignore[arg-type]
    assert faults(key, load(model.name)) == []
    return key


def right_letters(known: Known, key: dict[str, Any]) -> float:
    true = {strings[0]: c for c, strings in known.cipher.units.items()}
    text = "".join(w for line in known.lines for w in line.words)
    mine = {u["glyphs"]: u["out"] for u in key["units"] if u["pos"] == "any"}
    return sum(mine[g] == true[g] for g in text) / len(text)


@pytest.mark.parametrize("error", [0.0, 0.05])
def test_it_reads_a_text_with_codes_and_errors(error: float) -> None:
    known = known_text("nomenclator", 5000, error, 6)
    key = solved(known, error=error)
    assert right_letters(known, key) > 0.98
    text = decode(parse(key, load("hebrew")), known.lines).text
    assert close_enough(text, known.plain)
    true = {w: known.cipher.entries[plain] for plain, w in known.cipher.codes.items()}
    uses = [(true[w], next((c["entry"] for c in key["codes"] if c["word"] == w), None))
            for line in known.lines for w in line.words if w in true]
    assert sum(a == b for a, b in uses) / len(uses) > 0.3       # by chance it would be 0.01


def test_without_errors_the_exported_key_reads_the_judged_part_that_the_solver_never_saw() -> None:
    known, model = known_text("nomenclator", 8000, 0.0, 12), load("hebrew")
    solving, judged = known.lines[:600], known.lines[600:]
    true = parse(known.cipher.key(), model)
    assert decode(true, known.lines).text == known.plain
    seen, back = disguise(solving, 12)
    key = solver.solve(seen, NoThreshold("hebrew"), 1, {**SETTINGS, "error": 0.0})     # type: ignore[arg-type]
    exported = restore(json.loads(json.dumps(key)), back)          # the way of the runner
    assert close_enough(decode(parse(exported, model), judged).text, decode(true, judged).text)


def test_without_codes_it_reads_a_simple_cipher_and_gives_letters_only() -> None:
    known = known_text("simple", 2500, 0.05, 7)
    key = solved(known, codes=False)
    assert right_letters(known, key) > 0.98 and "codes" not in key and all(u["pos"] == "any" for u in key["units"])


def test_a_slip_of_a_code_gets_the_word_of_the_code() -> None:
    known = known_text("nomenclator", 3000, 0.37, 8)
    key = solved(known, error=0.37)
    whole = [u for u in key["units"] if u["pos"] == "word"]
    words = {load("hebrew").words[c["entry"]] for c in key["codes"]}
    assert whole and {u["out"] for u in whole} <= words and not {u["glyphs"] for u in whole} & {
        c["word"] for c in key["codes"]}
    assert not [u for u in solved(known, error=0.0)["units"] if u["pos"] == "word"]


@pytest.mark.parametrize(("words", "glyphs"), [(1, "a"), (3, "ab"), (40, "abcde"),
                                               (1500, "abcdefghijklmnopqrstuvwxyzABCDEFGHIJ")])
@pytest.mark.parametrize("codes", [True, False])
def test_any_text_gives_a_valid_key_that_covers_every_glyph(words: int, glyphs: str, codes: bool) -> None:
    lines, model = noise_text(words, glyphs, 9), load("hebrew")
    key = solver.solve(lines, model, 1, {**SETTINGS, "code_trials": 1000, "codes": codes})
    done = decode(parse(key, model), lines)
    assert done.covered == done.glyphs and "?" not in done.text


def test_a_text_without_words_is_an_error() -> None:
    with pytest.raises(ValueError, match="no text"):
        solver.solve([], load("hebrew"), 1, SETTINGS)


def test_two_processes_give_the_same_key_byte_for_byte() -> None:
    code = ("import json; from arena.lang import load; from routes.c import solver; "
            "from routes.c.tests.texts import known_text; "
            "lines = known_text('nomenclator', 1500, 0.37, 9).lines; "
            f"print(json.dumps(solver.solve(lines, load('hebrew'), 3, {SETTINGS})))")
    runs = [subprocess.run([sys.executable, "-c", code], cwd=HERE.parents[1], capture_output=True, check=True,
                           env={**os.environ, "PYTHONHASHSEED": seed}).stdout for seed in ("1", "2")]
    assert runs[0] == runs[1] and json.loads(runs[0])["codes"]


def test_the_solver_imports_no_corpus_no_judge_and_opens_no_file() -> None:
    for name in ("solver.py", "codes.py", "letters.py"):
        tree = ast.parse((HERE / name).read_text(encoding="utf-8"))
        wanted = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | {
            a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        assert wanted <= {"__future__", "collections", "collections.abc", "typing", "numpy", "numba",
                          "scipy.optimize", "arena.types", "routes.c"}
        assert not {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} & {"open", "eval", "exec", "__import__"}


def test_the_cells_are_valid_and_differ_in_what_their_names_say_only() -> None:
    cells = [load_cell(p) for p in sorted((HERE / "cells").glob("*.json"))]
    assert len({c.name for c in cells}) == len(cells) == 11
    for c in cells:
        assert c.name == f"{c.family}-{c.language}-{round(100 * c.error)}"
        assert (c.route, c.solver, c.threads, c.uses_model) == ("c", "routes.c.solver", 6, False)
        assert c.settings == {"starts": 2, "keep": 1, "code_trials": 40000, "error": c.error,
                              "codes": c.family == "nomenclator"}


@pytest.mark.parametrize("seeds", [range(990, 1001), [1000, 999], [1, 0], []])
def test_the_reference_takes_tuning_seeds_only(seeds: Sequence[int]) -> None:
    with pytest.raises(ValueError, match="tuning seeds"):
        reference.reference("simple", "hebrew", 0.0, seeds)


def test_the_entry_point_lists_the_cells_and_gives_one_to_the_runner(
        monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    calls: list[list[str]] = []

    def arena(argv: list[str]) -> int:
        calls.append(argv)
        return 0

    monkeypatch.setattr(entry, "arena", arena)
    assert entry.main([]) == 0 and len(capsys.readouterr().out.split()) == 11
    assert entry.main(["tune", "simple-hebrew-5", "--controls", "2"]) == 0
    assert calls == [["tune", str(HERE / "cells" / "01-simple-hebrew-5.json"), "--controls", "2"]]
    assert entry.main(["final", "no-such-cell"]) == entry.main(["recheck", "simple-hebrew-5"]) == 2 and len(calls) == 1
