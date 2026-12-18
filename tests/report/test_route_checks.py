"""The stored records of the picture test of Route G and of the open attempts of Route H. Real files, then damaged."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.report.test_pictures import FAILED, calls, change
from tests.report.test_report import HEBREW, ROOT, copy, take


def project(tmp_path: Path, folder: str) -> Path:
    """One folder of results in a project that holds one cell too. Both attempts of Route H belong together."""
    copy(tmp_path, HEBREW)
    for x in ("h", "h2") if folder in ("h", "h2") else (folder,):
        shutil.copytree(ROOT / "results" / x, tmp_path / "results" / x)
    return tmp_path / "results" / folder


@pytest.mark.parametrize(
    "lost", ["f/astra-2", "f/pilot", "g/picture", "h2", "h", "d1", "d2/calls.jsonl", "i/findings.md", "i/summary.json"]
)
def test_a_declared_part_that_is_gone_stops_the_build(tmp_path: Path, lost: str) -> None:
    """The rest of the route is there and speaks of this part, so the page would say less, or something false."""
    copy(tmp_path, HEBREW)
    for x in ("d1", "d2", "f", "g", "h", "h2", "i"):
        shutil.copytree(ROOT / "results" / x, tmp_path / "results" / x)
    assert take(tmp_path).faults == ()
    (tmp_path / "results" / lost).rename(tmp_path / "hidden")
    assert [x for x in take(tmp_path).faults if x.startswith(f"results/{lost} is gone")]
    wrong = tmp_path / "results" / lost
    if (tmp_path / "hidden").is_dir():
        wrong.touch()
    else:
        wrong.mkdir()
    assert any(f"results/{lost} " in x for x in take(tmp_path).faults)


def faults(root: Path, route: str) -> str:
    return "; ".join(x for x in take(root).faults if x.startswith(route))


@pytest.mark.parametrize("folder", ["g/picture", "h", "h2"])
def test_the_real_records_have_no_fault(tmp_path: Path, folder: str) -> None:
    project(tmp_path, folder)
    assert take(tmp_path).faults == ()


@pytest.mark.parametrize("target, source, required", [("h2", "h", "closing.json"), ("h", "h2", "scores.json")])
def test_a_copy_of_the_other_attempt_stops_the_build(tmp_path: Path, target: str, source: str, required: str) -> None:
    folder = project(tmp_path, target)
    folder.rename(tmp_path / "hidden")
    shutil.copytree(folder.parent / source, folder)
    assert required in faults(tmp_path, f"{target}:")


def test_an_attempt_cannot_have_both_kinds_of_closure(tmp_path: Path) -> None:
    folder = project(tmp_path, "h")
    shutil.copy(folder.parent / "h2/closing.json", folder)
    assert "closing.json" in faults(tmp_path, "h:")


@pytest.mark.parametrize("change_to", [FAILED, None])
@pytest.mark.parametrize("run", ["picture-boxes-3", "picture-grade"])
def test_the_picture_test_needs_each_of_its_calls(tmp_path: Path, run: str, change_to: dict[str, Any] | None) -> None:
    calls(project(tmp_path, "g/picture"), run, change_to)
    assert run in faults(tmp_path, "g")


def answer(data: list[dict[str, Any]]) -> None:
    data[0]["like_a"] = not data[0]["like_a"]


@pytest.mark.parametrize(
    "name, do",
    [
        ("answers-astra.json", answer),
        ("answers-fable.json", lambda x: [y.update(before="nothing") for y in x]),
        ("boxes.json", lambda x: x[0]["box"].reverse()),
        ("places.json", lambda x: x.update(wrong=[])),
        ("result.json", lambda x: x["fable"].update(verdict="the ink does not support y")),
        ("result.json", lambda x: x.pop("fable")),
    ],
)
def test_the_picture_test_follows_from_its_replies(tmp_path: Path, name: str, do: Any) -> None:
    change(project(tmp_path, "g/picture") / name, do)
    assert name in faults(tmp_path, "g") or "result.json" in faults(tmp_path, "g")


def test_the_picture_test_asked_the_question_of_the_program(tmp_path: Path) -> None:
    calls(project(tmp_path, "g/picture"), "picture-grade", {"brief_sha256": "0" * 64})
    assert "picture-grade" in faults(tmp_path, "g")


def review(data: list[dict[str, Any]]) -> None:
    data[0]["second_real_read"] = None


@pytest.mark.parametrize(
    "name, do, word",
    [
        ("scores.json", lambda x: x["astra"].update(audit="passed"), "scores.json"),
        ("scores.json", lambda x: x["astra"].update(standing="proposal only"), "scores.json"),
        ("scores.json", lambda x: x["astra"]["keys"].update({"key-1.json": {"valid": True}}), "scores.json"),
        ("scores.json", lambda x: x["fable"].update(reasons=[]), "scores.json"),
        ("scores.json", lambda x: x.pop("fable"), "scores.json"),
        ("flagged-astra.json", review, "flagged-astra.json"),
        ("flagged-astra.json", lambda x: x[0].update(real_read=True), "scores.json"),
        ("flagged-astra.json", lambda x: x.pop(), "flagged places"),
        ("astra/frozen.json", lambda x: x["hand-in"].update({"none.md": False}), "hand-in"),
        ("astra/frozen.json", lambda x: x.update(flagged=[]), "flagged"),
    ],
)
def test_the_open_attempt_follows_from_what_was_frozen(tmp_path: Path, name: str, do: Any, word: str) -> None:
    change(project(tmp_path, "h") / name, do)
    assert word in faults(tmp_path, "h")


def test_a_file_that_changed_after_the_freeze_is_a_fault(tmp_path: Path) -> None:
    to = project(tmp_path, "h") / "astra" / "submission"
    (to / "key-1.json").write_text("{}", encoding="utf-8")
    assert "key-1.json" in faults(tmp_path, "h")


def test_an_attempt_without_scores_is_a_fault(tmp_path: Path) -> None:
    (project(tmp_path, "h") / "scores.json").unlink()
    assert "scores.json" in faults(tmp_path, "h")


@pytest.mark.parametrize("damage", ["changed", "gone", "key", "keys", "audit", "brief"])
def test_the_closed_attempt_has_its_files_and_no_key(tmp_path: Path, damage: str) -> None:
    """Nothing was frozen there, so closing.json holds the hashes. A key could only come in unseen."""
    to = project(tmp_path, "h2")
    if damage == "changed":
        (to / "astra" / "submission" / "none.md").write_text("A key.", encoding="utf-8")
    elif damage == "gone":
        (to / "astra" / "logs" / "log.md").unlink()
    elif damage == "key":
        (to / "astra" / "submission" / "key-1.json").write_text("{}", encoding="utf-8")
    elif damage == "keys":
        change(to / "closing.json", lambda x: x["hand-in"].update(keys=["key-1.json"]))
    elif damage == "audit":
        change(to / "closing.json", lambda x: x.update(audit="passed"))
    else:
        (to / "prompt-astra.md").write_text("Another brief.", encoding="utf-8")
    assert "closing.json" in faults(tmp_path, "h2")


def test_closing_json_is_needed(tmp_path: Path) -> None:
    (project(tmp_path, "h2") / "closing.json").unlink()
    assert "closing.json" in faults(tmp_path, "h2")


@pytest.mark.parametrize("path", ["c/coded_words.json", "c/checks.json", "p2/rule22.json"])
def test_missing_calculation_stops_the_build(tmp_path: Path, path: str) -> None:
    copy(tmp_path, HEBREW)
    for f in ("c/findings.md", "c/coded_words.json", "c/checks.json", "p2/rule22.md", "p2/rule22.json"):
        dest = tmp_path / "results" / f
        dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT / "results" / f, dest)
    assert take(tmp_path).faults == ()
    (tmp_path / "results" / path).unlink()
    assert any(f"results/{path} is gone" in x for x in take(tmp_path).faults)
