"""The two checks of results/c/findings.md (routes/c/checks.py): the json against the text, and made data."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

import pytest

from arena.lang import overlap
from routes.c import checks

RESULTS = Path(checks.__file__).resolve().parents[2] / "results" / "c"


@pytest.fixture(scope="module")
def stored() -> dict[str, Any]:
    return dict(json.loads((RESULTS / "checks.json").read_text(encoding="utf-8")))


@pytest.fixture(scope="module")
def findings() -> str:
    return (RESULTS / "findings.md").read_text(encoding="utf-8")


def test_the_check_of_hebrew_at_56_agrees_with_the_text(stored: dict[str, Any], findings: str) -> None:
    row = stored["hebrew_56"]
    line = next(x for x in findings.split("\n") if x.startswith("- Hebrew at 56%"))
    reads = int(re.search(r"The solver reads (\d+)\.", line).group(1))                      # type: ignore[union-attr]
    after = int(re.search(r"the stored keys read (\d+) of the same (\d+) controls", line).group(1))  # type: ignore[union-attr]
    of = int(re.search(r"the stored keys read (\d+) of the same (\d+) controls", line).group(2))     # type: ignore[union-attr]
    units = int(re.search(r"has (\d+) units of position", line).group(1))                     # type: ignore[union-attr]
    official = row["by_rule"]["2.1"]
    assert (reads, after, of) == (official["stored_keys"]["read"], official["without_slip_units"]["read"], 20)
    assert row["controls"] == of and row["units_removed_from_each_control_key"] == [units, units]
    assert row["run"] == checks.HEBREW_56_RUN
    assert row["by_rule"]["2.2"]["stored_keys"]["read"] == row["by_rule"]["2.2"]["without_slip_units"]["read"] == 0


def test_the_stored_t_values_agree_with_the_text(stored: dict[str, Any], findings: str) -> None:
    line = next(x for x in findings.split("\n") if x.startswith("- **T without those calibration blocks,**"))
    for name in ("hebrew", "arabic"):
        match = re.search(name.capitalize() + r" ([+-]\d+\.\d+(?: / [+-]\d+\.\d+){3})", line)
        assert match, name
        shown = [float(x) for x in match.group(1).split(" / ")]
        row = stored["t_without"][name]
        assert shown == [row["difference"][str(n)] for n in (1000, 2000, 4000, 8000)]
        assert row["T_with_nothing_removed_equals_frozen"] is True and row["repeatable_in_a_clean_clone"] is False
        for n in ("1000", "2000", "4000", "8000"):
            assert round(row["T_without_blocks"][n] - row["frozen_T"][n], 3) == row["difference"][n]


def test_the_json_has_no_trace_of_this_computer() -> None:
    text = (RESULTS / "checks.json").read_text(encoding="utf-8")
    assert not re.search(r"[A-Za-z]:[/\\]|/Users/|/home/", text)


def test_blocks_are_counted_from_the_start_and_the_rest_is_joined() -> None:
    size = overlap.BLOCK
    text = "a" * size + "b" * size + "c" * size + "d" * 5
    assert checks.without_blocks(text, {1}) == "a" * size + "c" * size + "d" * 5
    assert checks.without_blocks(text, set()) == text
    assert checks.without_blocks(text, {0, 1, 2}) == "d" * 5


def test_slip_units_are_the_units_of_position_word_and_nothing_else() -> None:
    units = [{"glyphs": "a", "out": "b", "cost": 1, "pos": "any"},
             {"glyphs": "ab", "out": "cd", "cost": 0, "pos": "word"}]
    keys = {"x": {"units": units, "codes": [{"word": "q", "entry": 1}]}}
    cut = checks.without_slip_units(keys)
    assert [u["glyphs"] for u in cut["x"]["units"]] == ["a"] and cut["x"]["codes"] == keys["x"]["codes"]
    assert len(keys["x"]["units"]) == 2                         # the stored keys are not changed


def test_the_run_is_the_one_final_run_of_the_cell() -> None:
    log = [json.loads(x) for x in (RESULTS / "final_runs.jsonl").read_text(encoding="utf-8").splitlines()]
    finished = {x["run"] for x in log if x["event"] == "finished"}
    runs = [x["run"] for x in log if x["event"] == "started" and x["cell"] == "nomenclator-hebrew-56"]
    assert [r for r in runs if r in finished] == [checks.HEBREW_56_RUN]


def test_a_swapped_plaintext_is_refused_before_anything_is_counted(tmp_path: Path) -> None:
    folder = tmp_path / "run"
    shutil.copytree(RESULTS / checks.HEBREW_56_RUN, folder)
    first, second = (folder / "inputs" / f"{x}.json" for x in ("r001", "r016"))
    changed = json.loads(first.read_text(encoding="utf-8"))
    changed["plain"] = json.loads(second.read_text(encoding="utf-8"))["plain"]
    first.write_text(json.dumps(changed), encoding="utf-8")
    with pytest.raises(ValueError, match="r001.*hash"):
        checks.load_controls(folder)


def test_an_invalid_key_is_an_error_and_not_a_miss() -> None:
    from arena import lang
    from arena.judge import rule
    cell, stored, _, _ = checks.load_controls(RESULTS / checks.HEBREW_56_RUN, limit=1)
    keys, lines, plain = stored[0]
    broken = {name: {**key, "schema_version": 1} for name, key in keys.items()}
    models = [lang.load(x) for x in cell.languages]
    with pytest.raises(ValueError, match="invalid"):
        checks.read_count([(broken, lines, plain)], models, lang.load(cell.language), rule.OFFICIAL)


def test_the_order_of_the_rules_does_not_change_the_json(monkeypatch: pytest.MonkeyPatch) -> None:
    from arena import lang
    from arena.judge import rule
    cell, stored, cut, _ = checks.load_controls(RESULTS / checks.HEBREW_56_RUN, limit=2)
    models, model = [lang.load(x) for x in cell.languages], lang.load(cell.language)
    before = json.dumps(checks.by_rule(stored, cut, models, model))
    monkeypatch.setattr(rule, "RULES", tuple(reversed(rule.RULES)))
    assert json.dumps(checks.by_rule(stored, cut, models, model)) == before
    assert list(json.loads(before)) == ["2.1", "2.2"]


def make_checkout(root: Path, name: str, raw: bool, frozen: bool = True) -> None:
    folder = root / "data" / "corpora" / name
    folder.mkdir(parents=True)
    config = {"works": {"model": [{"work": "m", "path": f"{name}/m"}],
                        "calibration": [{"work": "c", "path": f"{name}/c"}], "controls": []}}
    (folder / "config.json").write_text(json.dumps(config), encoding="utf-8")
    if frozen:
        (folder / "frozen.json").write_text("{}", encoding="utf-8")
    for work in ("m", "c") if raw else ():
        (root / "data" / "corpora" / "raw" / name / work).mkdir(parents=True)
        (root / "data" / "corpora" / "raw" / name / work / "clean.txt").write_text("x", encoding="utf-8")


def test_each_language_is_calculated_only_where_its_raw_works_are(tmp_path: Path) -> None:
    here, other = tmp_path / "here", tmp_path / "other"
    (here / "data" / "corpora" / "raw").mkdir(parents=True)                       # an empty raw folder
    make_checkout(here, "hebrew", raw=False)
    make_checkout(other, "hebrew", raw=True)
    make_checkout(other, "arabic", raw=True, frozen=False)                        # no frozen file: not available
    assert checks.root_for("hebrew", (here, other)) == other
    assert checks.root_for("hebrew", (here, None)) is None
    assert checks.root_for("arabic", (other,)) is None
