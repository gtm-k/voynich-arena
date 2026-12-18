"""Replay a final cell with different statuses under the two versions. No search is run."""
from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

from arena import runner
from arena.judge import records

P2 = Path(__file__).resolve().parents[2] / "results/p2/20261217T080133Z-simple-latin-0-2c2b"


@pytest.fixture(scope="module")
def replayed() -> dict[str, Any]:
    report, faults = runner.recheck(P2)
    assert faults == []
    return report


def test_phase_2_keeps_its_old_status_and_replays_under_both_rules(replayed: dict[str, Any]) -> None:
    old = records.read(P2 / "status.json")
    line, = records.events(P2, "finished")
    assert "status_rule" not in old and "status_rule" not in line
    assert old["status"] == line["status"] == "unspecific"
    assert replayed["status_rule"] == "2.2" and replayed["status"] == "not detected"
    assert {p["rule"]: p["status"] for p in replayed["rules"]} == line["by_rule"]


@pytest.mark.parametrize("version", ["2.2", "2.1"])
@pytest.mark.parametrize("legacy", [True, False])
def test_counts_and_text_are_checked_by_name(replayed: dict[str, Any], version: str, legacy: bool) -> None:
    stored = records.read(P2 / "status.json") if legacy else deepcopy(replayed)
    stored["rules"].reverse()
    assert records.report_differences(stored, replayed) == []
    part = next(p for p in stored["rules"] if p["rule"] == version)
    part["groups"]["twin"]["hits"] += 1
    part["text"][0] = "different conclusion"
    found = records.report_differences(stored, replayed)
    assert len(found) == 2
    assert any(f"/rules/{version}/groups/twin/hits" in x for x in found)
    assert any(f"/rules/{version}/text/0" in x for x in found)


def test_new_cell_and_finished_line_name_the_same_rule(tmp_path: Path, replayed: dict[str, Any]) -> None:
    folder = tmp_path / "cell"
    folder.mkdir()
    summary = runner._summary(replayed)
    assert summary == {"status": "not detected", "status_rule": "2.2",
                       "by_rule": {"2.2": "not detected", "2.1": "unspecific"}}
    for bad in ({}, {"status_rule": "2.1"}, {"status": "unspecific"}, {"by_rule": {"2.2": "not detected"}}):
        line = {"event": "finished", "run": folder.name, **summary, **bad}
        records.log_at(folder).write_text(json.dumps(line) + "\n", encoding="utf-8")
        assert bool(runner._against_finish(folder, replayed, True)) == bool(bad)
    for bad in ({"status_rule": "2.1"}, {"status_rule": None}, {"status": "unspecific"},
                {"rules": [replayed["rules"][0]] * 2}):
        assert records.report_differences(replayed | bad, replayed)


def test_old_status_and_old_log_cannot_take_the_new_status(
        tmp_path: Path, replayed: dict[str, Any]) -> None:
    stored = records.read(P2 / "status.json")
    assert records.report_differences(stored | {"status": replayed["status"]}, replayed)
    folder = tmp_path / P2.name
    folder.mkdir()
    line, = records.events(P2, "finished")
    for change in ({"status": replayed["status"]}, {"status_rule": "2.2"},
                   {"by_rule": line["by_rule"] | {"2.1": "lead"}},
                   {"by_rule": line["by_rule"] | {"2.2": "lead"}}):
        records.log_at(folder).write_text(json.dumps(line | change), encoding="utf-8")
        assert runner._against_finish(folder, stored, True)
