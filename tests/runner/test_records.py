"""The report of a run folder: both rules, errors while judging, model runs, and missing runs."""
from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from arena.judge import records, rule
from arena.judge.cell import cell_from, tuning_jobs
from arena.judge.disguise import disguise
from arena.runner import _make_input
from tests.judge import fakes
from tests.runner.test_cell import RAW


def tuned(folder: Path, **cell: Any) -> Path:
    """A folder of a tuning run whose solver gave the true key of the control, and an empty key for the negatives."""
    run = {"mode": "tune", "cell": cell_from({**RAW, **cell}).as_dict(), "controls": 1, "negatives": 1, "first_seed": 1}
    folder.mkdir(parents=True)
    put(folder / "run.json", run)
    for job in tuning_jobs(1, 1, 1):
        unit, known = _make_input(job, cell_from(run["cell"]), fakes, "tune")
        given = records.input_of(job, unit.judged, known)
        keys = {x: {**known.get("key", fakes.simple_key(x, {})), "language": x} for x in ("tala", "mira")}
        put(folder / "inputs" / f"{job.id}.json", given)
        put(folder / "runs" / f"{job.id}.json", {
            "outcome": "done", "why": "", "solver_seed": job.solver_seed, "keys": keys, "seconds": 2.0,
            "signs": disguise(unit.solving, job.seed)[1], "output_sha256": records.digest(keys),
            "input_sha256": records.digest(given), "solving_sha256": "x"})
    return folder


def put(path: Path, value: Any) -> None:
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def judged(folder: Path, rules: Sequence[rule.Rule] = rule.RULES) -> dict[str, Any]:
    return records.judge_folder(folder, records.read(folder / "run.json"), fakes.load, rules)


def control_of(folder: Path) -> str:
    return next(j.id for j in tuning_jobs(1, 1, 1) if j.group == "control")


def outcomes(report: dict[str, Any], part: int = 0) -> dict[str, tuple[str, Any, str]]:
    return {r["group"]: (r["outcome"], r["d"], r["why"]) for r in report["rules"][part]["runs"]}


def test_every_rule_is_reported_from_the_same_runs_and_the_official_one_first(tmp_path: Path) -> None:
    strict = rule.Rule("9.9", "proposed", lambda *_: 0.0, "A fixed sentence.")          # F is always under 0
    report = judged(tuned(tmp_path / "t"), (rule.OFFICIAL, strict))
    assert [(p["rule"], p["standing"]) for p in report["rules"]] == [("2.2", "official"), ("9.9", "proposed")]
    assert [p["groups"]["control"]["hits"] for p in report["rules"]] == [1, 0]
    assert [p["groups"]["true_key"]["hits"] for p in report["rules"]] == [1, 0]
    text = records.render(report)
    assert text.index("=== Rule 2.2 (official) ===") < text.index("=== Rule 9.9 (proposed) ===\nA fixed sentence.\n")


def test_a_report_has_both_versions(tmp_path: Path) -> None:
    report = judged(tuned(tmp_path / "t"))
    assert [p["rule"] for p in report["rules"]] == ["2.2", "2.1"]
    text = records.render(report)
    assert text.startswith("=== Rule 2.2 (official) ===")
    assert report["status_rule"] == "2.2"
    assert "=== Rule 2.1 (first rule, replaced) ===" in text


