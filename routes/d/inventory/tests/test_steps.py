"""The whole chain after the boxes, on photos made of random colour. No real photo and no model."""
from __future__ import annotations

import json
import shutil
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from PIL import Image

from arena.audit import audit
from arena.core.files import sha256
from arena.core.ivtff import Page
from routes.d.inventory import crops, identity, mask, reads, steps, twice
from routes.d.inventory.calls import stored_reply
from routes.d.inventory.photos import Photo

PHOTOS = 15


def point_to(out: Path, patch: pytest.MonkeyPatch) -> None:
    for name, value in (("OUT", out), ("CROPS", out / "crops"), ("FABLE", out / "fable"),
                        ("FABLE_B", out / "fable-b"), ("MASKS", out / "fable-masks")):
        patch.setattr(steps, name, value)
    patch.setattr(steps, "sheets", lambda _: {f"page{n}": "A1" for n in range(PHOTOS)})
    patch.setattr(steps, "text_pages", lambda: [Page(f"page{n}", {"I": "H"}, []) for n in range(PHOTOS)])
    patch.setattr(steps, "select", lambda _: [Photo(f"photo{n}", (f"page{n}",), True, "herbal") for n in range(PHOTOS)])


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Fifteen photos, each with two drawings of each kind and labels, taken through crops, trials and sheets."""
    rng = np.random.default_rng(3)
    tmp_path = tmp_path_factory.mktemp("built")
    out = tmp_path / "out"
    found: dict[str, Any] = {}
    for n in range(PHOTOS):
        small = rng.integers(120, 255, (30, 24, 3), dtype=np.uint8)
        Image.fromarray(small).resize((960, 1200)).save(tmp_path / f"photo{n}.jpg")
        found[f"photo{n}"] = {
            "drawings": [{"kind": k, "box": [0.05 + 0.5 * side, 0.02 + 0.32 * row, 0.45 + 0.5 * side, 0.3 + 0.32 * row]}
                         for row, k in enumerate(("plant_part", "plant", "figure")) for side in (0, 1)],
            "writing": [{"kind": "label", "box": [0.1, 0.5, 0.25, 0.52]}]}
        with Image.open(tmp_path / f"photo{n}.jpg") as im:
            ink = np.asarray(im).copy()
        ink[606:618, 100:140] = 10
        Image.fromarray(ink).save(tmp_path / f"photo{n}.jpg")
    out.mkdir()
    (out / "boxes.json").write_text(json.dumps(found))
    with pytest.MonkeyPatch.context() as patch:
        point_to(out, patch)
        crops.make(out, tmp_path, out / "crops")
        steps.build_calibration(tmp_path)
        steps.build_mask_check(tmp_path)
        steps.write_prompts()
        steps.build_calibration_b(tmp_path)
    return out


def review_fixture() -> None:
    """An all-clear visual review of the synthetic crops, including any repainted pictures."""
    rows = steps.load("crop_map.json")["crops"]
    if (steps.OUT / "crop_map-2.json").exists():
        rows.extend(steps.load("crop_map-2.json")["crops"])
    steps.save("visual_exclusions.json", {
        "cell_pixels": 480, "calibration_plan_sha256": {p: sha256(steps.OUT / p) for p in steps.PLAN.values()},
        "crops": {r["id"]: {"sha256": r["sha256"], "decision": "keep", "reason": "Synthetic single subject.",
                            "second_subject": False, "practice": {}, "cells_checked": []} for r in rows}})


@pytest.fixture
def chain(built: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A fresh copy of the built folder for each test."""
    out = tmp_path / "out"
    shutil.copytree(built, out)
    point_to(out, monkeypatch)
    review_fixture()
    steps.save("twice.json", {"crops": {r["id"]: {"control": 0.9, "best": 0.2}
                                        for r in steps.load("crop_map.json")["crops"]}})
    return out


def test_input_folders_hold_only_pictures_and_no_truth(chain: Path) -> None:
    folders = [p for place in ("fable", "fable-b", "fable-masks") for p in (chain / place).iterdir() if p.is_dir()]
    names = {f.name for p in folders for f in p.iterdir()}
    assert all(n.endswith(".png") and n.startswith(("image_", "sheet_")) for n in names)
    prompts = " ".join(t["prompt"] for t in steps.fable_tasks().values())
    plan, places = steps.load("calibration-b-plan.json")["trials"], steps.load(steps.MASK_PLAN[1])["places"]
    ids = {i for t in plan for i in t["candidates"]} | {p["id"] for p in places}
    assert not any(i in prompts for i in ids) and "photo1" not in prompts and "planted" not in prompts


