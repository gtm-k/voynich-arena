"""Check the public scoring table against the decisions of the judge."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import pytest

from arena import lang
from arena.judge import attempt, records, rule, status
from arena.judge.disguise import disguise
from arena.types import Decoded, Line
from routes.b.cipher import KNOWN, RANDOM
from routes.f.score import CONTROL, EXTRACT, NEGATIVE, guesses
from tests.runner.test_records import control_of, judged, put, tuned

ROOT = Path(__file__).resolve().parents[2]
DOC = (ROOT / "docs/scoring.md").read_text(encoding="utf-8")
GUIDE = " ".join(DOC.split())


def test_scoring_contract() -> None:
    for version in rule.RULES:
        assert f"Rule {version.name}, {version.standing}" in DOC
    table = DOC.split("## 4.")[1].split("## 5.")[0]
    names = re.findall(r"^\| \d+ \| ([a-z ]+) \|", table, re.M)
    minimum, limit = status.ENOUGH, status.MAX_FALSE_ALARMS
    quiet = dict.fromkeys(status.NEGATIVES, limit)
    loud = {**quiet, "twin": limit + 1}
    assert names == [
        status.decide(False, loud, minimum, minimum, True),
        status.decide(True, loud, minimum, minimum, True),
        status.decide(True, quiet, minimum, minimum, True),
        status.decide(True, quiet, minimum - 1, minimum, True),
        status.decide(True, quiet, minimum - 1, minimum - 1, False),
        status.decide(True, quiet, minimum - 1, minimum, False),
        status.decide(True, quiet, minimum, minimum, False),
    ]
    assert status.decide(True, quiet, minimum, minimum - 1, True) == names[3]
    assert f"at least {minimum} of {status.DRAWS} controls" in table
    assert f"at least {minimum} of {status.DRAWS} true-key decodes" in table
    assert f"at most {limit} false alarm in {status.DRAWS} for each negative family" in table


def test_coverage_and_edit_limits() -> None:
    # These cutoffs live in integer comparisons. Probe the inclusive boundaries.
    coverage, = map(int, re.findall(r"at least (\d+)% of the input glyphs", DOC))
    edit, = map(int, re.findall(r"at most (\d+)% of the true plaintext length", DOC))
    model = lang.load("latin")
    for offset, expected in ((0, True), (1, False)):
        value = Decoded("a" * 1000, 1000, coverage * 10 - offset, 0)
        assert rule.measure(value, model, False, -10).conditions["2 covered glyphs"] is expected
        assert rule.close_enough("a" * (100 - edit - offset), "a" * 100) is expected


def test_worked_example() -> None:
    example = DOC.split("### Worked example")[1].split("### Choosing")[0].replace("−", "-")
    data = records.read(ROOT / "examples/sample.json")
    lines = [Line("", "", tuple(s.split())) for s in data["lines"]]
    for version in rule.RULES:
        verdict = rule.single(data["key"], lines, lang.load(data["key"]["language"]), version)
        part, = verdict.parts
        assert verdict.d and part.t is not None and part.f is not None and part.over is not None
        assert f"{part.letters:,} letters" in example
        assert f"T = {part.t:.6f}" in example and f"F is {part.f:.6f}" in example
        assert f"{part.over:+.3f} under {version.name}" in example


def test_attempt_reader(tmp_path: Path) -> None:
    data = records.read(ROOT / "examples/sample.json")
    data.pop("name")
    path = tmp_path / "attempt.json"
    source = json.dumps(data)
    path.write_text(source, encoding="utf-8")
    expected = attempt.score(path, lang.load)
    assert "unrated | rule 2.2" in expected
    bare = tmp_path / "key.json"
    lines = tmp_path / "lines.txt"
    bare.write_text(json.dumps(data["key"]), encoding="utf-8")
    lines.write_text("\n".join(data["lines"]), encoding="utf-8")
    assert attempt.score(bare, lang.load, lines) == expected
    assert "invalid key" in attempt.score(bare, lang.load)
    lines.write_text("different text", encoding="utf-8")
    assert attempt.score(path, lang.load, lines) == expected
    path.write_text(source.replace('"language":', '"language": "latin", "language":', 1), encoding="utf-8")
    assert "field appears twice" in attempt.score(path, lang.load)
    for separator in ("\n", "\r", "\u2028"):
        data["lines"] = ["one" + separator + "two"]
        path.write_text(json.dumps(data), encoding="utf-8")
        assert "holds a line break" in attempt.score(path, lang.load)
    assert "`name` is optional" in GUIDE
    assert "repeated JSON fields" in GUIDE and "line break inside a line" in GUIDE


def test_anonymous_ids_preserve_grouping() -> None:
    inputs = [Line(s, p, ("xy",)) for s, p in [("A", "r"), ("A", "v"), ("B", "r"), ("A", "r")]]
    lines, _ = disguise(inputs, 5)
    assert [(x.sheet, x.page) for x in lines] == [("s1", "p1"), ("s1", "p2"), ("s2", "p3"), ("s1", "p1")]
    assert "sheet identifiers (`s1`, `s2`" in GUIDE and "page identifiers (`p1`, `p2`" in GUIDE


def test_route_b_keys_in_stored_control_draws() -> None:
    families = []
    for path in ROOT.glob("results/b/*/run.json"):
        run = records.read(path)
        if run["mode"] != "final":
            continue
        family = run["cell"]["family"]
        families.append(family)
        keys = [records.digest(records.read(path.parent / "inputs" / f"{j.id}.json")["key"])
                for j in records.jobs_of(run) if j.group == status.CONTROL]
        assert len(keys) == status.DRAWS
        assert len(set(keys)) == (1 if family == KNOWN else status.DRAWS)
    assert sorted(families) == [KNOWN, KNOWN, RANDOM, RANDOM]
    assert f"`{KNOWN}`" in GUIDE and "one fixed key for all 20 texts in each reference cell" in GUIDE


def test_counting_final_and_tuning_groups(tmp_path: Path) -> None:
    results = [status.Result(status.CONTROL, layout, n, "valid", read=True)
               for layout in status.LAYOUTS for n in range(status.PER_LAYOUT)]
    for rows, hits in ((results[:-1], None), (results, 20)):
        group = status.report(rows, {"language": "latin"}, 1)["groups"][status.CONTROL]
        assert group["hits"] == hits and (group["interval"] is None) == (hits is None)
    folder = tuned(tmp_path / "tune")
    assert judged(folder)["rules"][0]["groups"]["control"]["hits"] == 1
    (folder / "runs" / f"{control_of(folder)}.json").unlink()
    assert judged(folder)["rules"][0]["groups"]["control"]["hits"] is None
    assert "final control, true-key or negative group needs 20 valid results" in GUIDE
    assert "A complete tuning group can report hits with fewer than 20 results" in GUIDE


def test_manuscript_results_wait_for_the_completion_event(tmp_path: Path) -> None:
    folder = tmp_path / "final"
    folder.mkdir()
    cell = records.read(ROOT / "examples/cell-simple-latin.json")
    run = {"mode": "final", "cell": cell, "salt": "test"}
    keys = {s: {"schema_version": 2, "space_mode": "hard", "language": s, "units": []} for s in cell["languages"]}
    for job in records.jobs_of(run):
        if job.group == status.MANUSCRIPT:
            given = records.input_of(job, [Line("a", "x", ("xy",))], {})
            put(folder / "inputs" / f"{job.id}.json", given)
            put(folder / "runs" / f"{job.id}.json", {
                "outcome": "done", "keys": keys, "solver_seed": job.solver_seed, "solving_sha256": "test",
                "input_sha256": records.digest(given), "output_sha256": records.digest(keys),
            })
    for event, missing in (("started", 2), ("complete", 0)):
        with records.log_at(folder).open("a", encoding="utf-8") as log:
            log.write(json.dumps({"event": event, "run": folder.name}) + "\n")
        result = records.judge_folder(folder, run, lang.load)["rules"][0]
        assert result["groups"][status.MANUSCRIPT]["missing"] == missing
        assert len(result["manuscript"]) == 2 - missing
    assert "A and B count as missing until the runner logs `complete`" in GUIDE


def test_replay_tolerance_is_absolute_and_inclusive() -> None:
    tolerance, = re.findall(r"absolute difference of at most `(1e-\d+)`", GUIDE)
    limit = float(tolerance)
    assert limit == records.TOLERANCE
    for sign in (-1, 1):
        assert records.differences(0.0, sign * limit) == []
        assert records.differences(0.0, sign * math.nextafter(limit, math.inf))
    assert records.differences(1_000_000.0, 1_000_000.0 + 2 * limit)
    assert records.differences(0, 0.0)


@pytest.mark.parametrize("extracts,others,missing_extracts,missing_others,blind", [
    (3, 2, 0, 0, False), (2, 2, 0, 0, True), (3, 3, 0, 0, True),
    (2, 2, 1, 0, "undetermined"), (3, 2, 0, 1, "undetermined"),
    (3, 1, 1, 1, False), (1, 2, 1, 0, True), (3, 3, 1, 1, True),
])
def test_route_f_blindness(extracts: int, others: int, missing_extracts: int, missing_others: int,
                           blind: bool | str) -> None:
    rows = []
    for kinds, yes, missing in (([EXTRACT] * 4, extracts, missing_extracts),
                                ([CONTROL] * 4 + [NEGATIVE] * 4, others, missing_others)):
        for i, kind in enumerate(kinds):
            row = {"kind": kind}
            if i < len(kinds) - missing:
                row["says_voynich"] = i < yes
            rows.append(row)
    assert guesses(rows)["blind"] == blind
    assert "at least 3 of the 4 extracts" in GUIDE and "at most 2 of the 8 other packets" in GUIDE
    assert "missing guesses could change the decision" in GUIDE and "`undetermined`" in GUIDE
