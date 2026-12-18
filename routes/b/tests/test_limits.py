"""Every final run of the route has its limits beside its status."""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from arena.judge import records
from arena.judge.cell import load_cell
from arena.judge.status import MANUSCRIPT
from routes.b.limits import RESULTS, enough, entry, errors_text, finals, fitting, limits, share, words_of_key

STORED = json.loads((RESULTS / "limits.json").read_text(encoding="utf-8"))
CELLS = RESULTS.parents[1] / "routes" / "b" / "cells"


def test_each_final_run_has_an_entry_and_no_other_has_one() -> None:
    folders = [x.name for x in RESULTS.iterdir() if x.is_dir() and not x.name.startswith("tune-")]
    assert finals() and sorted(STORED) == sorted(finals()) == sorted(folders)


def test_the_stored_entries_are_what_the_runs_give() -> None:
    assert limits() == STORED


@pytest.mark.parametrize("name", sorted(STORED))
def test_an_entry_says_all_three_things(name: str) -> None:
    x = STORED[name]
    assert x["state"] == "complete" and set(x["ceiling"]["share_of_glyphs_by_text"]) == {"A", "B"}
    for text in x["ceiling"]["share_of_glyphs_by_text"].values():
        assert text["units_in_key"] == {"latin": 413, "italian": 377}
    assert x["ceiling"]["d_could_be_true"] is False and "D could not be true" in x["print_beside_status"]
    assert "no copying errors in the controls" in x["given"] and x["not_given"]
    assert x["reference_only"] is x["cell"].startswith("known-")


def test_the_count_takes_glyphs_of_words_that_the_units_make() -> None:
    units = [("word", "ab"), ("start", "a"), ("end", "cd")]
    fits = words_of_key({"units": [{"pos": p, "glyphs": g} for p, g in units]})
    assert fits == {"ab", "acd"}
    assert fitting(["ab", "acd", "a", "cd", "xx"], fits) == (5, 10)


def test_a_rounded_share_does_not_decide() -> None:
    assert share((9423, 9919)) == 0.95 and not enough(9423, 9919)
    assert enough(95, 100) and not enough(94, 100) and not enough(0, 0)


def _copy(to: Path) -> tuple[Path, dict[str, Any], dict[str, Path]]:
    """A copy of one final run, its run.json, and the records of its manuscript texts by layout."""
    name = next(x for x in finals() if "random-latin" in x)
    folder = to / "b" / name
    shutil.copytree(RESULTS / name / "runs", folder / "runs")
    shutil.copy(RESULTS / name / "run.json", folder)
    shutil.copy(RESULTS / "final_runs.jsonl", to / "b")
    run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    return folder, run, {j.layout: folder / "runs" / f"{j.id}.json" for j in records.jobs_of(run)
                         if j.group == MANUSCRIPT}


def _says_nothing_about_the_manuscript(x: dict[str, Any]) -> None:
    assert x["state"] == "incomplete" and x["ceiling"] is None
    assert x["print_beside_status"].startswith("Incomplete run") and "could not be true" not in x["print_beside_status"]


def test_a_failed_solver_without_keys(tmp_path: Path) -> None:
    folder, _, at = _copy(tmp_path)
    assert entry(folder) == STORED[folder.name]
    at["A"].write_text(json.dumps({"outcome": "failed", "why": "an error"}), encoding="utf-8")
    _says_nothing_about_the_manuscript(entry(folder))
    assert "1 of 102 runs have no result" in entry(folder)["print_beside_status"]


def test_a_missing_layout(tmp_path: Path) -> None:
    folder, _, at = _copy(tmp_path)
    at["B"].unlink()
    _says_nothing_about_the_manuscript(entry(folder))


@pytest.mark.parametrize("layout_or_control", ["A", "control"])
@pytest.mark.parametrize(("change", "reason"), [
    (lambda keys: {**keys, "latin": None}, "latin: the key is not a JSON object"),
    (lambda keys: {**keys, "latin": {}}, "latin: "),
    (lambda keys: {"latin": keys["latin"]}, "italian: there is no key"),
    (lambda keys: {**keys, "latin": {k: v for k, v in keys["latin"].items() if k != "language"}}, "latin: "),
    (lambda keys: None, "there are no keys"),
    (lambda keys: {}, "latin: there is no key"),
], ids=["null", "empty", "a language is missing", "the key names no language", "all null", "all empty"])
def test_a_run_recorded_as_done_with_a_useless_key(tmp_path: Path, layout_or_control: str, change: Any,
                                                   reason: str) -> None:
    folder, run, at = _copy(tmp_path)
    control = next(j for j in records.jobs_of(run) if j.group == "control")
    path = at.get(layout_or_control, folder / "runs" / f"{control.id}.json")
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["outcome"] == "done"
    path.write_text(json.dumps({**record, "keys": change(record["keys"])}), encoding="utf-8")
    x = entry(folder)
    assert x["state"] == "incomplete" and x["print_beside_status"].startswith("Incomplete run")
    assert f"{path.stem} is recorded as done, but {reason}" in x["print_beside_status"]
    assert (x["ceiling"] is None) is (layout_or_control == "A")


def test_a_stopped_run_and_one_without_run_json(tmp_path: Path) -> None:
    folder, _, _ = _copy(tmp_path)
    log = folder.parent / "final_runs.jsonl"
    lines = [x for x in log.read_text(encoding="utf-8").splitlines() if '"event": "started"' in x]
    log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    _says_nothing_about_the_manuscript(entry(folder))
    everything = limits(folder.parent)
    assert sorted(everything) == sorted(finals())           # the other three folders are not there at all
    for x in everything.values():
        _says_nothing_about_the_manuscript(x)


def test_the_copying_error_comes_from_the_cell() -> None:
    assert errors_text(0.0) == "no copying errors in the controls"
    assert "5% of the written words" in errors_text(0.05)


def test_the_cell_file_of_each_run_is_in_the_repository() -> None:
    for at in RESULTS.glob("*/run.json"):
        cell = json.loads(at.read_text(encoding="utf-8"))["cell"]
        assert load_cell(CELLS / f"{cell['name']}.json").as_dict() == cell