def test_mask_sheets_hold_every_crop_and_ten_planted(chain: Path) -> None:
    places = steps.load(steps.MASK_PLAN[1])["places"]
    assert sum(p["planted"] for p in places) == 10 and len(places) == 6 * PHOTOS + 10


def claude(path: Path, files: list[Path], reply: str, in_repl: bool = False,
           code: str = "await Promise.all(files.map(f => Read({file_path: f})))", failed: Sequence[Path] = (),
           omitted: Sequence[Path] = ()) -> Path:
    """A finished Claude transcript that reads the files, directly or inside one REPL script, and answers."""
    rows: list[dict[str, Any]] = []

    def row(kind: str, content: Any, virtual: bool = False, **more: Any) -> None:
        n = len(rows)
        rows.append({"type": kind, "uuid": str(n), "parentUuid": str(n - 1) if n else None, "cwd": "C:/x",
                     **({"isVirtual": True} if virtual else {}), "message": {"role": kind, "content": content, **more}})

    def call(name: str, ident: str, given: dict[str, Any], virtual: bool = False) -> None:
        row("assistant", [{"type": "tool_use", "id": ident, "name": name, "input": given}], virtual,
            model="claude-fable-5-2", stop_reason="tool_use")
    row("user", "do it")
    if in_repl:
        call("REPL", "repl", {"code": code})
    pixel = {"type": "image", "source": {"type": "base64", "media_type": "image/png",
             "data": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="}}
    for n, f in enumerate(files):
        call("Read", f"r{n}", {"file_path": str(f)}, in_repl)
        content = [{"type": "text", "text": "Image omitted"}] if f in omitted else [pixel]
        row("user", [{"type": "tool_result", "tool_use_id": f"r{n}", "content": content, "is_error": f in failed}],
            in_repl)
    if in_repl:
        row("user", [{"type": "tool_result", "tool_use_id": "repl", "content": "done"}])
    row("assistant", [{"type": "text", "text": reply}], model="claude-fable-5-2", stop_reason="end_turn")
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return path


START = "2026-12-17T01:00:00+00:00"


def pictures(folder: Path) -> list[Path]:
    return sorted(folder.glob("*.png"))


def answers(chain: Path, planted: bool) -> dict[str, str]:
    """Right answers to all mask sheets."""
    out: dict[str, dict[int, list[dict[str, Any]]]] = {}
    for p in steps.load(steps.MASK_PLAN[1])["places"]:
        row = out.setdefault(p["folder"], {}).setdefault(p["sheet"], [])
        row.append({"cell": p["cell"], "writing": p["planted"] and planted})
    return {f: json.dumps({"sheets": [{"sheet": n, "cells": sorted(c, key=lambda x: int(x["cell"]))}
                                      for n, c in sorted(s.items())], "complete": True}) for f, s in out.items()}


@pytest.mark.parametrize("in_repl", [False, True])
def test_fable_answers_are_audited_recorded_and_scored(chain: Path, tmp_path: Path, in_repl: bool) -> None:
    for folder, reply in answers(chain, planted=True).items():
        path = claude(tmp_path / "t.jsonl", pictures(chain / "fable-masks" / folder), reply, in_repl)
        o = steps.take_in(f"fable-{folder}", path, START, 1)
        assert o.record.outcome == "ok" and o.record.model == "claude-fable-5-2", o.record.faults
    got = steps.score_mask_check()
    assert got["checker_trusted"] and len(got["usable"]) == 6 * PHOTOS
    for copy in chain.glob("*.claude.jsonl"):   # a clean clone has the list of reads, not the transcripts
        copy.unlink()
    assert steps.score_mask_check() == got


def test_a_sheet_that_was_not_opened_gives_no_usable_crop(chain: Path, tmp_path: Path) -> None:
    for folder, reply in answers(chain, planted=True).items():
        path = claude(tmp_path / "t.jsonl", pictures(chain / "fable-masks" / folder)[:1], reply)
        assert steps.take_in(f"fable-{folder}", path, START, 1).record.outcome == "ok"
    places = steps.load(steps.MASK_PLAN[1])["places"]
    unread = {p["id"] for p in places if p["sheet"] > 1 and not p["planted"]}
    got = steps.score_mask_check()
    assert unread and unread == set(got["dropped_no_answer"]) and not unread & set(got["usable"])


def test_usable_list_holds_only_cleared_crops_outside_the_calibration(built: Path, chain: Path, tmp_path: Path,
                                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    for folder, reply in answers(chain, planted=True).items():
        path = claude(tmp_path / "t.jsonl", pictures(chain / "fable-masks" / folder), reply)
        steps.take_in(f"fable-{folder}", path, START, 1)
    rows = steps.load("crop_map.json")
    spare = [r["id"] for r in rows["crops"]][:3]
    monkeypatch.setattr(steps, "objects", lambda _: {r["id"] for r in rows["crops"]} - set(spare))
    rows["crops"][0]["masked_share"] = 0.61
    rows["crops"][1]["sha256"] = "0" * 64
    steps.save("crop_map.json", rows)
    steps.write_usable(built.parent)
    got = steps.load("usable_crops.json")
    assert set(got["usable"]) == {spare[2]} and got["dropped"][spare[0]] == ["hidden by more than 60%"]
    assert got["dropped"][spare[1]] == ["the crop is not the one that was checked"]
    assert len(got["usable"]) + len(got["dropped"]) == 6 * PHOTOS
    assert got["checker"] == ["claude-fable-5-2"] and got["rounds"]["1"]["planted_found"] == 10
    assert got["never_cleared"] == ["root", "leaf", "flower", "jar"]
    source = steps.load("usable_map.json")
    assert set(source["crops"]) == set(got["usable"]) and "never" in source["warning"]
    assert "photo" not in json.dumps(got["usable"]) and "page" not in json.dumps(got["usable"])


def test_without_a_mask_check_nothing_is_usable(built: Path, chain: Path) -> None:
    (chain / "calls.jsonl").write_text("")
    steps.write_usable(built.parent)
    got = steps.load("usable_crops.json")
    assert got["usable"] == {} and len(got["dropped"]) == 6 * PHOTOS and not got["rounds"]["1"]["checker_trusted"]


def test_an_answer_after_a_look_outside_the_folder_is_not_used(chain: Path, tmp_path: Path) -> None:
    folder, reply = next(iter(answers(chain, planted=True).items()))
    path = claude(tmp_path / "t.jsonl", [*pictures(chain / "fable-masks" / folder), chain / "crop_map.json"], reply)
    assert steps.take_in(f"fable-{folder}", path, START, 1).record.outcome == "audit-failed"
    assert folder not in {p["folder"] for p in steps.load(steps.MASK_PLAN[1])["places"]
                          if p["id"] in steps.score_mask_check()["usable"]}


def test_calibration_is_scored_from_stored_replies_only(chain: Path, tmp_path: Path) -> None:
    which, place = "b", "fable-b"
    trials = steps.load(steps.PLAN[which])["trials"]
    for k, (name, n) in enumerate(steps.calibration_calls(which)):
        reply = json.dumps({"trials": [{"image": i + 1, "match": trials[10 * k + i]["match"]} for i in range(n)],
                            "complete": True})
        files = pictures(chain / place / name)[1 if k == 5 else 0:]       # one image of the last call is not opened
        steps.take_in(f"fable-{name}", claude(tmp_path / "t.jsonl", files, reply), START, 1)
    got = steps.score_calibration("fable-", which)
    assert got["precision"] == 1 and got["trials"] == 60 and got["no_answer"] == 1 and not got["qualified"]
    missing = steps.score_calibration("", which)
    assert not missing["qualified"] and len(missing["missing_calls"]) == 6


def test_only_set_b_decides_who_qualifies(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(steps, "score_calibration", lambda _="", which="a": {"qualified": which == "a"})
    assert steps.score_both()["qualified"] is False


def test_set_b_shows_nothing_that_set_a_did_not_show(chain: Path) -> None:
    assert steps.objects("b") <= steps.objects("a")


def test_decoy_colour_is_the_colour_of_the_mask() -> None:
    photo = np.random.default_rng(1).integers(100, 250, (400, 300, 3), dtype=np.uint8)
    box = [0.2, 0.2, 0.5, 0.3]
    masked, painted = mask.mask_writing(photo, [box])
    (colour,) = steps.patch_colours(photo, [box], [50, 50, 200, 200])
    assert (masked[painted] == colour).all()


def test_the_wording_of_the_prompts_passes_the_audit(chain: Path, tmp_path: Path) -> None:
    """The prompt asks for calls with full paths in scripts of five lines. Such a transcript must pass as it is."""
    for run, task in steps.fable_tasks().items():
        paths = [x for x in task["prompt"].splitlines() if x.endswith(".png") and "/" in x]
        files = pictures(Path(task["folder"]))
        assert paths == [f.as_posix() for f in files]
        code = "\n".join(f'await Read({{file_path: "{p}"}});' for p in paths)
        path = claude(tmp_path / "t.jsonl", files, "{}", True, code)
        got = audit(path, deny=None, allow=str(Path(task["folder"]).resolve()))
        assert got.passed, (run, got.reasons)


def test_a_mask_round_is_not_drawn_again_over_other_crops(built: Path, chain: Path) -> None:
    rows = steps.load("crop_map.json")
    rows["crops"][0]["sha256"] = "0" * 64
    steps.save("crop_map.json", rows)
    with pytest.raises(ValueError, match="new round"):
        steps.build_mask_check(built.parent)


def test_replay_draws_the_saved_trials_when_the_inventory_has_grown(built: Path, chain: Path) -> None:
    """Codex, finding 1: new trials over old replies."""
    before = {k: steps.load(steps.PLAN[k]) for k in "ab"}
    rows = steps.load("crop_map.json")
    extra = {**next(r for r in rows["crops"] if r["kind"] == "plant"), "id": "000000000000"}
    shutil.copyfile(chain / "crops" / f"{rows['crops'][0]['id']}.png", chain / "crops" / f"{extra['id']}.png")
    rows["crops"].insert(0, extra)
    steps.save("crop_map.json", rows)
    steps.build_calibration(built.parent)
    steps.build_calibration_b(built.parent)
    assert {k: steps.load(steps.PLAN[k]) for k in "ab"} == before


def right_trials(which: str, k: int, n: int) -> str:
    trials = steps.load(steps.PLAN[which])["trials"]
    return json.dumps({"trials": [{"image": i + 1, "match": trials[10 * k + i]["match"]} for i in range(n)],
                       "complete": True})


def test_an_answer_is_dropped_when_its_picture_has_changed(chain: Path, tmp_path: Path) -> None:
    for k, (name, n) in enumerate(steps.calibration_calls("b")):
        path = claude(tmp_path / "t.jsonl", pictures(chain / "fable-b" / name), right_trials("b", k, n))
        steps.take_in(f"fable-{name}", path, START, 1)
    assert steps.score_calibration("fable-", "b")["qualified"]
    plan = steps.load(steps.PLAN["b"])
    plan["pictures"]["calibration-b-2/image_03.png"] = "0" * 64
    steps.save(steps.PLAN["b"], plan)
    got = steps.score_calibration("fable-", "b")
    assert got["no_answer"] == 1 and not got["qualified"]


def test_a_fenced_reply_is_read_again_as_it_was_accepted(chain: Path, tmp_path: Path) -> None:
    name, n = steps.calibration_calls("b")[0]
    fenced = f"```json\n{right_trials('b', 0, n)}\n```"
    path = claude(tmp_path / "t.jsonl", pictures(chain / "fable-b" / name), fenced)
    assert steps.take_in(f"fable-{name}", path, START, 1).record.outcome == "ok"
    data = stored_reply(chain, f"fable-{name}")
    assert data is not None and len(data["trials"]) == n


def check(chain: Path, tmp_path: Path, number: int, flagged: set[str]) -> None:
    """Fable's answers to one round: all planted ones found, and these crops flagged."""
    out: dict[str, dict[int, list[dict[str, Any]]]] = {}
    for p in steps.load(steps.MASK_PLAN[number])["places"]:
        out.setdefault(p["folder"], {}).setdefault(p["sheet"], []).append(
            {"cell": p["cell"], "writing": p["planted"] or p["id"] in flagged})
    for folder, sheets in out.items():
        reply = json.dumps({"sheets": [{"sheet": n, "cells": sorted(c, key=lambda x: int(x["cell"]))}
                                       for n, c in sorted(sheets.items())], "complete": True})
        path = claude(tmp_path / "t.jsonl", pictures(chain / "fable-masks" / folder), reply)
        assert steps.take_in(f"fable-{folder}", path, START, 1).record.outcome == "ok"


def test_second_round_paints_again_and_drops_what_is_flagged_again(built: Path, chain: Path, tmp_path: Path,
                                                                   monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(steps, "objects", lambda _: set())
    first = {r["id"]: r for r in steps.load("crop_map.json")["crops"]}
    flagged = sorted(first)[:5]
    check(chain, tmp_path, 1, set(flagged))
    groups = steps.repaint_groups()
    assert [i for ids in groups.values() for i in ids] == flagged and len(groups) == 2
    box = [0.5, 0.5, 0.7, 0.6]
    answered = stored_reply
    replies = {run: {"crops": [{"crop": k, "writing": [box] if k == 1 else []} for k in range(1, len(ids) + 1)]}
               for run, ids in groups.items()}
    monkeypatch.setattr(steps, "stored_reply", lambda out, run: replies.get(run) or answered(out, run))
    done = steps.paint_again(built.parent)
    assert done["crops"] == 5 and done["with_new_boxes"] == 2 and done["without_usable_reply"] == []
    again = {r["id"]: r for r in steps.load("crop_map-2.json")["crops"]}
    assert again[flagged[0]]["masked_share"] > first[flagged[0]]["masked_share"]
    assert again[flagged[1]]["sha256"] == first[flagged[1]]["sha256"]       # nothing found: the same picture
    steps.build_mask_check(built.parent, 2)
    places = steps.load(steps.MASK_PLAN[2])["places"]
    assert {p["id"] for p in places if not p["planted"]} == set(flagged) and len(places) == 15
    assert not {p["base"] for p in places if p["planted"]} & set(flagged)
    check(chain, tmp_path, 2, {flagged[2]})
    review_fixture()
    steps.write_usable(built.parent)
    got = steps.load("usable_crops.json")
    assert "writing seen" in got["dropped"][flagged[2]] and flagged[2] not in got["usable"]
    assert got["usable"][flagged[0]]["file"] == f"{flagged[0]}-2.png"
    assert got["usable"][flagged[0]]["sha256"] == again[flagged[0]]["sha256"]
    # Round 2 cleared these too, but their pictures are the ones that round 1 flagged.
    same = [i for i in flagged if again[i]["sha256"] == first[i]["sha256"]]
    assert flagged[1] in same and flagged[3] in same
    assert len(got["usable"]) == 6 * PHOTOS - len(set(same) | {flagged[2]})
    assert all("flagged in round 1 and not changed since" in got["dropped"][i] for i in same)


def test_astra_gets_the_crop_at_full_size_and_its_place_in_the_photo(built: Path, chain: Path, tmp_path: Path,
                                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    row = steps.load("crop_map.json")["crops"][0]
    monkeypatch.setattr(steps, "repaint_groups", lambda: {"repaint-01": [row["id"]]})
    (job,) = steps.repaint_jobs(built.parent)
    names = job.fill(tmp_path)
    x0, y0, x1, y1 = row["pixels"]
    with Image.open(tmp_path / names[0]) as crop, Image.open(tmp_path / names[1]) as around:
        assert crop.size == (x1 - x0, y1 - y0) and around.width > crop.width
    assert row["id"] not in job.prompt and row["photo"] not in job.prompt


@pytest.mark.parametrize("in_repl", [False, True])
def test_a_read_that_failed_is_no_read(chain: Path, tmp_path: Path, in_repl: bool) -> None:
    folder, reply = next(iter(answers(chain, planted=True).items()))
    files = pictures(chain / "fable-masks" / folder)
    path = claude(tmp_path / "t.jsonl", files, reply, in_repl, failed=files[:1])
    assert steps.take_in(f"fable-{folder}", path, START, 1).record.outcome == "ok"       # the audit judges paths only
    assert reads.files_read(path, chain / "fable-masks" / folder) == {f.name for f in files[1:]}
    lost = {p["id"] for p in steps.load(steps.MASK_PLAN[1])["places"]
            if p["folder"] == folder and p["sheet"] == 1 and not p["planted"]}
    assert lost <= set(steps.score_mask_check()["dropped_no_answer"])


def test_a_result_without_a_picture_is_no_read(tmp_path: Path) -> None:
    path = claude(tmp_path / "t.jsonl", [tmp_path / "sheet_01.png"], "{}")
    rows = [json.loads(x) for x in path.read_text().splitlines()]
    rows[2]["toolUseResult"] = "Error: no such file"
    path.write_text("\n".join(map(json.dumps, rows)) + "\n")
    assert reads.files_read(path, tmp_path) == set()


def test_successful_text_only_read_without_metadata_leaves_the_sheet_unscored(chain: Path, tmp_path: Path) -> None:
    folder, reply = next(iter(answers(chain, planted=True).items()))
    where = chain / "fable-masks" / folder
    files = pictures(where)
    path = claude(tmp_path / "t.jsonl", files, reply, omitted=files[:1])
    assert steps.take_in(f"fable-{folder}", path, START, 1).record.outcome == "ok"
    assert reads.pictures_shown(path) == len(files) - 1
    assert reads.files_read(path, where) == {p.name for p in files[1:]}
    lost = {p["id"] for p in steps.load(steps.MASK_PLAN[1])["places"]
            if p["folder"] == folder and p["sheet"] == 1 and not p["planted"]}
    assert lost and lost <= set(steps.score_mask_check()["dropped_no_answer"])


@pytest.mark.parametrize("result", ["Image omitted", [], [{"type": "image", "source": {"data": ""}}]])
def test_a_placeholder_without_result_metadata_is_no_read(tmp_path: Path, result: object) -> None:
    path = claude(tmp_path / "t.jsonl", [tmp_path / "sheet_01.png"], "{}")
    rows = [json.loads(x) for x in path.read_text().splitlines()]
    rows[2]["message"]["content"][0]["content"] = result
    path.write_text("\n".join(map(json.dumps, rows)) + "\n")
    assert reads.files_read(path, tmp_path) == set()
    assert reads.pictures_shown(path) == 0


def test_making_the_crops_again_keeps_the_files_of_the_second_round(built: Path, chain: Path) -> None:
    second, stale = chain / "crops" / "0123456789ab-2.png", chain / "crops" / "0123456789ab.png"
    second.write_bytes(b"second")
    stale.write_bytes(b"stale")
    crops.make(chain, built.parent, chain / "crops")
    assert second.exists() and not stale.exists()


def test_committed_crops_exclude_five_old_cases_and_pass_the_same_identity_alike_rule() -> None:
    """Recheck the box rule against the calibration and the other survivors. This cannot detect visible fragments."""
    out = Path(__file__).resolve().parents[4] / "results/d1"
    usable = json.loads((out / "usable_crops.json").read_text())["usable"]
    source = json.loads((out / "usable_map.json").read_text())["crops"]
    rows = {r["id"]: r for r in json.loads((out / "crop_map.json").read_text())["crops"]}
    named = {"8e8ef6514f83", "2980481f65f9", "b025abb9556a", "f63404db17a7", "21455748489b"}
    assert usable and not named & set(usable) and set(source) == set(usable)
    trial = {i for name in steps.PLAN.values() for t in json.loads((out / name).read_text())["trials"]
             for i in [t["query"], *t["candidates"]]}
    for i in usable:
        others = [*trial, *(j for j in usable if j != i)]
        assert not any(identity.alike(rows[i], rows[j]) for j in others), i
    assert len({r["object"] for r in source.values()}) == len(source)


def test_visual_exclusions_cover_the_pairs_seen_on_the_rendered_cards() -> None:
    # Independent observations from the repair review. These are not predictions from the boxes.
    practice = {"d03fb8b726c3": {"5bb79b74630d"}, "a5986c8b42d2": {"2d22553c2a9c"},
                "3487c00787ee": {"c955039b7eca"}, "4b9aafc7abf1": {"3ba132617757"},
                "6bb02a8a79f9": {"f0fb602efcdc"}, "5090773462a7": {"192733b71c2e", "715a2c69f392"},
                "3f374b10709c": {"c5361cf55c53"}, "2e4bdabd428b": {"740d4c5664b4"},
                "1b6f376f60b0": {"07c1c4b98da9"}, "4fedf8aeeb08": {"ccf7d7d4bdd8"},
                "67e816abde34": {"382324051f62"}, "eb01f664ca4d": {"d00c13d3fe3b"},
                # Additional practice details identified during the 480-pixel inspection.
                "02f8e329a0b2": {"1208d2417b52"}, "37ed6147eeae": {"904c8e4f1e0e"},
                "70747c016f98": {"c955039b7eca"}, "a2c22c1b5cc0": {"53156995c649"},
                "b72dfad78825": {"87d5b2936db9", "dae8ce743ee5"}, "d601207ca518": {"1208d2417b52"},
                "de267792efcc": {"cb94300f1b63"}, "e6ab7d46aab8": {"c2e30837afc7"},
                "e857da12dc91": {"8fb05bacd0d2", "ab41e0390efc"}, "f8e34d388da4": {"e38031f21ec0"},
                "fc2c22c89030": {"3ba132617757"}}
    neighbours = {"b9281172ba4f": "309463c3765b", "318054d1905a": "e6ab7d46aab8"}
    review = steps.load("visual_exclusions.json")["crops"]
    got = steps.load("usable_crops.json")
    for i, ids in practice.items():
        assert ids <= set(review[i]["practice"].values())
        assert "recognisable part of a calibration drawing" in got["dropped"][i]
    for i, other in neighbours.items():
        assert review[i]["second_subject"] and review[i]["other_crop"] == other
        assert "second subject visible" in got["dropped"][i]
    assert not (practice.keys() | neighbours.keys()) & got["usable"].keys()


def test_review_covers_each_render_and_points_to_actual_trial_cells() -> None:
    review = steps.load("visual_exclusions.json")
    got, source = steps.load("usable_crops.json"), steps.load("usable_map.json")
    assert got["matcher_cell_pixels"] == review["cell_pixels"] == 480
    assert review["calibration_plan_sha256"] == {p: sha256(steps.OUT / p) for p in steps.PLAN.values()}
    cells = {f"{k.upper()}{n}.{j or 'Q'}": i for k, p in steps.PLAN.items()
             for n, t in enumerate(steps.load(p)["trials"], 1) for j, i in enumerate([t["query"], *t["candidates"]])}
    hashes = {r["id"]: r["sha256"] for p in ("crop_map.json", "crop_map-2.json") for r in steps.load(p)["crops"]}
    assert len(review["crops"]) == 163 and review["crops"].keys() == steps.load("twice.json")["crops"].keys()
    for i, row in review["crops"].items():
        assert row["sha256"] == hashes[i] and row["reason"].strip()
        assert set(row["cells_checked"]) <= cells.keys()
        assert all(c in row["cells_checked"] and cells[c] == crop for c, crop in row["practice"].items())
        exclude = bool(row["practice"] or row["second_subject"])
        assert row["decision"] == ("exclude" if exclude else "keep")
        assert (i in got["dropped"]) == exclude and (i in got["usable"]) != exclude
    assert source["crops"].keys() == got["usable"].keys()
    assert source["counts"] == steps.load("counts.json")["for_matching"]
    assert got["usable_by_kind"] == {"plant": 27, "plant_part": 23, "figure": 66}
    assert len(got["dropped"]) == 365
    assert sum(bool(c["label_lines_possible"]) for c in source["crops"].values()) == 92
    assert {k: c["of_them_with_label_at_most"] for k, c in source["counts"].items()} == {
        "plant": 3, "plant_part": 10, "figure": 10}
    assert "another crop of the same object stays" not in got["dropped_by_reason"]


def test_writing_found_in_one_crop_is_checked_across_its_photo_once(tmp_path: Path,
                                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(steps, "OUT", tmp_path)
    steps.save("boxes.json", {"a": {"writing": []}, "b": {"writing": []}})
    steps.save("boxes-2.json", {"new": [[0.3, 0.3, 0.5, 0.5]]})
    rows = [{"id": i, "photo": photo, "pixels": [0, 0, 100, 100]}
            for i, photo in [("new", "a"), ("old", "a"), ("other", "b")]]
    opened = []

    def size(folder: Path, name: str) -> tuple[int, int]:
        opened.append(name)
        return 100, 100

    monkeypatch.setattr(steps, "_photo_size", size)
    assert steps.exposed_writing(rows, {"new"}, tmp_path) == {"old"}
    assert sorted(opened) == ["a", "b"]


def test_visual_review_drops_a_neighbour_and_requires_current_evidence(
        built: Path, chain: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    check(chain, tmp_path, 1, set())
    monkeypatch.setattr(steps, "objects", lambda _: set())
    data = steps.load("visual_exclusions.json")
    one, two = list(data["crops"])[:2]
    data["crops"][one].update(decision="exclude", second_subject=True, reason="Two subjects.")
    steps.save("visual_exclusions.json", data)
    steps.write_usable(built.parent)
    assert steps.load("usable_crops.json")["dropped"][one] == ["second subject visible"]
    assert one not in steps.load("usable_map.json")["crops"]
    for field, value in (("cell_pixels", 600), ("calibration_plan_sha256", {})):
        steps.save("visual_exclusions.json", {**data, field: value})
        with pytest.raises(ValueError, match="calibration"):
            steps.write_usable(built.parent)
    steps.save("visual_exclusions.json", data)
    for bad in ({"sha256": "0" * 64}, {"reason": ""}, {"second_subject": True}):
        changed = steps.load("visual_exclusions.json")
        changed["crops"][two] = {**data["crops"][two], **bad}
        steps.save("visual_exclusions.json", changed)
        with pytest.raises(ValueError, match=two):
            steps.write_usable(built.parent)
    del data["crops"][two]
    steps.save("visual_exclusions.json", data)
    with pytest.raises(ValueError, match=two):
        steps.write_usable(built.parent)


def test_a_crop_stays_only_if_it_was_compared_and_is_on_no_other_photo(built: Path, chain: Path, tmp_path: Path,
                                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    for folder, reply in answers(chain, planted=True).items():
        path = claude(tmp_path / "t.jsonl", pictures(chain / "fable-masks" / folder), reply)
        steps.take_in(f"fable-{folder}", path, START, 1)
    monkeypatch.setattr(steps, "objects", lambda _: set())
    (chain / "twice.json").unlink()
    steps.write_usable(built.parent)
    got = steps.load("usable_crops.json")
    assert got["usable"] == {} and set(got["dropped_by_reason"]) == {steps.NOT_COMPARED}
    one, two = list(got["dropped"])[:2]
    steps.save("twice.json", {"crops": {one: {"control": 0.9, "best": 0.2}, two: {"control": 0.9, "best": 0.85}}})
    steps.write_usable(built.parent)
    got = steps.load("usable_crops.json")
    assert set(got["usable"]) == {one} and got["dropped"][two] == ["the same drawing is on another photo"]

    def compare(rows: list[dict[str, Any]], names: list[str], photos: Path) -> dict[str, Any]:
        return {"crops": {r["id"]: {"control": 0.9, "best": 0.85 if r["id"] == two else 0.2} for r in rows}}

    monkeypatch.setattr(twice, "search", compare)
    for _ in range(2):
        steps.compare_photos(built.parent)
        steps.write_usable(built.parent)
        assert steps.load("usable_crops.json")["dropped"] == {two: ["the same drawing is on another photo"]}
        assert steps.load("twice.json")["crops"][two]["best"] == 0.85


def test_the_stored_reads_count_only_for_the_call_that_they_name(tmp_path: Path) -> None:
    """Real records of D1. The files of two calls have the same names, so the name of the call has to decide."""
    real = Path(__file__).resolve().parents[4] / "results" / "d1"
    rows = [json.loads(x) for x in (real / "calls.jsonl").read_text(encoding="utf-8").splitlines()]
    other = next(x for x in rows if x["run_id"] == "fable-mask-1-06")["transcript_sha256"]
    shutil.copy(real / reads.STORE, tmp_path)
    for changed, count in ((False, 20), (True, 0)):
        out = [x | {"transcript_sha256": other} if changed and x["run_id"] == "fable-mask-1-04" else x for x in rows]
        (tmp_path / "calls.jsonl").write_text("".join(json.dumps(x) + "\n" for x in out), encoding="utf-8")
        assert len(reads.of_run(tmp_path, "fable-mask-1-04", tmp_path)) == count
