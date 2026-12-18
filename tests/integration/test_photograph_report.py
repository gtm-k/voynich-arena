"""Replay Route V against the open text. No photograph or observer is needed."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from unittest.mock import patch

import pytest

from arena.__main__ import main
from arena.judge import records
from arena.report import collect, observers, page
from routes.v import recount
from tests.report.test_report import ARABIC, ROOT, copy, part_of, same


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    copy(tmp_path, ARABIC)
    out = tmp_path / "results/v"
    shutil.copytree(ROOT / "results/v", out)
    for path in records.read(out / "closing.json")["sha256"]:
        if path.startswith("data/"):
            (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, tmp_path / path)
    return out


def test_report_recounts_the_photographs(folder: Path, tmp_path: Path) -> None:
    with patch.object(recount, "recount", wraps=recount.recount) as replay:
        got = collect.collect(tmp_path, check=same)
    replay.assert_called_once_with(tmp_path)
    assert not got.faults
    markup = page.build(tmp_path, got)
    assert "This report is interim." in markup.split("</header>")[0]
    assert 'href="../results/v/second-look/brief.txt"' in markup
    assert 'href="../results/v/second-look/README.md"' in markup
    section = part_of(markup, "v")
    for account in (section, (folder / "second-look.md").read_text(encoding="utf-8")):
        assert "Two sessions of one model can share errors" in account
    for phrase in (
        "392 of 408", "380", "2,568 of 2,596", "168 of 168", "249 of 249", "125", "35 sheets",
        "ZL line counts", "0 of 1,056", "44.25%", "54 of 64", "12 lines", "7 lines", "9 open",
        "19 of the 28 lines", "3 lines", "1 line", "5 lines", "30 of 32", "31 of 32", "f42v", "f99v",
        "9 of 19 for Astra's count", "2 of 3 for the ZL count", "1 of 1 for another shared count", "unsure",
        "f16r line 1", "f4r line 2", "f8r line 8", "f6v line 5", "Astra left 5 of 5 disputed lines open",
        "f36r line 5", "f99v line 1", "f88r line 11", "may refer to different rows",
        "65 were lost", "23 were unclear", "1 of 4 calls", "only question marks", "mask test is still pending",
        "outside the call log and the access audit", "copied the counts and certainty flags by hand",
        "record at closure", "second-look.md came later",
        "one model", "no score", "second-look.json", "y followed by k, t, p or f", "half credit for ties",
    ):
        assert phrase in section, phrase
    assert "p15r" not in section and "did not know" not in section


def regenerate(folder: Path) -> tuple[str, str]:
    root = folder.parents[1]
    assert any("second-look.md" in x for x in collect.collect(root, check=same).faults)
    look = observers.second_look(folder, observers.differences(folder / "differences.md"))
    markdown = observers.markdown(look)
    (folder / "second-look.md").write_text(markdown, encoding="utf-8")
    got = collect.collect(root, check=same)
    assert not got.faults
    return markdown, part_of(page.build(root, got), "v")


def test_informed_votes_must_match_the_published_table(folder: Path) -> None:
    path = folder / "differences.md"
    path.write_text(path.read_text(encoding="utf-8").replace("| Astra |\n", "| open |\n", 1), encoding="utf-8")
    _, section = regenerate(folder)
    assert "11 lines" in section and "10 open" in section and "19 of the 28 lines" in section
    assert "f4r line 2" not in section


def test_regeneration_follows_certainty_even_when_counts_stay_the_same(folder: Path) -> None:
    path = folder / "second-look.json"
    data = records.read(path)
    row = next(t for t in data["tasks"] if t["task"] == "page03 line 7")
    assert data["pages"]["page03"] == "f28v" and not row["observer1"]["sure"]
    row["observer1"]["sure"] = True
    path.write_text(json.dumps(data), encoding="utf-8")
    markdown, section = regenerate(folder)
    assert "| f28v | 7 | 1 | 2 | 0 | 0 | neither | open |" in markdown
    for text in (markdown, section):
        assert "0 of 1 for another shared count" in text
        assert "the one match on another count" not in text


def test_regeneration_follows_the_informed_judgment_on_f42v(folder: Path) -> None:
    path = folder / "differences.md"
    source = path.read_text(encoding="utf-8")
    row = next(line for line in source.splitlines() if line.startswith("| f42v | 16 |"))
    path.write_text(source.replace(row, row.replace("| open |", "| ZL |")), encoding="utf-8")
    markdown, section = regenerate(folder)
    assert "| f42v | 16 | 1 | 0 | 1 | 1 | Astra | ZL |" in markdown
    assert "12 lines" in section and "8 lines" in section and "8 open" in section
    for text in (markdown, section):
        assert "f42v line 16" in text
        assert "Astra left 4 of 5 disputed lines open" in text
        assert "all five lines open" not in text


def test_regeneration_omits_empty_groups(folder: Path) -> None:
    path = folder / "differences.md"
    source = re.sub(r"\| (Astra|ZL) \|$", "| open |", path.read_text(encoding="utf-8"), flags=re.M)
    path.write_text(source, encoding="utf-8")
    path = folder / "second-look.json"
    data = records.read(path)
    row = next(t for t in data["tasks"] if t["task"] == "page03 line 7")
    for observer in ("observer1", "observer2"):
        row[observer]["count"] = 1
    for group in ("observer1", "observer2", "differ"):
        data["summary"][group]["N"] -= 1
        data["summary"][group]["A"] += 1
    path.write_text(json.dumps(data), encoding="utf-8")
    markdown, section = regenerate(folder)
    assert "| The 28 lines that differ | 20 | 3 | 0 | 5 |" in markdown
    for text in (markdown, section):
        assert "0 of 0" not in text and not re.search(r"\bon \.", text)
        assert "the one match" not in text and "differed from Astra's informed judgment" not in text


@pytest.mark.parametrize("field,value", [("observer1", '{"count":99,"sure":false}'), ("sure", "false")])
def test_repeated_fields_cannot_hide_an_observer_reply(folder: Path, tmp_path: Path, field: str, value: str) -> None:
    path = folder / "second-look.json"
    key = f'"{field}":'
    source = path.read_text(encoding="utf-8")
    path.write_text(source.replace(key, f"{key} {value}, {key}", 1), encoding="utf-8")
    faults = collect.collect(tmp_path, check=same).faults
    assert any("second-look.json" in fault and field in fault for fault in faults), faults


@pytest.mark.parametrize("name", ["check.html", "build/check.html", "build/reports/index.html"])
def test_observer_links_follow_the_report_output(folder: Path, tmp_path: Path, name: str) -> None:
    out = tmp_path / name
    assert main(["report", "--root", str(tmp_path), "--jobs", "1", "--out", str(out)]) == 0
    links = re.findall(r'href="([^"]*second-look/[^"]+)"', out.read_text(encoding="utf-8"))
    assert all("\\" not in link and not Path(link).is_absolute() for link in links)
    assert [(out.parent / link).resolve() for link in links] == [
        folder / "second-look/brief.txt", folder / "second-look/README.md",
    ]


def assert_report_stops(tmp_path: Path) -> None:
    got = collect.collect(tmp_path, check=same)
    assert any("v/" in x or x.startswith("v:") for x in got.faults), got.faults
    with pytest.raises(ValueError):
        page.build(tmp_path, got)


@pytest.mark.parametrize("name", [
    "closing.json", "score-1b.json", "second-look/brief.txt", "second-look/tasks.txt",
    "second-look/pages.json", "second-look/README.md",
])
def test_report_stops_on_changed_record(folder: Path, tmp_path: Path, name: str) -> None:
    path = folder / name
    path.write_bytes(path.read_bytes() + b"\n")
    assert_report_stops(tmp_path)


def test_report_stops_on_missing_second_look(folder: Path, tmp_path: Path) -> None:
    (folder / "second-look.md").rename(folder / "gone")
    assert_report_stops(tmp_path)


@pytest.mark.parametrize("name,old,new", [
    ("second-look.md", "| 19 | 3 |", "| 99 | 3 |"),
    ("second-look.md", "| 3 ? | 2 ? |", "| 3 ? | 1 ? |"),
    ("differences.md", "| f4r | 2 | 2", "| f4r | 2 | 3"),
    ("differences.md", "| Astra |\n", "| unsure |\n"),
])
def test_report_stops_on_changed_table(folder: Path, tmp_path: Path, name: str, old: str, new: str) -> None:
    path = folder / name
    source = path.read_text(encoding="utf-8")
    assert old in source
    path.write_text(source.replace(old, new, 1), encoding="utf-8")
    assert_report_stops(tmp_path)


@pytest.mark.parametrize("damage", [
    "summary", "individual", "other", "answer", "duplicate", "page", "type", "unsure", "same-category", "certainty",
])
def test_report_stops_on_damaged_observer_data(folder: Path, tmp_path: Path, damage: str) -> None:
    path = folder / "second-look.json"
    data = records.read(path)
    tasks = data["tasks"]
    match damage:
        case "summary":
            data["summary"]["differ"]["split"] += 1
        case "individual":
            data["summary"]["observer1"]["A"] -= 1
        case "other":
            data["summary"]["agree"]["both"] -= 1
        case "answer":
            tasks[0]["observer2"]["count"] = 4
        case "same-category":
            row = next(t for t in tasks if t["task"] == "page05 line 5")
            assert data["pages"]["page05"] == "f36r" and row["observer2"]["count"] == 2
            row["observer2"]["count"] = 1
        case "certainty":
            tasks[0]["observer2"]["sure"] = False
        case "duplicate":
            tasks[1] = tasks[0]
        case "page":
            data["pages"]["page01"] = "f42v"
        case "type":
            tasks[0]["observer1"]["count"] = True
        case "unsure":
            tasks[0]["observer1"]["sure"] = "false"
    path.write_text(json.dumps(data), encoding="utf-8")
    assert_report_stops(tmp_path)


def test_failed_photo_check_preserves_last_page(folder: Path, tmp_path: Path) -> None:
    (folder / "second-look.json").write_text("{}", encoding="utf-8")
    old = tmp_path / "report.html"
    old.write_bytes(b"previous page")
    assert main(["report", "--root", str(tmp_path), "--jobs", "1", "--out", str(old)]) == 1
    assert old.read_bytes() == b"previous page"
