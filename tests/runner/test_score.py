"""python -m arena score: one fixed line, always "unrated"."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any

import pytest

from arena import runner
from arena.__main__ import main
from arena.judge import attempt
from tests.judge import fakes

SAMPLE = Path(__file__).resolve().parents[2] / "examples" / "sample.json"
CONTROL = fakes.make_control("simple", "tala", "A", 0.0, 7, words=3000)
ROWS = [" ".join(x.words) for x in CONTROL.unit.judged]
LINE = ("unrated | rule 2.2, official | D true | tala | 5311 letters | F -2.301, T -3.663, F - T 1.362 | "
        "covered 100.0%, empty 0.0%, letters per glyph 1.00, largest unit 16.8%, most repeated string 0.3% | "
        "failed conditions: none")


def put(path: Path, value: Any) -> str:
    path.write_text(json.dumps(value), encoding="utf-8")
    return str(path)


@pytest.fixture(autouse=True)
def made_up_models(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner, "load", fakes.load)


def test_an_attempt_gives_one_fixed_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    at = put(tmp_path / "a.json", {"name": "x", "lines": ROWS, "key": CONTROL.key})
    assert main(["score", at]) == main(["score", at]) == 0
    rows = capsys.readouterr().out.splitlines()
    half = len(rows) // 2
    assert rows[:half] == rows[half:] and rows[0] == LINE
    assert rows[1].startswith("unrated | rule 2.1, first rule, replaced |")


def test_a_bare_key_needs_a_text_and_stays_unrated(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    at = put(tmp_path / "k.json", CONTROL.key)
    assert main(["score", at]) == 0
    assert capsys.readouterr().out.startswith("unrated | invalid key | no lines: ")
    (tmp_path / "t.txt").write_text("\n".join(ROWS), encoding="utf-8")
    assert main(["score", at, "--text", str(tmp_path / "t.txt")]) == 0
    assert capsys.readouterr().out.splitlines()[0] == LINE


def test_bad_keys(tmp_path: Path) -> None:
    old = {**CONTROL.key, "schema_version": 1}
    huge = {**CONTROL.key, "units": [{"glyphs": "A", "out": "a", "cost": 10**400, "pos": "any"}]}
    for key, why in ((old, "schema_version"), ({}, "no language"), (None, "no language"), (huge, "finite"),
                     ({**CONTROL.key, "language": "klingon"}, "no language 'klingon'")):
        line = attempt.score(Path(put(tmp_path / "b.json", {"name": "x", "lines": ROWS, "key": key})), fakes.load)
        assert line.startswith("unrated | invalid key | ") and why in line
    for lines in ({}, {"lines": None}, {"lines": "AB"}, {"lines": [5]}):
        line = attempt.score(Path(put(tmp_path / "b.json", {"name": "x", "key": CONTROL.key, **lines})), fakes.load)
        assert line.startswith("unrated | invalid key | no lines: ")
    (tmp_path / "c.json").write_text('{"key": {}, "key": {}, "lines": []}', encoding="utf-8")
    assert "appears twice" in attempt.score(tmp_path / "c.json", fakes.load)


@pytest.mark.parametrize("cost, why", [("1.0000000000000001", "decimals"), ("-1e-400", "0 or more"),
                                       ("1" + "0" * 310, "at most"), ("NaN", "finite"), ("9" * 5000, "JSON"),
                                       ("1e-9999999999999999999", "JSON")])
def test_costs_are_read_exactly_as_written(tmp_path: Path, cost: str, why: str) -> None:
    text = json.dumps({"name": "x", "lines": ROWS, "key": CONTROL.key}).replace('"cost": 1,', f'"cost": {cost},', 1)
    (tmp_path / "a.json").write_text(text, encoding="utf-8")
    line = attempt.score(tmp_path / "a.json", fakes.load)
    assert line.startswith("unrated | invalid key | ") and why in line


def test_a_line_break_inside_a_line_is_refused(tmp_path: Path) -> None:
    for sign in ("\n", "\r", "\u2028", "\x0b"):
        at = put(tmp_path / "a.json", {"name": "x", "lines": [*ROWS, f"AB{sign}CD"], "key": CONTROL.key})
        assert attempt.score(Path(at), fakes.load) == "unrated | invalid key | a line of the text holds a line break"


def test_empty_text(tmp_path: Path) -> None:
    line = attempt.score(Path(put(tmp_path / "a.json", {"name": "x", "lines": [], "key": CONTROL.key})), fakes.load)
    assert line.startswith("unrated | rule 2.2, official | D false | tala | 0 letters | F none, T none, F - T none")


def test_the_committed_sample_is_small_and_its_key_covers_its_text() -> None:
    raw = json.loads(SAMPLE.read_text(encoding="utf-8"))
    assert SAMPLE.stat().st_size < 10_000
    assert {g for x in raw["lines"] for g in x if g != " "} == {u["glyphs"] for u in raw["key"]["units"]}
    assert sum(len(x.replace(" ", "")) for x in raw["lines"]) >= 1000


@pytest.mark.skipif(importlib.util.find_spec("arena.lang") is None, reason="arena.lang is not merged yet")
def test_the_committed_sample_is_accepted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.undo()
    line = attempt.score(SAMPLE, runner.load)
    assert line.startswith("unrated | rule 2.2, official | D true | latin | 1048 letters | ")
