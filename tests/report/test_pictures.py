"""The credited cut-outs of Route D1, shown from the stored records. The real files are copied and then damaged."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from arena.judge import records
from arena.report import page
from tests.report.test_report import HEBREW, copy, part_of, take

D1 = Path(__file__).resolve().parents[2] / "results" / "d1"


@pytest.fixture
def d1(tmp_path: Path) -> Path:
    """Route D1 with its records, in a project that holds one cell too."""
    copy(tmp_path, HEBREW)
    to = tmp_path / "results" / "d1"
    to.mkdir()
    for at in (*D1.glob("*.json"), *D1.glob("*.reply.txt"), D1 / "calls.jsonl"):
        shutil.copy(at, to)
    return to


def faults(d1: Path) -> str:
    return "; ".join(x for x in take(d1.parents[1]).faults if x.startswith("d1"))


def calls(d1: Path, run: str, change: dict[str, Any] | None) -> None:
    """Change the records of one call, or drop them."""
    rows = [json.loads(x) for x in (d1 / "calls.jsonl").read_text(encoding="utf-8").splitlines()]
    assert any(x["run_id"] == run for x in rows)
    kept = [x | change if x["run_id"] == run and change else x for x in rows if change or x["run_id"] != run]
    (d1 / "calls.jsonl").write_text("".join(json.dumps(x) + "\n" for x in kept), encoding="utf-8")


SHARED = "e083f55bb319"  # a credited crop of round 2, with paint from a call about another crop of its photo
FAILED = {"outcome": "audit-failed", "audit": {"passed": False, "reasons": ["x"]}}


@pytest.mark.parametrize("change", [FAILED, None])
@pytest.mark.parametrize(
    "run", ["fable-mask-1-04", "boxes-pharma-by4-02", "boxes-zodiac-by4-01", "repaint-06", "repaint-07", "repaint-01"]
)
def test_a_credited_crop_needs_every_call_behind_it(d1: Path, run: str, change: dict[str, Any] | None) -> None:
    """Without fable-mask-1-04 the checker found 7 of 10 planted glyphs, under the 8 that it needs.

    repaint-07 was asked about other crops. A box that it gave stands in the credited crop e083f55bb319 of that photo.
    """
    calls(d1, run, change)
    if run == "repaint-01":  # no credited crop holds a pixel that it painted
        assert faults(d1) == ""
    else:
        assert run in faults(d1) and "credited" in faults(d1)
    if run == "repaint-07":
        assert "1 of 116 credited crops" in faults(d1) and SHARED in faults(d1)


def test_a_failed_call_that_nothing_uses_is_no_fault(d1: Path) -> None:
    rows = take(d1.parents[1]).calls
    lost = {x["run_id"] for r, x in rows if r == "d1" and x["outcome"] == "audit-failed"}
    assert len(lost) == 15 and faults(d1) == ""


def test_a_changed_reply_or_read_list_is_a_fault(d1: Path) -> None:
    reply = d1 / "fable-mask-1-05.mask-check.1.reply.txt"
    good = reply.read_bytes()
    reply.write_bytes(good.replace(b"true", b"false"))
    assert "fable-mask-1-05" in faults(d1)
    reply.write_bytes(good)
    (d1 / "fable-reads.json").write_text("{}", encoding="utf-8")
    assert "credited" in faults(d1)


def row_of(d1: Path, run: str) -> dict[str, Any]:
    rows = [json.loads(x) for x in (d1 / "calls.jsonl").read_text(encoding="utf-8").splitlines()]
    return next(x for x in rows if x["run_id"] == run and x["outcome"] == "ok")


def test_a_read_record_counts_only_for_the_call_that_it_names(d1: Path) -> None:
    """Both calls opened files with the same 20 names, and no picture of one is a picture of the other."""
    one, other = row_of(d1, "fable-mask-1-04"), row_of(d1, "fable-mask-1-06")
    assert len(set(one["input_sha256"]) & set(other["input_sha256"])) == 20
    assert not set(one["input_sha256"].values()) & set(other["input_sha256"].values())
    calls(d1, "fable-mask-1-04", {"transcript_sha256": other["transcript_sha256"]})
    fault = faults(d1)
    assert "fable-reads.json has no record of the pictures that fable-mask-1-04 opened" in fault
    assert "credited crops do not follow" in fault


def test_a_reply_counts_only_for_the_call_that_it_names(d1: Path) -> None:
    """The reply of another call about as many sheets, with its own good hash."""
    other = row_of(d1, "fable-mask-1-06")
    calls(d1, "fable-mask-1-05", {k: other[k] for k in ("reply", "reply_sha256")})
    assert "fable-mask-1-05" in faults(d1)


@pytest.mark.parametrize("damage", ["other reply", "folder"])
def test_an_unused_reply_rejected_in_replay_keeps_its_recorded_pass(d1: Path, damage: str) -> None:
    root = d1.parents[1]
    before = part_of(page.build(root, take(root)), "audits")
    if damage == "other reply":
        other = row_of(d1, "repaint-07")
        calls(d1, "repaint-01", {k: other[k] for k in ("reply", "reply_sha256")})
    else:
        reply = d1 / row_of(d1, "repaint-01")["reply"]
        reply.unlink()
        reply.mkdir()
    got = take(root)
    assert not got.faults and got.crops and sum(got.crops.kinds.values()) == 116
    after = part_of(page.build(root, got), "audits")
    assert after.startswith(before) and "repaint-01" not in before
    assert "replay rejected" in after and "repaint-01" in after


@pytest.mark.parametrize("lost", [None, "repaint-01"])
def test_the_totals_of_the_review_are_compared_also_when_another_call_is_lost(d1: Path, lost: str | None) -> None:
    """repaint-01 may fail, because nothing credited uses it. The review of another crop is still checked."""
    if lost:
        calls(d1, lost, FAILED)
    got = take(d1.parents[1]).crops
    assert faults(d1) == "" and got is not None and (got.looked_at, got.left_out) == (163, 47)
    change(d1 / "visual_exclusions.json", lambda x: x["crops"].pop("02f8e329a0b2"))
    assert "visual_exclusions.json" in faults(d1) and "02f8e329a0b2" in faults(d1)


def test_a_credited_crop_beside_a_lost_call_cannot_vanish(d1: Path) -> None:
    """The lost call painted other crops of the same photo. This crop does not need it, so it is still compared."""
    calls(d1, "repaint-01", FAILED)
    photo = {x["id"]: x["photo"] for x in records.read(d1 / "crop_map.json")["crops"]}
    touched = {photo[i] for i in records.read(d1 / "repaint-plan.json")["repaint-01"]}
    gone = next(i for i in records.read(d1 / "usable_crops.json")["usable"] if photo[i] in touched)

    def remove(data: dict[str, Any]) -> None:
        data["usable_by_kind"][data["usable"].pop(gone)["kind"]] -= 1

    change(d1 / "usable_crops.json", remove)
    change(d1 / "visual_exclusions.json", lambda x: x["crops"].pop(gone))
    assert gone in faults(d1)


@pytest.mark.parametrize("name", ["../x", "//host/share/x", "NUL"])
def test_a_record_cannot_name_a_file_outside_the_route(d1: Path, name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    calls(d1, "fable-mask-1-04", {"reply": name})
    real = Path.read_bytes

    def guarded(at: Path) -> bytes:
        assert at.name != Path(name).name, f"{at} was opened"
        return real(at)

    monkeypatch.setattr(Path, "read_bytes", guarded)
    assert "fable-mask-1-04" in faults(d1)


def change(at: Path, do: Any) -> None:
    data = records.read(at)
    do(data)
    at.write_text(json.dumps(data), encoding="utf-8")


def swap(data: dict[str, Any]) -> None:
    n = data["usable_by_kind"]
    n["plant_part"], n["figure"] = n["figure"], n["plant_part"]


def test_the_kinds_are_counted_from_the_crops_and_the_summary_is_a_cross_check(d1: Path) -> None:
    got = take(d1.parents[1]).crops
    assert got is not None and (got.looked_at, got.left_out) == (163, 47)
    assert got.kinds == {"plant_part": 23, "figure": 66, "plant": 27}
    change(d1 / "usable_crops.json", swap)
    assert "usable_by_kind" in faults(d1)


def test_the_kept_crops_are_the_credited_ones(d1: Path) -> None:
    """One kept and one left out change places, so every total stays the same."""

    def trade(data: dict[str, Any]) -> None:
        crops = data["crops"]
        a = next(i for i, x in crops.items() if x["decision"] == "keep")
        b = next(i for i, x in crops.items() if x["decision"] == "exclude")
        crops[a]["decision"], crops[b]["decision"] = "exclude", "keep"

    change(d1 / "visual_exclusions.json", trade)
    assert "visual_exclusions.json" in faults(d1)


def test_a_crop_cannot_change_its_kind_or_picture(d1: Path) -> None:
    def other(field: str, value: str) -> Any:
        return lambda data: next(iter(data["usable"].values())).update({field: value})

    good = (d1 / "usable_crops.json").read_bytes()
    for field, value in (("kind", "jar"), ("sha256", "0" * 64)):
        change(d1 / "usable_crops.json", other(field, value))
        assert "credited" in faults(d1), field
        (d1 / "usable_crops.json").write_bytes(good)


def test_lost_files_of_the_route_are_a_fault(d1: Path) -> None:
    (d1 / "mask-1-plan.json").unlink()
    assert "cannot be checked" in faults(d1)


@pytest.mark.parametrize("run", ["boxes-zodiac-by4-01", "boxes-zodiac-by4-02", "boxes-zodiac-by4-03"])
def test_a_photo_that_two_calls_saw_needs_both(d1: Path, run: str) -> None:
    """Two photos have panels in two calls, so the crops of both photos fall with either call."""
    photos = {p[0] for p in records.read(d1 / "plan-all.json")[run]["panels"]}
    where = {x["id"]: x["photo"] for n in ("", "-2") for x in records.read(d1 / f"crop_map{n}.json")["crops"]}
    count = sum(where[i] in photos for i in records.read(d1 / "usable_crops.json")["usable"])
    calls(d1, run, FAILED)
    assert count and f"{count} of 116 credited crops" in faults(d1)


@pytest.mark.parametrize("first", [True, False])
def test_every_call_that_painted_a_credited_crop_again_counts(d1: Path, first: bool) -> None:
    """A second call of the same crop, without a record, stands before or after the good one in the plan."""
    plan = records.read(d1 / "repaint-plan.json")
    more = {"repaint-x": plan["repaint-06"]}
    (d1 / "repaint-plan.json").write_text(json.dumps(more | plan if first else plan | more), encoding="utf-8")
    assert "repaint-x" in faults(d1) and "credited" in faults(d1)


@pytest.mark.parametrize("plan, count", [("plan-all.json", 116), ("repaint-plan.json", 7)])
def test_a_credited_crop_that_no_plan_names_is_a_fault(d1: Path, plan: str, count: int) -> None:
    """Without its entry nothing says which call made the crop, so nothing can show that the call passed."""
    (d1 / plan).write_text("{}", encoding="utf-8")
    fault = faults(d1)
    assert f"{count} of 116 credited crops" in fault and f"a call that {plan} does not name" in fault


def crop(data: dict[str, Any], ident: str) -> dict[str, Any]:
    return next(x for x in data["crops"] if x["id"] == ident)


def test_the_hash_of_round_one_does_not_count_in_round_two(d1: Path) -> None:
    """The crop was painted again, and the plan of round 2 says that the old picture was judged there."""
    old, new = (crop(records.read(d1 / f"crop_map{n}.json"), SHARED)["sha256"] for n in ("", "-2"))
    assert old != new

    def put_back(data: dict[str, Any]) -> None:
        place = next(x for x in data["places"] if x["id"] == SHARED)
        assert place["crop_sha256"] == new
        place["crop_sha256"] = old

    change(d1 / "mask-2-plan.json", put_back)
    assert "1 of 116 credited crops" in faults(d1) and SHARED in faults(d1)


def credited_in_round_one() -> str:
    again = {x["id"] for x in records.read(D1 / "crop_map-2.json")["crops"]}
    return next(i for i in records.read(D1 / "usable_crops.json")["usable"] if i not in again)


def planted_moves(data: dict[str, Any]) -> None:
    """A planted glyph and a real crop of one kind change their places, so a hit counts for the other one."""
    a = next(x for x in data["places"] if x["planted"])
    b = next(x for x in data["places"] if not x["planted"] and x["kind"] == a["kind"])
    for k in ("folder", "sheet", "cell"):
        a[k], b[k] = b[k], a[k]


def other_base(data: dict[str, Any]) -> None:
    """The glyphs of round 2 stand on a crop that has writing of its own, so a hit there shows nothing."""
    written = next(x["id"] for x in data["places"] if not x["planted"])
    next(x for x in data["places"] if x["planted"])["base"] = written


ROUND_ONE = credited_in_round_one()
DAMAGE: dict[str, tuple[str, Any, str]] = {
    "the same drawing is on another photo": (
        "twice.json",
        lambda x: x["crops"][ROUND_ONE].update(best=x["crops"][ROUND_ONE]["control"]),
        "credited",
    ),
    "not compared with other photos": ("twice.json", lambda x: x["crops"].pop(ROUND_ONE), "credited"),
    "compared under another limit": ("twice.json", lambda x: x.update(limit=0.99), "twice.json"),
    "another place in the photo": ("crop_map.json", lambda x: crop(x, ROUND_ONE)["pixels"].reverse(), "crop_map.json"),
    "more is hidden": ("crop_map.json", lambda x: crop(x, ROUND_ONE).update(masked_share=0.61), "crop_map.json"),
    "another photo": ("crop_map.json", lambda x: crop(x, ROUND_ONE).update(photo="002_Front-cover"), "crop_map.json"),
    "more is hidden in round 2": (
        "crop_map-2.json",
        lambda x: crop(x, SHARED).update(masked_share=0.1),
        "crop_map-2.json",
    ),
    "a writing box is gone": (
        "boxes.json",
        lambda x: next(v for v in x.values() if v["writing"])["writing"].pop(),
        "boxes.json",
    ),
    "a box of round 2 is gone": ("boxes-2.json", lambda x: next(v for v in x.values() if v).pop(), "boxes-2.json"),
    "the planted glyphs moved": ("mask-1-plan.json", planted_moves, "mask-1-plan.json"),
    "glyphs on a crop with writing": ("mask-2-plan.json", other_base, "mask-2-plan.json"),
    "other calibration cards": ("calibration-b-plan.json", lambda x: x["trials"].pop(), "visual_exclusions.json"),
    "a part of a calibration drawing": (
        "visual_exclusions.json",
        lambda x: x["crops"][ROUND_ONE].update(practice={"a": 1}),
        "visual_exclusions.json",
    ),
    "a second subject": (
        "visual_exclusions.json",
        lambda x: x["crops"][ROUND_ONE].update(second_subject=True),
        "visual_exclusions.json",
    ),
    "a review without a reason": (
        "visual_exclusions.json",
        lambda x: x["crops"][ROUND_ONE].update(reason=" "),
        "visual_exclusions.json",
    ),
    "a review at another size": (
        "visual_exclusions.json",
        lambda x: x.update(cell_pixels=600),
        "visual_exclusions.json",
    ),
    "another count of planted glyphs": (
        "usable_crops.json",
        lambda x: x["rounds"]["1"].update(planted_found=8),
        "usable_crops.json",
    ),
    "another reason for a dropped crop": (
        "usable_crops.json",
        lambda x: x["dropped"].update({next(iter(x["dropped"])): ["x"]}),
        "usable_crops.json",
    ),
    "a part of a photo was not seen": (
        "plan-all.json",
        lambda x: x["boxes-pharma-by4-01"]["panels"][1].__setitem__(2, 0.39),
        "plan-all.json",
    ),
}


@pytest.mark.parametrize("lost", [None, "repaint-01"])
@pytest.mark.parametrize("name", DAMAGE)
def test_every_rule_of_the_route_is_applied_again(d1: Path, name: str, lost: str | None) -> None:
    """Also when a call is lost that nothing credited uses: it may not switch off a check of something else."""
    at, do, word = DAMAGE[name]
    change(d1 / at, do)
    if lost:
        calls(d1, lost, FAILED)
    assert word in faults(d1)


@pytest.mark.parametrize(
    "run, field, value",
    [
        ("boxes-pharma-by4-02", "brief_sha256", "0" * 64),
        ("repaint-06", "brief_sha256", "0" * 64),
        ("fable-mask-1-04", "brief_sha256", "0" * 64),
        ("boxes-pharma-by4-02", "role", "spaces"),
        ("fable-mask-1-04", "model", "gpt-6.3-astra"),
    ],
)
def test_a_call_with_another_question_or_model_gives_no_evidence(d1: Path, run: str, field: str, value: str) -> None:
    """The checker of the masks has to be another model than the one that drew the boxes."""
    calls(d1, run, {field: value})
    assert run in faults(d1) and "credited" in faults(d1)
