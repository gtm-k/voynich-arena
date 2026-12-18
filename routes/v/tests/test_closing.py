"""The closing record uses stored evidence only. These tests need no jobs or packet directory."""

import json
import shutil
import sys

import pytest

from routes.v import __main__, closing, pipeline, revision, session
from routes.v.design import ROOT


def test_recount_frozen_layout():
    from routes.v.recount import recount

    counts = recount(ROOT)
    assert counts["controls"] == {"cross": 88, "miss": 40, "blank": 40, "rows": 136, "returned_marks": 88}
    score = json.loads((ROOT / "results/v/score-1b.json").read_bytes())
    for name, expected in (("ZL", (2596, 2568, 392, 408)), ("IT", (2549, 2516, 385, 410))):
        result = counts[name]
        assert tuple(result["total"][key] for key in ("compared", "same_count", "both", "either")) == expected
        for section, group in result["sections"].items():
            saved = score["agreement"][name]["sections"][section]
            assert (group["compared"], group["same_count"]) == (saved["compared"], saved["same_count"])
    assert len(counts["ZL"]["differences"]) == 28
    assert counts["ZL"]["differences"][0] == ["f4r", 2, 2, 1]
    assert counts["IT"]["incompatible"] == {"f106r": 47}
    repeat = counts["repeat"]
    assert len(repeat["pages"]) == 13
    assert repeat["total"]["compared"] == repeat["total"]["same_count"] == 249
    assert repeat["total"]["matched"] == 51
    for page, group in repeat["pages"].items():
        assert group["matched"] == score["repeat"]["pages"][page]["both"]
    table = (ROOT / "results/v/differences.md").read_text(encoding="utf-8")
    lines = [line.split("|") for line in table.splitlines() if line.startswith("| f")]
    assert [[r[1].strip(), *map(int, r[2:5])] for r in lines] == counts["ZL"]["differences"]
    assert all(r[5].strip() and r[6].strip() in ("Astra", "ZL", "open") for r in lines)


@pytest.fixture(scope="module")
def original():
    return closing.collect(ROOT)


@pytest.fixture
def archive(tmp_path, monkeypatch, original):
    monkeypatch.delenv("VOYNICH_PACKETS", raising=False)
    monkeypatch.setattr(session, "run", lambda *args: pytest.fail("observer launch"))
    for name in original["sha256"]:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, path)
    monkeypatch.setattr(closing, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["routes.v", "close-2"])
    return tmp_path / "results/v/closing.json"


def test_offline_close_and_replay(archive, original, tmp_path):
    with pytest.raises(ValueError, match="replay"):
        closing.close(check=True)
    __main__.main()
    written = archive.read_bytes()
    assert json.loads(written) == original
    __main__.main()
    closing.close(check=True)
    assert archive.read_bytes() == written
    assert closing.inputs(tmp_path) == original["sha256"]


def test_layout_and_stopped_tests(original):
    assert original["layout"]["status"] == "measured"
    assert original["test_2"]["status"] == "stopped in design"
    assert original["test_3"]["inverse_orders"] == {"pilot": [6, 6], "primary": [50, 60], "all": [54, 64]}
    simulation = original["test_3"]["simulation_at_97_percent"]
    assert simulation["original_joint_passes"] == 19203
    assert simulation["review"]["joint_passes_with_measure"] == 318
    assert original["layout"]["correct_control_items"] == 168
    assert original["layout"]["pages"] == 125
    assert original["layout"]["recognised_pages"] == 7


def test_strict_pilot_excludes_rejected_answers(original):
    starts = original["starts"]
    assert starts["valid_calls"] == 1 and starts["failed_calls"] == 3
    assert starts["valid_answer_all_unknown"]
    strict = starts["strict"]
    assert strict["pass"] is False
    controls = strict["controls"]
    assert (controls["n"], controls["lost"], controls["unclear"]) == (88, 65, 23)
    assert (controls["correct_letters"], controls["letters"], controls["joined"]) == (0, 1056, 0)
    real = strict["format"]
    assert (real["n"], real["lost"], real["joined"]) == (4, 4, 0)


def test_diagnostic_counts_include_rejected_answers(original):
    first, second = original["starts"]["ignoring_unclear"]
    assert first["controls"] == {"correct": 567, "unknown": 489, "wrong": 0, "total": 1056}
    assert second["controls"] == {"correct": 310, "unknown": 671, "wrong": 75, "total": 1056}
    assert first["f1r"] == {"correct": 44, "unknown": 1, "wrong": 3, "total": 48}
    assert first["f1r_correct_by_line"] == [12, 12, 11, 9]
    assert second["f1r"]["correct"] == 42


def test_closing_opinion_preserves_earlier_assessments(original):
    opinion = "opinion_of_the_other_model"
    assert original["status"] == "closed" and original["report"] == "interim"
    for question in ("layout", "starts", "test_2", "test_3"):
        assert original[question][opinion] == "agree"
    assert original["differences"][opinion] == "not yet checked"
    assert original["mask_opinion_of_the_other_model"] == "not yet checked"
    for question in ("layout", "test_2", "test_3"):
        assert original[question]["original_opinion_of_the_other_model"] == "not yet checked"
    assert original[opinion].startswith("Fable (orchestrator), 17 December 2026")
    assert original[opinion] in (ROOT / "results/v/findings.md").read_text(encoding="utf-8")


def test_changed_rejected_reply_fails_replay(archive, original, tmp_path):
    __main__.main()
    written = archive.read_bytes()
    reply = archive.parent / "runs/flank-pilot/DRWHTFPBDJ.flank.1.reply.txt"
    source = reply.read_bytes()
    reply.write_bytes(source.replace(b"a?????", b"??????", 1))
    changed = closing.collect(tmp_path)
    assert changed["sha256"] != original["sha256"]
    assert changed["starts"]["ignoring_unclear"][0]["controls"]["correct"] == 566
    assert changed["starts"]["strict"] == original["starts"]["strict"]
    with pytest.raises(ValueError, match="replay"):
        __main__.main()
    assert archive.read_bytes() == written


def test_newline_only_change_fails_replay(archive, original, tmp_path):
    __main__.main()
    written = archive.read_bytes()
    reply = archive.parent / "runs/flank-pilot/DRWHTFPBDJ.flank.1.reply.txt"
    reply.write_bytes(reply.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="replay"):
        closing.close(check=True)
    assert archive.read_bytes() == written
    # Build afresh in the test copy and compare the actual files, including the input hashes.
    first_file = archive.rename(tmp_path / "original.json")
    __main__.main()
    assert archive.read_bytes() != first_file.read_bytes()
    assert json.loads(archive.read_bytes())["starts"] == original["starts"]


def test_saved_record_replays():
    closing.close(check=True)


def test_closed_before_any_stage(tmp_path, monkeypatch):
    (tmp_path / "closing.json").write_text("{}")
    monkeypatch.setattr(session, "run", lambda *args: pytest.fail("observer launch"))
    monkeypatch.setattr(pipeline, "OUT", tmp_path)
    monkeypatch.setattr(revision, "OUT", tmp_path)
    for action in revision.COMMANDS:
        with pytest.raises(ValueError, match="closed"):
            revision.step(action, "a" * 40)
    for action in (
        "read",
        "freeze-reader",
        "score-reader",
        "locate",
        "freeze-locations",
        "crops",
        "grade",
        "freeze-grades",
        "score",
    ):
        with pytest.raises(ValueError, match="closed"):
            pipeline.step(action, 1 if "read" in action else 3, "a" * 40)