def test_an_error_while_judging_one_key_makes_only_that_run_invalid(tmp_path: Path,
                                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    folder, real = tuned(tmp_path / "t"), rule.ranked

    def breaks(keys: Any, *args: Any) -> rule.Verdict:
        if keys["tala"]["units"]:
            raise RecursionError("too deep")
        return real(keys, *args)
    monkeypatch.setattr(rule, "ranked", breaks)
    got = outcomes(judged(folder))
    assert got["control"][:2] == ("invalid", None)
    assert "error while judging: RecursionError: too deep" in got["control"][2]
    assert got["true_key"][:2] == ("valid", True) and got["twin"][0] == "valid"


def test_a_huge_cost_makes_the_run_invalid(tmp_path: Path) -> None:
    folder = tuned(tmp_path / "t")
    at = folder / "runs" / f"{control_of(folder)}.json"
    run = records.read(at)
    run["keys"]["tala"]["units"][0]["cost"] = 10**400
    put(at, {**run, "output_sha256": records.digest(run["keys"])})
    outcome, _, why = outcomes(judged(folder))["control"]
    assert outcome == "invalid" and "finite" in why


@pytest.mark.parametrize("kind", ["inputs", "runs"])
@pytest.mark.parametrize("text", ["{", "[]", "{}", "null", '{"outcome": "done"}', '{"judged": [["a"]]}'])
def test_a_damaged_file_makes_only_its_run_unaudited(tmp_path: Path, kind: str, text: str) -> None:
    folder = tuned(tmp_path / "t")
    (folder / kind / f"{control_of(folder)}.json").write_text(text, encoding="utf-8")
    got = outcomes(judged(folder))
    assert got["control"][0] == got["true_key"][0] == "unaudited" and got["control"][2]
    assert got["twin"][0] == "valid"


def test_a_damaged_row_is_found_before_it_is_used(tmp_path: Path) -> None:
    folder = tuned(tmp_path / "t")
    at = folder / "inputs" / f"{control_of(folder)}.json"
    put(at, {**records.read(at), "judged": [["only one field"]]})
    why = outcomes(judged(folder))["control"][2]
    assert why == "the stored input does not match its hash"


def call(run_id: str, role: str = "solve", passed: bool = True) -> str:
    return json.dumps({"run_id": run_id, "role": role, "outcome": "ok", "faults": [], "audit": {"passed": passed}})


def test_runs_with_a_model_are_unaudited_until_their_calls_are_joined(tmp_path: Path) -> None:
    folder = tuned(tmp_path / "t", uses_model=True)
    name = f"t.{control_of(folder)}"

    def outcome(*rows: str) -> dict[str, str]:
        (folder / "calls.jsonl").write_text("\n".join(rows), encoding="utf-8")
        return {g: x[0] for g, x in outcomes(judged(folder)).items()}
    assert {g: x[0] for g, x in outcomes(judged(folder)).items()} == {
        "true_key": "valid", **dict.fromkeys(("control", "twin", "markov", "copying", "scrambled"), "unaudited")}
    assert outcome(call(name))["control"] == "valid" and outcome(call(name))["twin"] == "unaudited"
    assert outcome(call(name, passed=False))["control"] == "unaudited"
    assert outcome(call(name, passed=False), call(name))["control"] == "valid"                # a second attempt
    assert outcome(call(name), call(name, "check", False))["control"] == "unaudited"          # another role failed


def test_the_judge_does_not_decide_about_time(tmp_path: Path) -> None:
    """The runner accepted these runs. A stored time above the limit, for example a rounded one, changes nothing."""
    folder = tuned(tmp_path / "t", time_limit_s=1.0009)
    for at in (folder / "runs").iterdir():
        put(at, {**records.read(at), "seconds": 1.001})
    assert {x[0] for x in outcomes(judged(folder)).values()} == {"valid"}


def test_groups_that_were_not_asked_for(tmp_path: Path) -> None:
    folder = tuned(tmp_path / "t")
    put(folder / "run.json", {**records.read(folder / "run.json"), "negatives": 0})
    report = judged(folder)
    assert report["rules"][0]["groups"]["twin"]["hits"] is None
    text = records.render(report)
    assert text.count("not requested") == 2 * 4 and "0 of 0" not in text


def test_no_hit_count_when_a_tuning_run_is_missing(tmp_path: Path) -> None:
    folder = tuned(tmp_path / "t")
    (folder / "runs" / f"{control_of(folder)}.json").unlink()
    report = judged(folder)
    groups = report["rules"][0]["groups"]
    assert groups["control"] == {"required": 1, "valid": 0, "invalid": 0, "missing": 1, "unaudited": 0, "hits": None}
    assert groups["twin"]["hits"] == 0
    text = records.render(report)
    assert "no count, not all runs are valid; valid 0, invalid 0, missing 1, unaudited 0" in text
    assert "Solver time of 4 runs: median 2.0 s, longest 2.0 s" in text


def test_judge_failure_names_the_job_rule_and_cause(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = tuned(tmp_path / "t")

    def breaks(*args: Any) -> None:
        try:
            raise MemoryError("no room " + "a" * 350 + " end of cause")
        except MemoryError as cause:
            raise RuntimeError("cannot score " + "b" * 350 + " end of error") from cause

    monkeypatch.setattr(rule, "ranked", breaks)
    for part in judged(folder)["rules"]:
        entry = next(r for r in part["runs"] if r["group"] == "control")
        assert entry["outcome"] == "invalid"
        for clue in (control_of(folder), part["rule"], "RuntimeError: cannot score", "MemoryError: no room",
                     "end of error", "end of cause"):
            assert clue in entry["why"]


def test_render_legacy_report_uses_current_names_without_changing_it() -> None:
    folder = Path(__file__).resolve().parents[2] / "results/p2/20261217T080133Z-simple-latin-0-2c2b"
    old = records.read(folder / "status.json")
    before = records.digest(old)
    text = records.render(old)
    assert text.startswith("=== Rule 2.2 (official) ===")
    assert "=== Rule 2.1 (first rule, replaced) ===" in text
    assert "proposed" not in text and records.digest(old) == before
