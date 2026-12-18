"""Section 4 of the contract: the status table, its order, its counts and its sentences."""
from __future__ import annotations

import json
from typing import Any

import pytest

from arena.judge import status
from arena.judge.status import Result

CELL = {"family": "simple", "language": "tala", "error": 0.0, "solver": "routes.base.simple"}


def results(read: int = 20, accepted: int = 20, alarms: dict[str, int] | None = None, found: str = "",
            bad: dict[str, str] | None = None) -> list[Result]:
    """A whole cell. found: the layouts with D true. bad: for a group, the outcome of all its results."""
    alarms, bad, out = alarms or {}, bad or {}, []
    hits = {"control": read, "true_key": accepted, **{f: alarms.get(f, 0) for f in status.NEGATIVES}}
    for group, n in hits.items():
        for i in range(20):
            how = bad.get(group, "valid")
            hit = (i < n) if how == "valid" else None
            out.append(Result(group, "AB"[i // 10], i, how, hit, hit if group == "control" else None))
    for i, layout in enumerate("AB"):
        out.append(Result("manuscript", layout, i, bad.get("manuscript", "valid"), layout in found, None, "tala", 0.1))
    return out


def status_of(*args: Any, **kwargs: Any) -> str:
    return str(status.report(results(*args, **kwargs), CELL, 1)["status"])


def test_each_row() -> None:
    assert status.report(results()[1:], CELL, 1)["status"] == "incomplete"
    assert status_of(alarms={"twin": 2}) == "unspecific"
    assert status_of(found="A") == "candidate"
    assert status_of(found="B") == "candidate"
    assert status_of(read=9, found="A") == "lead"
    assert status_of(accepted=9) == "rule blind"
    assert status_of(read=9) == "solver blind"
    assert status_of() == "not detected"


def test_neighbouring_rows_that_both_apply() -> None:
    assert status_of(alarms={"twin": 2}, bad={"markov": "missing"}) == "incomplete"         # 1 and 2
    assert status_of(alarms={"copying": 2}, found="A") == "unspecific"                      # 2 and 3
    assert status_of(alarms={"copying": 2}, found="A", read=9) == "unspecific"              # 2 and 4
    assert status_of(found="AB") == "candidate"                                             # 3 before 4
    assert status_of(accepted=9, found="A") == "lead"                                       # 4 and 5
    assert status_of(read=9, accepted=9) == "rule blind"                                    # 5 and 6
    assert status.decide(True, {}, 10, 10, False) == "not detected"                         # 6 and 7 at the limit


def test_limits() -> None:
    assert status_of(alarms=dict.fromkeys(status.NEGATIVES, 1)) == "not detected"
    for family in status.NEGATIVES:
        assert status_of(alarms={family: 2}) == "unspecific"
    assert status_of(read=10, accepted=10, found="A") == "candidate"


def test_every_negative_run_with_an_invalid_key_is_incomplete_and_not_quiet() -> None:
    got = status.report(results(bad=dict.fromkeys(status.NEGATIVES, "invalid")), CELL, 1)
    assert got["status"] == "incomplete"
    assert got["groups"]["twin"] == {"required": 20, "valid": 0, "invalid": 20, "missing": 0, "unaudited": 0,
                                     "hits": None, "interval": None}


@pytest.mark.parametrize("read, accepted, low", [(9, 20, "controls read"), (15, 9, "true-key decodes accepted")])
def test_lead_names_the_low_count_and_shows_both(read: int, accepted: int, low: str) -> None:
    got = status.report(results(read, accepted, found="A"), CELL, 1)
    assert got["status"] == "lead"
    assert got["text"][0].startswith("lead. ") and got["text"][0].endswith(f": {low}.")
    assert got["text"][1] == f"Controls read: {read} of 20. True-key decodes accepted: {accepted} of 20."
    assert status.render(got).startswith("lead. ")


@pytest.mark.parametrize("group", ["control", "true_key", "twin", "manuscript"])
@pytest.mark.parametrize("how", ["invalid", "missing", "unaudited"])
def test_any_result_that_is_not_valid_makes_the_cell_incomplete(group: str, how: str) -> None:
    got = status.report(results(bad={group: how}, found="A"), CELL, 1)
    assert got["status"] == "incomplete" and status.NO_WEIGHT in got["text"]


def test_absent_results_are_counted_as_missing_in_their_layout() -> None:
    some = [r for r in results() if not (r.group == "control" and r.layout == "B")]
    got = status.report(some, CELL, 1)["groups"]["control"]
    assert (got["valid"], got["missing"], got["hits"]) == (10, 10, None)


def test_a_result_given_twice_is_an_error() -> None:
    every = results()
    with pytest.raises(ValueError, match="twice"):
        status.report([*every, every[0]], CELL, 1)
    with pytest.raises(ValueError, match="twice"):
        status.report([every[1], *every[1:]], CELL, 1)
    with pytest.raises(ValueError, match="unknown group"):
        status.report([*every, Result("other", "A", 1, "valid")], CELL, 1)


def test_interval() -> None:
    assert status.interval(0, 20) == (0.0, pytest.approx(0.16843, abs=1e-5))
    assert status.interval(20, 20) == (pytest.approx(0.83157, abs=1e-5), 1.0)
    assert status.interval(10, 20) == (pytest.approx(0.27196, abs=1e-5), pytest.approx(0.72804, abs=1e-5))


def test_fixed_sentences() -> None:
    blind = status.report(results(read=3, accepted=4), CELL, 1)["text"]
    assert blind[0].endswith("D accepted fewer than 10 of 20 true-key decodes. This result does not establish the "
                             "cause or the solver's capability.")
    assert blind[1:] == ["Controls read: 3 of 20. True-key decodes accepted: 4 of 20.", status.ABSENCE]
    assert status.ABSENCE in status.report(results(read=3), CELL, 1)["text"]
    assert status.report(results(read=17), CELL, 1)["text"][0] == \
        "not detected; this solver reads 17 of 20 such ciphers."
    assert "unabbreviated Latin" in status.report(results(), {**CELL, "language": "latin"}, 1)["text"][0]
    notes = status.report(results(), CELL, 4)["notes"]
    assert any("probability 0.39" in x for x in notes) and "Start number in this route's log: 4." in notes
    assert round(0.9**20 + 20 * 0.1 * 0.9**19, 2) == 0.39


def test_no_status_claims_too_much() -> None:
    for got in (status.report(results(found="A"), CELL, 1), status.report(results(), CELL, 1)):
        text = status.render(got).lower()
        assert not any(x in text for x in ("excluded", "confirmed", "decipher", "ruled out"))


def test_controls_with_d_true_that_were_not_read_are_listed() -> None:
    some = results(read=19)
    i = next(i for i, r in enumerate(some) if r.group == "control" and not r.read)
    some[i] = Result("control", "B", 19, "valid", True, False, "mira")
    assert status.report(some, CELL, 1)["misses_with_d"] == ["B 19: mira"]


def test_the_report_is_plain_json() -> None:
    got = status.report(results(bad={"manuscript": "missing"}), CELL, 1)
    assert json.loads(json.dumps(got, allow_nan=False)) == got
    assert "missing" in status.render(got)
