"""No observation required. Check the decision rule and bootstrap unit on adversarial fixtures."""

from collections import Counter

import numpy as np
import pytest

from routes.v import build, grading, scoring, stats
from routes.v.design import Row


def test_power_and_reach_replace_counts() -> None:
    for t, n, target in [(2, 38, 700), (3, 100, 800)]:
        sheets = [str(i % 19) for i in range(n)]
        result = stats.decide(t, True, sheets, [1] * n)
        assert result["status"] == "found"
        assert result["simulation"]["required"] == target
        assert result["simulation"]["false_alarms"] <= 19
        assert stats.decide(t, True, ["x"] * n, [1] * n)["status"] == "too few"
        assert "status" not in grading.readiness(t, [["x"]], {"x": {"sheet": "s"}})


def test_sheet_draws_keep_members_together() -> None:
    # Each sheet contains both extremes. Drawing rows independently would give a nonzero width.
    sheets = ["a", "a", "b", "b"]
    for median in (False, True):
        assert stats.interval(sheets, [0.0, 1.0, 0.0, 1.0], median)["ci95"] == [0.5, 0.5]
    result = stats.interval(["a", "b", "b"], [0.0, 1.0, 1.0])
    assert result["estimate"] == pytest.approx(2 / 3)
    assert result["ci95"] == [0.0, 1.0]


@pytest.mark.parametrize("t", [2, 3])
def test_estimate_survives_no_verdict(t: int, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(scoring, "control", lambda *args: {"pass": True})
    group = ["a", "b", "c"] if t == 2 else ["a", "b"]
    rows = {
        k: dict(unclear=False, recognised=False, join=False, left=1, right=2 + w, height=60)
        for k, w in zip(group, [30, 20, 80], strict=False)
    }
    plan: Row = dict(
        test=t, groups=[group], sheet={"a": "one"}, controls=[], copies={}, known=dict.fromkeys(group, False)
    )
    r = scoring.evaluate(plan, rows)
    assert r["status"] == "too few" and "p" not in r
    assert r["share"]["ci95"] == [1.0, 1.0]
    assert r["median_difference"]["estimate"] == pytest.approx((40 if t == 2 else 10) / 60)
    if t == 2:
        assert r["case_minus_close"]["estimate"] == pytest.approx(10 / 60)
        assert r["case_minus_spaced"]["estimate"] == pytest.approx(-50 / 60)
    rows["a"]["unclear"] = True
    assert scoring.evaluate(plan, rows)["share"]["estimate"] is None


def test_stress_applies_live_rule() -> None:
    for t in (2, 3):
        report = build.read(build.OUT / "design.json")[str(t)]
        stress = report["stress"]
        assert 0 < stress["detected_and_finished"] <= stress["finished"] <= stats.TRIALS
        assert stress["finished"] <= stress["power_pass"]
        sizes = tuple(sorted(Counter(report["by_sheet"]).values()))
        assert stats.power(t, sizes)["stress"] == stress


def test_simulated_tail_equals_exact() -> None:
    d = np.random.default_rng(1).integers(-9, 10, size=(250, 25))
    for two in (False, True):
        assert stats.reject(d, two).tolist() == [stats.tail(x.tolist(), two) <= 0.01 for x in d]
