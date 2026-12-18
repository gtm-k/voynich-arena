"""The cell file, the list of runs and the seeds."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from arena import runner
from arena.judge.cell import Job, cell_from, check_pair, derive, final_jobs, load_cell, tuning_jobs
from arena.judge.status import NEGATIVES
from tests.judge import fakes

RAW: dict[str, Any] = {
    "name": "t", "route": "test", "family": "simple", "language": "tala", "error": 0.0, "languages": ["tala", "mira"],
    "solver": "routes.base.simple", "settings": {"restarts": 2}, "threads": 4, "time_limit_s": 60,
    "uses_model": False}


def test_the_example_cell_is_valid() -> None:
    cell = load_cell(Path(__file__).resolve().parents[2] / "examples" / "cell-simple-latin.json")
    assert cell.settings == {"restarts": 20} and cell_from(cell.as_dict()) == cell


@pytest.mark.parametrize("change, why", [
    ({"languages": ["tala"]}, "two"), ({"languages": ["tala", "tala"]}, "two"),
    ({"languages": ["mira", "x"]}, "one of"),
    ({"error": 1.5}, "error"), ({"threads": 0}, "threads"), ({"time_limit_s": 0}, "time_limit"),
    ({"name": "../x"}, "letters"), ({"route": "A B"}, "letters"), ({"settings": []}, "settings"),
    ({"uses_model": "no"}, "uses_model"), ({"uses_model": 0}, "uses_model"), ({"languages": "tala"}, "list"),
    ({"language": 5}, "texts"), ({"languages": ["tala", 5]}, "texts"), ({"error": "0"}, "numbers"),
    ({"error": float("nan")}, "numbers"), ({"time_limit_s": float("inf")}, "numbers"), ({"threads": 2.5}, "whole"),
    ({"threads": True}, "numbers"), ({"time_limit_s": 10**400}, "numbers"), ({"extra": 1}, "fields")])
def test_bad_cells(change: dict[str, Any], why: str) -> None:
    with pytest.raises(ValueError, match=why):
        cell_from({**RAW, **change})


def test_minus_zero_is_zero() -> None:
    cells = [cell_from({**RAW, "error": x}) for x in (0.0, -0.0, 0)]
    assert [str(c.error) for c in cells] == ["0.0"] * 3


def test_a_pair_differs_only_in_solver_and_settings() -> None:
    one = cell_from(RAW)
    check_pair(one, cell_from({**RAW, "name": "u", "solver": "other", "settings": {"space_mode": "free"}}))
    for change in ({"name": "t"}, {"error": 0.05}, {"language": "mira"}, {"languages": ["mira", "tala"]},
                   {"family": "x"}, {"route": "y"}, {"time_limit_s": 61}):
        with pytest.raises(ValueError, match="pair"):
            check_pair(one, cell_from({**RAW, "name": "u", **change}))


def test_a_cell_has_102_runs() -> None:
    jobs = final_jobs(cell_from(RAW), "salt")
    assert len(jobs) == len({j.id for j in jobs}) == 102
    want = {(g, x): 10 for g in ("control", *NEGATIVES) for x in "AB"} | {("manuscript", x): 1 for x in "AB"}
    assert Counter((j.group, j.layout) for j in jobs) == want


def test_order_and_seeds_follow_from_the_salt() -> None:
    cell = cell_from(RAW)
    one, again, other = (final_jobs(cell, s) for s in ("a", "a", "b"))
    assert one == again
    assert [j.label for j in one] != [j.label for j in other]
    assert [j.id for j in one] == [j.id for j in other] == [f"r{i:03d}" for i in range(102)]    # no role in the name
    assert not {j.seed for j in one} & {j.seed for j in other}
    groups = [j.group for j in one]
    assert len(set(groups[:20])) > 3                                         # shuffled, not group by group
    seeds = [s for j in one for s in (j.seed, j.solver_seed)]
    assert len(set(seeds)) == len(seeds)


def test_final_seeds_are_never_tuning_seeds() -> None:
    assert all(1000 <= derive("s", "control", "simple", i) < 2**32 for i in range(5000))


def test_tuning_jobs() -> None:
    jobs = tuning_jobs(4, 2, 996)
    assert Counter(j.group for j in jobs) == {"control": 4, **dict.fromkeys(NEGATIVES, 2)}
    assert {j.seed for j in jobs} == {996, 997, 998, 999}
    assert [j.group for j in jobs] != sorted((j.group for j in jobs), key=["control", *NEGATIVES].index)
    for bad in ((5, 1, 996), (1, 1, 0), (1, 1, 1000), (0, 0, 1), (-1, 1, 1)):
        with pytest.raises(ValueError, match="1 to 999"):
            tuning_jobs(*bad)


def test_tuning_refuses_a_manuscript_text() -> None:
    job = Job("manuscript", "A", 0, 1, 1)
    with pytest.raises(PermissionError, match="final"):
        runner._make_input(job, cell_from(RAW), fakes, "tune")
