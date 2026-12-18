"""Coded words on the controls: the count on a small made control with a known answer, and the stored json against the
table of results/c/findings.md."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from arena.controls.ciphers import Cipher
from arena.judge.keys import parse
from arena.lang import language, load
from arena.types import Line
from routes.c import coded_words as cw
from routes.c.coded_words import Made, count_control, letter_of, summarize

RESULTS = Path(cw.__file__).resolve().parents[2] / "results" / "c"


def small_control() -> tuple[Made, Any]:
    """Three plain words that have codes and one that is spelled, in two lines. Two codes are damaged, one is not."""
    info = language("hebrew")
    letters = info.alphabet[:3]
    units: dict[str, tuple[str, ...]] = {c: (g,) for c, g in zip(letters, "xyz", strict=True)}
    words = info.words[:3]
    codes = {w: g for w, g in zip(words, ("xxy", "yzz", "zxz"), strict=True)}
    cipher = Cipher("hebrew", False, units, codes, {w: i for i, w in enumerate(info.words)})
    spelled = letters[0] + letters[2]
    plain = (words[0], words[1], words[2], spelled)
    damaged = ("xxy", "yzzy", "zxz", "xz")           # the second code has one glyph more
    lines = (Line("S", "p", damaged[:2]), Line("S", "p", damaged[2:]))
    return Made(cipher, plain, damaged, lines), cipher.key()


def solver_key(true: Any, slips: bool) -> Any:
    """The true key, with the slip of the second code added if slips is true, and the third code left out."""
    key = json.loads(json.dumps(true))
    key["codes"] = [c for c in key["codes"] if c["word"] != "zxz"]
    if slips:
        entry = next(c["entry"] for c in key["codes"] if c["word"] == "yzz")
        key["codes"].append({"word": "yzzy", "entry": entry})
    return key


def test_the_count_on_a_made_control_has_the_known_answer() -> None:
    made, true = small_control()
    model = load("hebrew")
    got = count_control(model, solver_key(true, slips=True), made)
    # all 3 coded words: the first and the second (through its slip) are read, the third has no code in the key
    assert (got["coded"], got["coded_right"]) == (3, 2)
    # written words that are a true code: xxy, zxz (yzzy is not); the third is not read
    assert (got["matching"], got["matching_right"]) == (2, 1)
    assert got["glyphs"] == 3 + 4 + 3 + 2 and got["glyphs_right"] == got["glyphs"]
    without = count_control(model, solver_key(true, slips=False), made)
    assert (without["coded_right"], without["matching_right"]) == (1, 1)
    row = summarize([got], True)
    assert row["all"] == pytest.approx(2 / 3, abs=1e-4) and row["matching"] == 0.5 and row["letters"] == 1.0


def test_a_cell_without_codes_has_no_word_columns() -> None:
    made, true = small_control()
    row = summarize([count_control(load("hebrew"), solver_key(true, slips=True), made)], False)
    assert row["all"] is None and row["matching"] is None


def test_a_glyph_is_read_by_the_cheapest_unit_of_the_glyph() -> None:
    made, true = small_control()
    key = parse(solver_key(true, slips=False), load("hebrew"))
    assert letter_of(key, "x") == next(iter(made.cipher.units))
    assert letter_of(key, "Q") == "?"


def table_cells() -> dict[str, list[str]]:
    """The rows of the table "The key on the controls": the four entries of each cell, as written."""
    text = (RESULTS / "findings.md").read_text(encoding="utf-8").split("## The key on the controls", 1)[1]
    out: dict[str, list[str]] = {}
    for line in text.split("\n"):
        parts = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(parts) == 5 and re.fullmatch(r"(simple|nomenclator)-[a-z]+-\d+", parts[0]):
            out[parts[0]] = parts[1:]
    return out


def places(text: str) -> int:
    return len(text.split(".")[1]) if "." in text else 0


def finished_runs() -> dict[str, str]:
    """The run that finished for each cell, from the log of the final runs. There must be one for each cell."""
    log = [json.loads(x) for x in (RESULTS / "final_runs.jsonl").read_text(encoding="utf-8").splitlines()]
    started = [x for x in log if x["event"] == "started"]
    done = {x["run"] for x in log if x["event"] == "finished"}
    out: dict[str, str] = {}
    for x in started:
        if x["run"] in done:
            assert x["cell"] not in out, f"two finished runs of {x['cell']}"
            out[x["cell"]] = x["run"]
    return out


def test_the_json_agrees_with_the_table_of_the_findings() -> None:
    stored = json.loads((RESULTS / "coded_words.json").read_text(encoding="utf-8"))["cells"]
    table, runs = table_cells(), finished_runs()
    assert set(table) == set(runs) and len(table) == 11
    assert set(stored) == set(runs.values()) and all(row["run"] == name for name, row in stored.items())
    for cell, entries in table.items():
        for name, shown in zip(("letters", "all", "matching", "edit"), entries, strict=True):
            value = stored[runs[cell]][name]
            if shown == "-":
                assert value is None, (cell, name)
                continue
            assert value is not None, (cell, name)
            half = 0.5 * 10 ** -places(shown.rstrip("%")) + 1e-6        # a value on the edge may round either way
            assert abs(100 * value - float(shown.rstrip("%"))) <= half, (cell, name, value, shown)


def test_the_arabic_rows_say_that_a_clean_clone_cannot_repeat_them() -> None:
    stored = json.loads((RESULTS / "coded_words.json").read_text(encoding="utf-8"))
    flags = {row["cell"]: row["repeatable_in_a_clean_clone"] for row in stored["cells"].values()}
    assert {c for c, ok in flags.items() if not ok} == {x for x in flags if "arabic" in x}
    assert "Arabic" in stored["not_repeatable_in_a_clean_clone"]


def fake_run(folder: Path, runs: bool) -> Path:
    folder.mkdir(parents=True)
    if runs:
        (folder / "runs").mkdir()
        (folder / "runs" / "r000.json").write_text("{}", encoding="utf-8")
    return folder


def test_only_an_arabic_cell_may_keep_its_row_or_use_another_checkout(tmp_path: Path) -> None:
    here, other = tmp_path / "here", tmp_path / "other"
    arabic = fake_run(here / "results" / "c" / "run-a", runs=False)
    assert cw.runs_of(arabic, "arabic", None) is None                       # a clean clone: the row is kept
    assert cw.runs_of(arabic, "arabic", other) is None                      # the other checkout has nothing either
    fake_run(other / "results" / "c" / "run-a", runs=True)
    assert cw.runs_of(arabic, "arabic", other) == other / "results" / "c" / "run-a"
    with pytest.raises(FileNotFoundError):                                   # no stored row replaces Hebrew or Latin
        cw.runs_of(fake_run(here / "results" / "c" / "run-h", runs=False), "hebrew", other)
    with_runs = fake_run(here / "results" / "c" / "run-b", runs=True)
    assert cw.runs_of(with_runs, "arabic", None) == with_runs               # a checkout that has the Arabic runs


def test_the_flag_does_not_depend_on_the_files_of_this_computer() -> None:
    assert [cw.in_git(x) for x in ("hebrew", "latin", "arabic")] == [True, True, False]
