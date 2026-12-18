"""Regression cases for Review 3. The expected widths here predate the new packet generator."""

from pathlib import Path

import pytest

from routes.v import build, grading, scoring, stats
from routes.v.design import Row
from routes.v.tests.test_pipeline import example


def reply(width: int, height: int = 60) -> Row:
    return dict(left=100, right=101 + width, height=height, join=False, unclear=False, recognised=False)


@pytest.mark.parametrize(("delta", "passes"), [(-1, False), (0, False), (1, True)])
def test_strict_gap_error_at_pilot_heights(delta: int, passes: bool) -> None:
    targets = [1, 29 / 28, 1.25, 38 / 28, 1.5, 1]
    widths = [54 + delta, 62, 63, 81, 168, 120]
    pairs: list[list[object]] = [[f"a{i}", f"b{i}", 0, y] for i, y in enumerate(targets)]
    rows = {f"a{i}": reply(0) for i in range(6)}
    rows.update({f"b{i}": reply(w, 60 if i < 4 else 96) for i, w in enumerate(widths)})
    error = scoring.control(0, pairs, rows)["by_level"][1]
    assert (error < 0.15) is passes
    if not delta:
        assert error == 0.15


@pytest.mark.parametrize(("delta", "passes"), [(-1, False), (0, True), (1, True)])
def test_inclusive_separation_on_46_triples(delta: int, passes: bool) -> None:
    loc = build.read(build.OUT / "locations-2.json")
    groups = loc["groups"]
    assert len(groups) == 46
    controls = [[f"a{i}", f"b{i}", 0.25, 1.25] for i in range(len(loc["controls"]))]
    sheets = {k: loc["sites"][k]["sheet"] for g in groups for k in g}
    plan = dict(test=2, groups=groups, controls=controls, copies={}, sheet=sheets, known=dict.fromkeys(sheets, False))
    rows = {k: reply(w) for g in groups for k, w in zip(g, (23, 23, 44 + delta), strict=True)}
    for a, b, _, _ in controls:
        rows[str(a)], rows[str(b)] = reply(15), reply(75)
    result = scoring.evaluate(plan, rows)
    assert result["reference_wider"] == 46
    assert (result["status"] == "found") is passes
    if not delta:
        assert result["median_separation"] == 0.35


def test_repeat_at_exact_tolerance() -> None:
    rows = {"a": reply(32), "b": reply(23)}
    assert scoring.repeat_summary(["b"], {"a": "b"}, rows)["disagreed"] == 1


def test_grade_transport_loss_and_abstentions() -> None:
    pairs: list[list[object]] = [[f"a{i}", f"b{i}", 0.25, 1.25] for i in range(60)]
    rows = {str(k): reply(width) for a, b, *_ in pairs for k, width in ((a, 15), (b, 75))}
    for i in range(38):
        rows[f"a{i}"].update(lost=True, unclear=True)
    assert scoring.control(2, pairs, rows)["pass"]
    for i in range(38, 41):
        rows[f"b{i}"]["unclear"] = True
    check = scoring.control(2, pairs, rows)
    assert not check["pass"] and not check["missing"] and check["returned"] == 22
    rows["b38"]["lost"] = True
    plan = dict(test=2, groups=[["case", "close", "wide"]], controls=pairs, copies={})
    rows.update(case=reply(12), close=reply(16), wide=reply(74))
    result = scoring.evaluate(plan, rows)
    assert result["control"]["technical_loss"] == 39
    assert result["sentence"] == stats.MISSING


def test_cumulative_case_loss_across_all_stages(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _, loc, detections = example(tmp_path, monkeypatch)
    loc["groups"] = loc["groups"][:46]
    for case, _, _ in loc["groups"][:2]:
        detections[case]["unclear"] = True
    for case, _, _ in loc["groups"][2:4]:
        detections[case]["body"] = 80
    plan = grading.plan(None, loc, detections)
    assert len(plan["groups"]) == 42
    rows = {k: reply(w) for g in plan["groups"] for k, w in zip(g, (15, 15, 75), strict=True)}
    for a, b, x, y in plan["controls"]:
        rows[a], rows[b] = reply(round(60 * x)), reply(round(60 * y))
    for alias, original in plan["copies"].items():
        rows[alias] = dict(rows[original])
    for case, _, _ in plan["groups"][:2]:
        rows[case]["unclear"] = True
    result = scoring.evaluate(plan, rows)
    assert result["unequal_loss"] and result["sentence"].endswith(stats.LOSS)
    for stage, n in (("location", 46), ("cutting", 44), ("grading", 42)):
        loss = result["loss_by_stage"][stage]
        assert loss["n"] == n and not loss["unequal"]
        assert loss["difference"] == 2 / n
        assert loss["attributable"] == [2, 0, 0] and loss["partner_only"] == [0, 2, 2]
    total = result["cumulative_loss"]
    assert total["n"] == 46 and total["difference"] == 6 / 46
    assert total["attributable"] == [6, 0, 0] and total["partner_only"] == [0, 6, 6]
    assert total["rates"] == [6 / 46, 0, 0] and total["unequal"]


def test_shared_loss_is_not_twice_a_partner_loss() -> None:
    groups = [[f"case{i}", f"close{i}", f"spaced{i}"] for i in range(20)]
    plan = dict(test=2, groups=groups, controls=[], copies={})
    rows = {k: reply(15) for g in groups for k in g}
    rows["case0"].update(unclear=True, lost=True)
    rows["close0"]["unclear"] = True
    result = scoring.evaluate(plan, rows)
    loss = result["cumulative_loss"]
    assert loss["partner_only"] == [0, 0, 1] and loss["attributable"] == [1, 1, 0]
    assert loss["difference"] == 0.05
    assert not result["unequal_loss"]
