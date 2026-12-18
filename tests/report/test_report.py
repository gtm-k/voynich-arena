"""The build: what is judged again, what fails it, and what the page says. No real cell is judged here."""

from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import sys
from copy import deepcopy as copy_of
from dataclasses import replace
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

from arena import runner
from arena.__main__ import main
from arena.core.files import sha256
from arena.judge import records, status
from arena.report import calculations, collect, page, text
from arena.report.routes import DECIDED, NOBODY, OLD_WORDS, ROUTES
from tests.runner.test_runner import FAKES, FAST, few, git, set_up

ROOT = Path(__file__).resolve().parents[2]
EMPTY = collect.Collected((), (), ())
ARABIC = "20261217T084747Z-simple-arabic-5-1d4e"


def same(folder: Path) -> collect.Judged:
    return records.read(folder / "status.json"), []


def as_stored(_: Any, folder: Path) -> collect.Judged:
    """The replay of Route F opens the manuscript text, which no test here may do. routes/f/tests runs the real one."""
    return records.read(folder / "report.json"), []


def take(root: Path, check: Any = same) -> collect.Collected:
    # The closing replay opens the manuscript. Integration tests exercise it with the real open text.
    with patch("arena.report.photographs.verify_layout"):
        return collect.collect(root, check=check, replay=as_stored)


@pytest.fixture(scope="module")
def stored() -> collect.Collected:
    """The real stored reports, taken as they are."""
    return take(ROOT)


def test_the_four_arabic_cells_are_shown_and_never_judged_again() -> None:
    judged: list[str] = []
    got = take(ROOT, lambda f: (judged.append(f.name), same(f))[1])  # type: ignore[func-returns-value]
    kept = {c.run for c in got.cells if not c.recomputed}
    assert kept == {run for _, run in collect.STORED_ONLY} and not kept & set(judged) and got.faults == ()
    assert all("arabic" in x for x in kept) and len(judged) == len(got.cells) - 4
    assert all(c.beside == "stored status, not recomputed here (licence)" for c in got.cells if not c.recomputed)


def test_every_final_run_folder_is_in_the_report(stored: collect.Collected) -> None:
    folders = {p.parent.name for p in ROOT.glob("results/*/*/run.json") if records.read(p)["mode"] == "final"}
    assert {c.run for c in stored.cells} == folders


def copy(root: Path, name: str, route: str = "c") -> Path:
    """One stored cell in a project of its own."""
    to, old = root / "results" / route / name, ROOT / "results" / route
    to.mkdir(parents=True)
    for x in ("run.json", "status.json"):
        (to / x).write_bytes((old / name / x).read_bytes())
    rows = [
        x for x in (old / "final_runs.jsonl").read_text(encoding="utf-8").splitlines() if name in json.loads(x)["run"]
    ]
    (to.parent / "final_runs.jsonl").write_text("\n".join(rows) + "\n", encoding="utf-8")
    if (old / "limits.json").is_file():
        (to.parent / "limits.json").write_bytes((old / "limits.json").read_bytes())
    return to


def test_a_stored_only_cell_still_has_to_fit_its_log(tmp_path: Path) -> None:
    folder = copy(tmp_path, ARABIC)
    assert take(tmp_path).faults == ()
    report = records.read(folder / "status.json")
    report["rules"][1]["status"] = "candidate"
    (folder / "status.json").write_text(json.dumps(report), encoding="utf-8")
    faults = take(tmp_path).faults
    assert faults and all(ARABIC in x for x in faults)


HEBREW = "20261217T084002Z-simple-hebrew-5-628a"


def test_any_other_cell_without_inputs_fails_the_build(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The only defect is the missing inputs, so the fault has to say so. The sources are the real ones here."""
    monkeypatch.setattr(runner, "KNOWN_SOURCES", ("arena.runner",))
    monkeypatch.setattr(runner, "SOURCE_PLACES", ("arena",))
    folder = copy(tmp_path, HEBREW)
    got = collect.collect(tmp_path)
    assert got.cells == () and all(HEBREW in x for x in got.faults)
    assert "incomplete" in " ".join(got.faults) and "sources" not in " ".join(got.faults)
    monkeypatch.setitem(collect.STORED_ONLY, ("c", HEBREW), sha256(folder / "status.json"))
    assert collect.collect(tmp_path).faults == ()


# --- Nothing that is lost, damaged or moved may vanish ---


def relog(folder: Path, keep: Any) -> None:
    log = folder.parent / "final_runs.jsonl"
    rows = [x for x in log.read_text(encoding="utf-8").splitlines() if keep(json.loads(x))]
    log.write_text("".join(x + "\n" for x in rows), encoding="utf-8")


def test_a_run_without_its_start_is_a_fault(tmp_path: Path) -> None:
    folder = copy(tmp_path, HEBREW)
    relog(folder, lambda x: x["event"] != "started")
    (folder / "run.json").unlink()
    assert any(HEBREW in x and "started" in x for x in take(tmp_path).faults)


def test_no_results_are_a_fault_and_no_negative_headline(tmp_path: Path) -> None:
    assert "no final run" in take(tmp_path).faults[0]
    (tmp_path / "results/c").mkdir(parents=True)
    assert "no final run" in take(tmp_path).faults[0]
    got = page.build(tmp_path, EMPTY)
    assert "nder neither rule" not in got and "<h1>Voynich Arena: no final cell is stored</h1>" in got


@pytest.mark.parametrize("damage", ["{", "[]", '{"mode": "other"}', None])
def test_a_damaged_run_that_no_log_names_is_a_fault(tmp_path: Path, damage: str | None) -> None:
    folder = copy(tmp_path, HEBREW)
    relog(folder, lambda _: False)
    if damage is None:
        (folder / "run.json").unlink()
    else:
        (folder / "run.json").write_text(damage, encoding="utf-8")
    assert any(HEBREW in x and "run.json" in x for x in take(tmp_path).faults)


def test_a_damaged_log_is_a_fault(tmp_path: Path) -> None:
    folder = copy(tmp_path, HEBREW)
    with (folder.parent / "final_runs.jsonl").open("a", encoding="utf-8") as f:
        f.write('{"run": "x"\n')
    assert any("c/final_runs.jsonl, line 4" in x for x in take(tmp_path).faults)


def test_a_cell_in_the_folder_of_another_route_is_a_fault(tmp_path: Path) -> None:
    folder = copy(tmp_path, HEBREW)
    folder.parent.rename(tmp_path / "results/d1")
    got = take(tmp_path)
    assert got.cells == () and any("d1/" in x and "route 'c'" in x for x in got.faults)


def test_the_report_that_was_checked_is_the_one_that_is_shown(tmp_path: Path) -> None:
    """status.json changes after the check. For a stored-only cell it is read once."""
    folder = copy(tmp_path, HEBREW)

    def check(at: Path) -> collect.Judged:
        found = same(at)
        (folder / "status.json").write_text((folder / "status.json").read_text().replace("unspecific", "candidate"))
        return found

    got = take(tmp_path, check)
    assert [p["status"] for c in got.cells for p in c.report["rules"]] == ["unspecific", "not detected"]


def test_a_stored_only_status_is_read_once(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder, real = copy(tmp_path, ARABIC), collect.against_counts

    def counts(report: dict[str, Any]) -> list[str]:
        (folder / "status.json").write_text("{}", encoding="utf-8")
        return real(report)

    monkeypatch.setattr(collect, "against_counts", counts)
    assert [c.report["status"] for c in take(tmp_path).cells] == ["unspecific"]


def test_a_route_with_limits_needs_its_file_and_every_entry(tmp_path: Path) -> None:
    folder = copy(tmp_path, HEBREW)
    limits = folder.parent / "limits.json"
    entries = records.read(limits)
    assert take(tmp_path).cells[0].beside == entries[HEBREW]["print_beside_status"]
    for bad in ({k: v for k, v in entries.items() if k != HEBREW}, entries | {HEBREW: {"cell": "x"}}):
        limits.write_text(json.dumps(bad), encoding="utf-8")
        assert any(HEBREW in x and "limits.json" in x for x in take(tmp_path).faults)
    limits.unlink()
    assert any(HEBREW in x and "limits.json" in x for x in take(tmp_path).faults)


def test_a_limit_note_belongs_to_its_cell(tmp_path: Path) -> None:
    """The Hebrew and the Arabic entry change places: each is whole, and each has the wrong numbers."""
    folder = copy(tmp_path, HEBREW)
    limits = folder.parent / "limits.json"
    entries = records.read(limits)
    limits.write_text(json.dumps(entries | {HEBREW: entries[ARABIC], ARABIC: entries[HEBREW]}), encoding="utf-8")
    assert any(HEBREW in x and "simple-arabic-5" in x for x in take(tmp_path).faults)


@pytest.mark.parametrize("damage", ["{", "[]"])
def test_a_damaged_limits_file_is_a_fault_for_the_latin_cells_too(tmp_path: Path, damage: str) -> None:
    latin = next(p.name for p in (ROOT / "results/c").glob("*-nomenclator-latin-37-*"))
    folder = copy(tmp_path, latin)
    assert take(tmp_path).faults == ()
    (folder.parent / "limits.json").write_text(damage, encoding="utf-8")
    assert any(latin in x and "limits.json" in x for x in take(tmp_path).faults)


def test_a_cell_without_a_note_by_design_says_so(stored: collect.Collected) -> None:
    latin = [c for c in stored.cells if c.route == "c" and "latin" in c.name]
    assert len(latin) == 3 and {c.beside for c in latin} == {collect.NO_NOTE}


def test_a_call_that_stands_twice_is_a_fault_unless_both_lines_are_equal(tmp_path: Path) -> None:
    copy(tmp_path, HEBREW)
    row = {"run_id": "x", "role": "r", "attempt": 1, "outcome": "failed"}
    one, two = tmp_path / "results/c/calls.jsonl", tmp_path / "results/c/01/calls.jsonl"
    two.parent.mkdir()
    for at in (one, two):
        at.write_text(json.dumps(row) + "\n", encoding="utf-8")
    assert take(tmp_path).faults == () and take(tmp_path).calls == (("c", row),)
    two.write_text(json.dumps(row | {"outcome": "ok"}) + "\n", encoding="utf-8")
    assert any("x, role r, attempt 1" in x for x in take(tmp_path).faults)
    two.write_text((json.dumps(row) + "\n") * 2, encoding="utf-8")
    assert any("x, role r, attempt 1" in x for x in take(tmp_path).faults)


def test_two_roles_of_one_job_are_two_calls(tmp_path: Path) -> None:
    """The writer and the judge tell them apart: one call for each language searched, for example."""
    copy(tmp_path, HEBREW)
    row = {"run_id": "x", "attempt": 1, "outcome": "ok"}
    rows = [row | {"role": "latin"}, row | {"role": "italian"}]
    at = tmp_path / "results/c/calls.jsonl"
    at.write_text("".join(json.dumps(x) + "\n" for x in rows), encoding="utf-8")
    assert take(tmp_path).faults == () and len(take(tmp_path).calls) == 2
    at.write_text("".join(json.dumps(x) + "\n" for x in [*rows, rows[0] | {"outcome": "failed"}]), encoding="utf-8")
    assert any("x, role latin, attempt 1" in x for x in take(tmp_path).faults)


def test_a_replay_that_differs_or_is_not_listed_is_a_fault(tmp_path: Path) -> None:
    copy(tmp_path, HEBREW)
    (tmp_path / "results/f/third").mkdir(parents=True)
    got = collect.collect(tmp_path, check=same, replay=lambda *_: ({}, ["read: stored 4, computed 3"]))
    assert got.replays == () and any(x.startswith("f, first set: read") for x in got.faults)
    (tmp_path / "results/f/report.json").write_text("{}", encoding="utf-8")
    (tmp_path / "results/f/third/report.json").write_text("{}", encoding="utf-8")
    assert any("f/third" in x and "SETS" in x for x in take(tmp_path).faults)


def test_a_folder_that_is_gone_or_not_in_the_log_is_a_fault_and_a_stopped_run_is_listed(tmp_path: Path) -> None:
    folder = copy(tmp_path, ARABIC)
    log = folder.parent / "final_runs.jsonl"
    rows = log.read_text(encoding="utf-8")
    log.write_text(rows + json.dumps({"run": "lost", "event": "started"}) + "\n", encoding="utf-8")
    assert "lost: the log has this final run" in take(tmp_path).faults[0]
    log.write_text(rows.splitlines()[0] + "\n", encoding="utf-8")
    (folder / "status.json").unlink()
    assert take(tmp_path).stopped == (f"c/{ARABIC}",)
    log.write_text("", encoding="utf-8")
    assert "not in final_runs.jsonl" in take(tmp_path).faults[0]


def test_a_changed_status_stops_the_command_and_names_the_cell(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The whole way, with a final run of the made-up world: judged again by the real recheck."""
    root, out = tmp_path / "r", tmp_path / "page.html"
    few(monkeypatch, 1)
    folder, _ = runner.final(set_up(root, monkeypatch, FAST), root, FAKES, lambda _: None)
    assert collect.collect(root).faults == ()
    report = records.read(folder / "status.json")
    report["rules"][1]["status"] = "candidate"
    (folder / "status.json").write_text(json.dumps(report), encoding="utf-8")
    assert main(["report", "--root", str(root), "--out", str(out), "--jobs", "1"]) == 1
    said = capsys.readouterr().out
    assert folder.name in said and "'candidate'" in said and not out.exists()
    assert git(root, "status", "--porcelain", "--", ":(exclude)results") == ""


def test_a_module_named_by_a_result_folder_is_never_imported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """run.json may come from a stranger. The log does not hold "sources", so it cannot show a change."""
    root, mark = tmp_path / "r", tmp_path / "was-imported"
    few(monkeypatch, 1)
    folder, _ = runner.final(set_up(root, monkeypatch, FAST), root, FAKES, lambda _: None)
    (root / "strange_sources.py").write_text(f"open({str(mark)!r}, 'w').close()\n", encoding="utf-8")
    run = records.read(folder / "run.json")
    (folder / "run.json").write_text(json.dumps(run | {"sources": "strange_sources"}), encoding="utf-8")
    faults = collect.collect(root).faults
    assert not mark.exists() and "strange_sources" not in sys.modules
    assert faults and all(folder.name in x for x in faults) and "strange_sources" in faults[0]
    with pytest.raises(RuntimeError, match="strange_sources"):
        main(["recheck", str(folder)])
    assert not mark.exists()


def test_a_run_that_does_not_fit_its_log_is_not_judged_again(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = copy(tmp_path, HEBREW)
    run = records.read(folder / "run.json")
    (folder / "run.json").write_text(json.dumps(run | {"salt": "0"}), encoding="utf-8")
    monkeypatch.setattr(runner, "recheck", lambda _: pytest.fail("it was judged"))
    assert "salt" in collect.collect(tmp_path).faults[0]


def test_a_log_cannot_name_a_folder_outside_its_route(tmp_path: Path) -> None:
    folder = copy(tmp_path, ARABIC)
    (folder.parent / "final_runs.jsonl").write_text('{"run": "../../x", "event": "started"}\n', encoding="utf-8")
    assert any("not a name of a run folder" in x for x in take(tmp_path).faults)


@pytest.mark.parametrize(
    "change",
    [
        lambda r: r["rules"][1]["groups"]["control"].update(hits=19),
        lambda r: r["rules"][0]["cell"].update(name="another"),
        lambda r: r["solver_seconds"].update(median=1.0),
    ],
)
def test_any_change_in_a_stored_only_status_is_a_fault(tmp_path: Path, change: Any) -> None:
    folder = copy(tmp_path, ARABIC)
    report = records.read(folder / "status.json")
    change(report)
    (folder / "status.json").write_text(json.dumps(report, indent=0) + "\n", encoding="utf-8")
    assert any("SHA-256" in x and ARABIC in x for x in take(tmp_path).faults)


def test_a_stored_only_status_has_to_follow_from_its_counts() -> None:
    report = records.read(ROOT / "results/c" / ARABIC / "status.json")
    assert collect.against_counts(report) == []
    report["rules"][1]["groups"]["markov"]["hits"] = 7
    found = collect.against_counts(report)
    assert any("unspecific" in x for x in found) and any("interval" in x for x in found)


@pytest.mark.parametrize("unknown", ["9.9", None, []])
def test_unknown_status_rule_is_a_named_difference(unknown: Any) -> None:
    report = records.read(ROOT / "results/c" / ARABIC / "status.json")
    report["status_rule"] = unknown
    assert collect.against_counts(report) == [f"unknown status_rule: {unknown!r}"]


def test_the_exception_holds_for_one_route_only(tmp_path: Path) -> None:
    folder = copy(tmp_path, ARABIC)
    (tmp_path / "results/c").rename(tmp_path / "results/z")
    found = take(tmp_path, lambda _: ({}, ["judged"])).faults
    assert f"z/{folder.name}: judged" in found


BAD = '<img src=x onerror="alert(1)">'


def with_change(got: collect.Collected, change: Any) -> collect.Collected:
    one = copy_of(got.cells[0].report)
    change(one)
    return replace(got, cells=(replace(got.cells[0], report=one), *got.cells[1:]))


@pytest.mark.parametrize("where", ["hits", "required", "interval", "valid"])
def test_markup_in_a_count_stops_the_build(stored: collect.Collected, where: str) -> None:
    def change(r: dict[str, Any]) -> None:
        r["rules"][1]["groups"]["twin"][where] = [BAD, 1.0] if where == "interval" else BAD
        if where == "valid":
            r["rules"][1]["groups"]["twin"]["hits"] = None

    with pytest.raises((ValueError, TypeError)):
        page.build(ROOT, with_change(stored, change))


def test_markup_in_a_text_field_is_escaped(stored: collect.Collected) -> None:
    def change(r: dict[str, Any]) -> None:
        for p in r["rules"]:
            p["status"] = BAD
            p["cell"] |= {x: BAD for x in ("name", "family", "language", "solver")} | {"languages": [BAD]}
            p["manuscript"] = {BAD: p["manuscript"]["A"] | {"language": BAD, "d": None, "outcome": BAD}}

    changed = with_change(stored, change)
    first = replace(changed.cells[0], beside=BAD, run="9999" + BAD)
    got = page.build(ROOT, replace(changed, cells=(first, *changed.cells[1:]), stopped=(BAD,)))
    assert "<img" not in got and "&lt;img" in got
    assert "form-action 'none'" in got and "base-uri 'none'" in got


def test_the_page_says_what_it_has_to_say(stored: collect.Collected) -> None:
    got = page.build(ROOT, stored)
    assert got == page.build(ROOT, stored)
    assert text.alone(got) == [] and text.claims(got) == []
    assert "http-equiv" in got and "<script" not in got and "<img" not in got and "src=" not in got
    for c in stored.cells:
        assert got.count(c.run) >= 1
    assert got.index("What needs the owner") < got.index("Results of all cells") < got.index("The routes</h2>")
    assert got.index("Rule 2.2, official") < got.index("Rule 2.1, first rule, replaced")
    for said in (
        "after the results were known under both rules",
        "<h1>Voynich Arena: candidates and leads — none under either rule</h1>",
        "No medieval medical or herbal work was found for the Latin language model",
        "STRING, HABIT and self-citation were left out of the comparison of models",
        "3. Do hidden units beat n-grams?</h4>",
        "no recorded screen reader check",
        "top-level status is the one of rule 2.1",
        "agree, that can come from chance or from a shared mistake, and it is no independent confirmation",
        "one glyph inserted, deleted or replaced",
        "0 of 223 words start with a bare tall sign",
        "What to try next</h2>",
    ):
        assert said in got, said
    assert 'role="list"' in got and 'href="#main"' in got and '<main id="main" tabindex="-1">' in got


def plain(markup: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def part_of(got: str, key: str) -> str:
    """The section of one route as text."""
    start = got.index(f'<section aria-labelledby="{key}">')
    return plain(got[start : got.find("<section aria-labelledby=", start + 20) if key != "f" else got.index('id="g"')])


def test_the_headline_names_what_it_leaves_out(stored: collect.Collected) -> None:
    head = plain(page.build(ROOT, stored).split("</header>")[0])
    assert all(c.name in head for c in stored.cells if not c.recomputed)
    assert "No final run was stopped" in head and "None is incomplete" in head
    one = copy_of(stored.cells[0].report)
    one["rules"][0]["status"] = "incomplete"
    cells = (replace(stored.cells[0], report=one), *stored.cells[1:])
    head = plain(page.build(ROOT, replace(stored, cells=cells, stopped=("a/lost-run",))).split("</header>")[0])
    assert f"Incomplete under rule 2.1: {stored.cells[0].name}." in head and "not counted: a/lost-run" in head


def test_every_status_of_a_cell_has_its_limit_note(stored: collect.Collected) -> None:
    """Two in the overview, one in the summary, one under each rule."""
    got = page.build(ROOT, stored)
    noted = [c for c in stored.cells if c.route in collect.LIMITS]
    assert len(noted) == 15 and all(c.beside for c in noted)
    for cell in noted:
        limits = records.read(ROOT / "results" / cell.route / "limits.json")
        if cell.run in limits:
            assert cell.beside == limits[cell.run]["print_beside_status"]
            assert got.count(page.esc(cell.beside)) >= 5
        else:
            assert cell.name in collect.LIMITS[cell.route]
    for beside in {c.beside for c in noted}:
        assert got.count(page.esc(beside)) >= 5 * sum(c.beside == beside for c in noted)
    for line in re.findall(r"<summary>.*?</summary>", got):
        cell = next(c for c in noted if f"<strong>{c.name}</strong>" in line) if "<em>" in line else None
        assert cell is None or page.esc(cell.beside) in line
    assert sum("<em>" in x for x in re.findall(r"<summary>.*?</summary>", got)) == 15


def test_a_cell_shows_margins_lost_runs_and_misses(stored: collect.Collected) -> None:
    c = next(x for x in stored.cells if x.name == "latin-0-hard")
    got = plain(page._cell(c))
    first = c.report["rules"][0]
    assert f"margin over the next language {first['manuscript']['A']['margin']:+.2f}" in got
    assert "too many wrong letters): none." in got and "Invalid, missing, unaudited" in got
    assert "20. Layout, number and best language: A 0: latin; A 1: latin;" in got
    one = copy_of(c.report)
    one["rules"][1]["groups"]["twin"] |= {"valid": 13, "invalid": 4, "missing": 3, "hits": None, "interval": None}
    assert "no count, 13 of 20 runs are valid 4, 3, 0" in plain(page._cell(replace(c, report=one)))


def test_tables_have_names_and_the_first_column_marks_a_stored_cell(stored: collect.Collected) -> None:
    got = page.build(ROOT, stored)
    assert "<caption" not in got and 'aria-label="Table"' not in got
    names = table_names(got)
    assert len(names) == got.count("<table") and len(set(names)) == len(names)
    for c in stored.cells:
        first = re.search(rf'<th scope="row">{c.name}(.*?)</th>', got)
        assert first and ("stored only" in first[1]) == (not c.recomputed)


def table_names(got: str) -> list[str]:
    """A table that scrolls has its name on the region around it, and no second one on the table."""
    assert not re.search(r'role="region"[^>]*><table[^>]*aria-label', got)
    scrolls = r'role="region" aria-label="([^"]+)" tabindex="0"><table'
    return re.findall(scrolls, got) + re.findall(r'<table class="tally" aria-label="([^"]+)"', got)


def test_repeated_attempts_keep_their_names_apart_everywhere(stored: collect.Collected) -> None:
    again = tuple(replace(c, run=f"2027010{n}T000000Z-{c.name}") for n in (1, 2) for c in stored.cells)
    got = page.build(ROOT, replace(stored, cells=(*stored.cells, *again)))
    lines = re.findall(r"<summary>.*?</summary>", got)
    assert len(lines) == len(set(lines)) == 3 * len(stored.cells)
    names = table_names(got)
    assert len(names) == len(set(names)) == got.count("<table")


def test_two_runs_of_one_cell_can_be_told_apart(stored: collect.Collected) -> None:
    again = replace(stored.cells[0], run="20270101T000000Z-again")
    table = page._overview((*stored.cells, again), "x")
    assert again.run in table and stored.cells[0].run in table and stored.cells[1].run not in table


def test_the_share_that_d_sees_comes_from_the_stored_cut(stored: collect.Collected, tmp_path: Path) -> None:
    got = plain(page.build(ROOT, stored))
    assert "at least 25% of the words of a text, and at least 1,500 words" in got and "about a quarter" not in got
    assert "27.9% of the words of text A and 50.4% of the words of text B" in got
    assert "not stored" in page.judged_shares(tmp_path)


def test_the_numbers_of_the_pictures_come_from_their_files(stored: collect.Collected) -> None:
    got = part_of(page.build(ROOT, stored), "d1")
    assert "163 cut-outs" in got and "47 were left out, and 116 can be used" in got
    assert "23 parts of plants, 66 figures and 27 plants" in got and "Opinion by: another session of Astra" in got


def test_the_two_fable_parts_have_their_own_reasons(stored: collect.Collected) -> None:
    got = page.build(ROOT, stored)
    f, h = part_of(got, "f"), part_of(got, "h")
    assert "Fable was not asked" in f and "Its packets went to Astra" in f
    assert "attempt started and was stopped" in h and "interrupted and unscored" in h and "not asked" not in h


def test_route_f_shows_the_counts_of_its_replay_and_takes_a_second_set(stored: collect.Collected) -> None:
    got = part_of(page.build(ROOT, stored), "f")
    assert (
        "First set, Astra" in got
        and "Rule 2.2: 4 of 4 controls read" in got
        and "It was not blind: it took 4 of 4 extracts" in got
    )
    one, report = stored.replays[0]
    second = copy_of(report)
    second["models"]["astra"]["counts"]["control"]["read, rule 2.2"] = 3
    both = replace(stored, replays=(stored.replays[0], (replace(one, name="third set"), second)))
    got = part_of(page.build(ROOT, both), "f")
    assert "Third set, Astra" in got and "Rule 2.2: 3 of 4 controls read" in got and "Rule 2.2: 4 of 4" in got
    with pytest.raises(ValueError, match="Route F"):
        page.build(ROOT, replace(stored, replays=()))


def test_the_second_sets_of_astra_are_there_and_counted_apart(stored: collect.Collected) -> None:
    assert [(one.name, *report["models"]) for one, report in stored.replays if one.route == "f"] == [
        ("first set", "astra", "fable"),
        ("second set", "astra-2"),
    ]
    got = page.build(ROOT, stored)
    f = part_of(got, "f")
    second = f.split("Second set, Astra.")[1]
    assert "A key was given for 4 of 4 controls, 0 of 2 negatives, 0 of 3 extracts." in second
    assert "D true for 0 of 2 negatives and 0 of 3 extracts of the manuscript" in second
    assert "Packets without a usable reply: 0 of 4 controls, 2 of 4 negatives, 1 of 4 extracts." in second
    assert "Calls that failed the audit: 3 of 12." in second
    assert "it took 3 of 3 extracts for the Voynich Manuscript" in second and "must not be added up" in f
    audits = plain(got[got.index('<section aria-labelledby="audits">') :].split("</section>")[0])
    assert "f-astra-2-08-1 (audit-failed)" in audits
    assert "The second open attempt of Astra has no verdict of the audit, and that is no pass" in audits
    assert "could not trace 58 of its 237 scripts" in audits and "phase 13" not in got


def failed_then_good(stored: collect.Collected) -> collect.Collected:
    """A try of the first set whose transcript was broken, so its audit failed too, and a good second try."""
    first = next(x for r, x in stored.calls if x["run_id"] == "f-astra-04-1")
    bad = first | {"outcome": "failed", "faults": ["cut"], "audit": {"passed": False, "reasons": ["cut"]}}
    calls = [z for r, x in stored.calls for z in ([(r, bad), (r, x | {"attempt": 2})] if x is first else [(r, x)])]
    one, report = stored.replays[0]
    report = copy_of(report)
    report["models"]["astra"]["tries"] |= {"calls": 13, "failed": 1}
    return replace(stored, calls=tuple(calls), replays=((one, report), *stored.replays[1:]))


def test_a_failed_audit_is_counted_also_when_the_call_failed_for_another_reason(stored: collect.Collected) -> None:
    got = part_of(page.build(ROOT, failed_then_good(stored)), "f")
    assert "0 of 4 extracts. Calls that failed the audit: 1 of 13." in got


def test_lost_calls_stay_visible(stored: collect.Collected) -> None:
    got = plain(page.build(ROOT, stored))
    assert len(stored.calls) == 212 and "212 logged calls" in got
    assert "The two later Route V observers" in part_of(page.build(ROOT, stored), "audits")
    for lost in ("pilot-02 (audit-failed)", "pilot-3-02 (audit-failed)", "fable-mask-09 (audit-failed)"):
        assert lost in got


@pytest.mark.parametrize("damage", ["{", "{}", '{"astra": 3}', None])
def test_a_lost_audit_of_the_open_attempt_stops_the_build(tmp_path: Path, damage: str | None) -> None:
    """It does not pass for "unknown": a stored attempt without its end is a lost record."""
    copy(tmp_path, HEBREW)
    (tmp_path / "results/h").mkdir(parents=True)
    if damage is not None:
        (tmp_path / "results/h/scores.json").write_text(damage, encoding="utf-8")
    assert any(x.startswith("h: ") for x in take(tmp_path).faults)
    with pytest.raises(ValueError, match="scores.json"):
        page.build(tmp_path, EMPTY)
    assert "failed its audit" in page._open_attempt(ROOT)


def test_every_route_says_who_built_it_and_who_judged_it(stored: collect.Collected) -> None:
    got = page.build(ROOT, stored)
    assert "the model that did not write these conclusions" not in got
    opinions = plain(got[got.index('<section aria-labelledby="astra">') :])
    for r in ROUTES:
        assert r.built and r.judge
    there = (
        sum(any((ROOT / "results" / r.folder / x).is_file() for x in r.findings) for r in ROUTES) + 1
    )  # and the base
    assert opinions.count("Built by:") == opinions.count("Opinion by:") == got.count("Built by:") / 2 == there


@pytest.mark.parametrize(
    "old",
    [
        "the owner has not decided",
        "which is not\nyet decided",
        "the official rule",
        "Proposed",
        "that this rests on a proposal",
        "that 2.2 is undecided",
    ],
)
@pytest.mark.parametrize("place", ["lead", "opinion"])
def test_words_from_before_the_decision_get_the_note(tmp_path: Path, old: str, place: str) -> None:
    (tmp_path / "results/g").mkdir(parents=True)
    words = {"lead": "Yes.", "opinion": "Agrees."} | {place: f"So says {old}."}
    note = plain(page.esc(OLD_WORDS))
    for body, times in ((f"# G\n\n**A link.** {words['lead']}\n\n## Opinion of Astra\n\n{words['opinion']}\n", 1),):
        (tmp_path / "results/g/findings.md").write_text(body, encoding="utf-8")
        got = plain(page.build(tmp_path, EMPTY))
        assert got.count(note) == times and got.index(note) < got.index("So says")
    for other in ("Yes.", "There is no proposal for the manuscript."):
        (tmp_path / "results/g/findings.md").write_text(f"# G\n\n**A link.** {other}\n", encoding="utf-8")
        assert note not in plain(page.build(tmp_path, EMPTY))


def test_each_link_to_findings_says_once_that_their_words_are_old(stored: collect.Collected) -> None:
    """Route D1 does not speak of the rules. The files of Route F and of the second open attempt name the decision."""
    got = page.build(ROOT, stored)
    links = re.findall(r'<p class="soft">From <code>results/([^<]+)</code>.*?</p>', got)
    old = re.findall(r'<p class="soft">From <code>results/([^<]+)</code>[^<]*before the owner[^<]*2026-12-17', got)
    assert len(links) == len(set(links)) == 13
    assert set(links) - set(old) == {"d1/findings.md", "d2/findings.md", "f/findings.md", "h2/README.md",
                                         "i/findings.md", "p2/rule22.md", "v/findings.md"}
    assert 'still call 2.1 "official"' in (ROOT / "results/f/findings.md").read_text(encoding="utf-8")
    assert "2.2 (official, by decision of the owner)" in (ROOT / "results/h2/README.md").read_text(encoding="utf-8")
    for route in ("d1", "d2"):
        assert not text.OLD.search((ROOT / f"results/{route}/findings.md").read_text(encoding="utf-8"))


def test_the_decision_stands_apart_from_our_reason() -> None:
    assert "meaningless" not in DECIDED[0] and DECIDED[1].startswith("Our tests give a reason")


def test_the_choice_is_disclosed_even_without_a_final_cell() -> None:
    got = page.build(ROOT / "nowhere", EMPTY)
    assert "interim" not in got and "after the results were known under both rules" in got
    assert "none under either rule" not in got


def test_what_to_try_next_rests_on_stored_results(stored: collect.Collected) -> None:
    def hits(c: collect.CellResult, group: str) -> int:
        return int(next(p for p in c.report["rules"] if p["rule"] == "2.2")["groups"][group]["hits"])

    hard = [hits(c, "control") for c in stored.cells if c.route == "a" and c.name.endswith("-hard")]
    late = [hits(c, "true_key") for c in stored.cells if c.route == "c" and c.name.endswith(("-37", "-56"))]
    assert hard == [0] * 5 and (min(late), max(late)) == (0, 4)


def test_no_personal_path_stands_in_the_page(stored: collect.Collected) -> None:
    got = page.build(ROOT, stored).lower()
    assert "users/" not in got and "users\\" not in got and "c:/" not in got


def test_the_extension_of_route_g_is_taken_when_it_is_there(tmp_path: Path) -> None:
    (tmp_path / "results/g").mkdir(parents=True)
    (tmp_path / "results/g/findings.md").write_text("# G\n\n**A link.** Yes.\n", encoding="utf-8")
    assert "results/g/restart.md is missing" in part_of(page.build(tmp_path, EMPTY), "g-restart")
    (tmp_path / "results/g/restart.md").write_text(
        "# After a drawing\n\n**It came back.** 1 of 2.\n\n## Opinion of the other model\n\n**Agrees in part.**\n",
        encoding="utf-8",
    )
    got = page.build(tmp_path, EMPTY)
    assert "It came back." in got and "Agrees in part." in got and got.count("Route G, extension") == 2


def test_a_strong_word_in_the_findings_stops_the_build(tmp_path: Path) -> None:
    (tmp_path / "results/g").mkdir(parents=True)
    (tmp_path / "results/g/findings.md").write_text("# G\n\n**The text is solved.**\n", encoding="utf-8")
    with pytest.raises(ValueError, match="claims too much"):
        page.build(tmp_path, EMPTY)


def test_a_fault_stops_the_page() -> None:
    fault: Any = collect.Collected((), (), ("a/x: differs",))
    with pytest.raises(ValueError, match="a/x"):
        page.build(ROOT, fault)


def judged_cell(
    stored: collect.Collected, read: int = 20, accepted: int = 20, d: bool = False, lost: int = 0
) -> collect.CellResult:
    """A cell with a report that the judge itself wrote, the same under both rules."""
    made = []
    for group in (status.CONTROL, status.TRUE_KEY, *status.NEGATIVES):
        for n in range(status.DRAWS):
            hit = n < {status.CONTROL: read, status.TRUE_KEY: accepted}.get(group, 0)
            outcome = "invalid" if group == status.CONTROL and n >= status.DRAWS - lost else "valid"
            made.append(
                status.Result(
                    group, "AB"[n % 2], n, outcome, hit, hit if group == status.CONTROL else None, "latin", 0.1, 0.1
                )
            )
    made += [status.Result(status.MANUSCRIPT, x, 0, "valid", d, None, "latin", 0.1, 0.1) for x in status.LAYOUTS]
    one = stored.cells[0]
    about = one.report["rules"][0]["cell"] | {"name": "made"}
    parts = [{"rule": r, **status.report(made, about, 1)} for r in ("2.1", "2.2")]
    return replace(one, report={"status": parts[0]["status"], "rules": parts}, run="20270101T000000Z-made")


def test_a_lead_opens_the_page_with_its_reason_and_both_counts(stored: collect.Collected) -> None:
    one = judged_cell(stored, read=17, accepted=9, d=True)
    got = page.build(ROOT, replace(stored, cells=(*stored.cells, one)))
    head = plain(got.split("</header>")[0])
    assert "Voynich Arena: there is a lead among the cells" in head and "made" in head
    assert "Too low, under 10 of 20: true-key decodes accepted." in head
    assert "Controls read: 17 of 20" in head and "True keys accepted: 9 of 20" in head and status.CONFIRM in head


def test_a_candidate_opens_the_page_with_its_reason_and_both_counts(stored: collect.Collected) -> None:
    one = judged_cell(stored, read=17, accepted=16, d=True)
    got = page.build(ROOT, replace(stored, cells=(*stored.cells, one)))
    head = plain(got.split("</header>")[0])
    assert "Voynich Arena: there is a candidate among the cells" in head and "made" in head
    assert "Controls read: 17 of 20" in head and "True keys accepted: 16 of 20" in head and status.CONFIRM in head


@pytest.mark.parametrize("route", ["b", "c"])
@pytest.mark.parametrize("word, accepted", [("lead", 9), ("candidate", 16)])
def test_a_strong_status_at_the_opening_has_its_limit_note(
    stored: collect.Collected, route: str, word: str, accepted: int
) -> None:
    """The first lines are the ones that get quoted, so the limit of the cell has to stand in the same paragraph."""
    beside = next(c.beside for c in stored.cells if c.route == route and c.beside not in ("", collect.NO_NOTE))
    one = replace(judged_cell(stored, read=17, accepted=accepted, d=True), route=route, beside=beside)
    head = page.build(ROOT, replace(stored, cells=(*stored.cells, one))).split("</header>")[0]
    lines = [x for x in re.findall(r'<p class="lead">.*?</p>', head, re.S) if f"<strong>{word}</strong>" in x]
    assert len(lines) == 2 and all(page.esc(beside) in x for x in lines)


def test_an_invalid_run_is_shown_and_not_denied(stored: collect.Collected) -> None:
    one = judged_cell(stored, read=17, lost=1)
    got = plain(page.build(ROOT, replace(stored, cells=(*stored.cells, one))))
    for rule in ("2.2", "2.1"):
        assert f"Incomplete under rule {rule}: made." in got
    assert "No stored run is invalid" not in got


@pytest.mark.parametrize("lead,missing", [("2.2", "2.1"), ("2.1", "2.2")])
def test_a_lead_can_be_incomplete_under_the_other_rule(stored: collect.Collected, lead: str, missing: str) -> None:
    one = judged_cell(stored, accepted=9, d=True)
    other = judged_cell(stored, lost=1)
    records.by_version(one.report)[missing].update(records.by_version(other.report)[missing])
    head = plain(page.build(ROOT, replace(stored, cells=(*stored.cells, one))).split("</header>")[0])
    assert f"Rule {lead}: 0 candidates, 1 lead" in head
    assert f"Incomplete under rule {missing}: made." in head
    assert f"Incomplete under rule {lead}" not in head and "without a result" not in head


@pytest.mark.parametrize("group", ["control", "true_key"])
@pytest.mark.parametrize("outcome,why", [
    ("missing", "Traceback:\nGPU not detected"),
    ("invalid", "ValueError: excluded letter"),
])
def test_a_failed_job_points_to_the_record_without_quoting_the_cause(
    tmp_path: Path, group: str, outcome: str, why: str
) -> None:
    folder = copy(tmp_path, HEBREW)
    job = next(j for j in records.jobs_of(records.read(folder / "run.json")) if j.group == "control" and j.number == 19)
    at = folder / "status.json"
    report = records.read(at)
    part = records.by_version(report)["2.2"]
    part["status"] = "incomplete"
    if outcome == "invalid":
        why = f"{job.id}, rule 2.2, error while judging: {why}"
    part["not_valid"] = [f"{group} B 19: {outcome}, {why}"]
    at.write_text(json.dumps(report), encoding="utf-8")
    stored = take(tmp_path)
    got = plain(page.build(tmp_path, stored))
    assert f"{job.id} ({group} B 19: {outcome})" in got
    assert f"results/c/{HEBREW}/status.json" in got and why.splitlines()[-1] not in got
    assert "excluded letter" not in got and stored.cells[0].report == records.read(at) == report


def test_every_rule_blind_status_has_the_sentence_of_the_judge_and_both_counts(stored: collect.Collected) -> None:
    """SPEC section 4 item 5 asks for it word for word. In the overview, in the summary and under the rule."""
    got = page.build(ROOT, stored)
    beside = re.findall(r"<strong>rule blind</strong>\.(.*?)</(?:td|summary|p)>", got)
    assert len(beside) == 18
    for x in map(plain, beside):
        assert x.startswith(status.RULE_BLIND)
        assert re.search(r"Controls read: \d+ of 20, .* True keys accepted: \d of 20, ", x)


def test_every_missed_control_with_d_true_is_listed(stored: collect.Collected) -> None:
    n = 0
    for c in stored.cells:
        shown = plain(page._cell(c))
        for p in c.report["rules"]:
            n += len(p["misses_with_d"])
            assert not p["misses_with_d"] or "; ".join(p["misses_with_d"]) in shown
    assert n == 104
    one = copy_of(stored.cells[0].report)
    one["rules"][0]["misses_with_d"] = ["A 0: <b>"]
    assert "A 0: &lt;b&gt;" in page._cell(replace(stored.cells[0], report=one))


def test_results_without_their_narrative_are_shown_and_the_loss_is_named(
    stored: collect.Collected, tmp_path: Path
) -> None:
    got = page.build(tmp_path, replace(EMPTY, calls=stored.calls, replays=stored.replays, crops=stored.crops))
    f, d = part_of(got, "f"), part_of(got, "d1")
    assert "Rule 2.2: 4 of 4 controls read" in f and "163 cut-outs" in d
    for x, name in ((f, "f"), (d, "d1")):
        assert "Nothing to show" not in x and f"results/{name}/findings.md is missing" in x


@pytest.mark.parametrize(
    "folder, key, name", [("g", "g", "findings.md"), ("g", "g-restart", "restart.md"), ("h", "h", "README.md"),
                          ("h2", "h2", "README.md"), ("d2", "d2", "findings.md")])  # fmt: skip
def test_a_lost_text_is_named_when_the_route_has_nothing_else_to_show(
    stored: collect.Collected, tmp_path: Path, folder: str, key: str, name: str
) -> None:
    to = tmp_path / "results" / folder
    shutil.copytree(ROOT / "results" / folder, to)
    (to / name).unlink()
    got = page.build(tmp_path, EMPTY)
    assert f"results/{folder}/{name} is missing" in part_of(got, key) and "No results are stored" not in part_of(
        got, key
    )
    opinions = plain(got[got.index('<section aria-labelledby="astra">') :].split("</section>")[0])
    assert f"results/{folder}/{name} is missing, so no opinion can be shown" in opinions
    note = next(r.note for r in ROUTES if r.key == key)
    assert not note or note not in part_of(got, key)
    if key == "d2":
        assert "83 of the 116" not in got
    if key == "h":
        assert "78 minutes" not in got and "failed its audit on 2 places" in got
    if key == "h2":
        assert "README.md names each change" not in got and "has reviewed results/h2/README.md" not in got


def test_a_route_without_a_folder_says_that_nothing_is_stored(tmp_path: Path) -> None:
    got = page.build(tmp_path, EMPTY)
    for r in ROUTES:
        assert "Nothing to show here yet. No results are stored." in part_of(got, r.key), r.key
    assert "Route " not in part_of(got, "next")
    for claim in ("Two blind sessions", "tested once more", "README.md names each change"):
        assert claim not in got


def test_the_count_of_unclear_cut_outs_needs_the_d2_counts(tmp_path: Path) -> None:
    folder = tmp_path / "results/d2"
    shutil.copytree(ROOT / "results/d2", folder)
    (folder / "test.json").unlink()
    got = page.build(tmp_path, EMPTY)
    assert "83 of the 116" not in got and "too few pairs" in part_of(got, "d2")


def test_an_unusable_reply_is_not_called_a_failed_audit(stored: collect.Collected) -> None:
    one, report = stored.replays[0]
    report = copy_of(report)
    report["models"]["astra"]["counts"]["negative"]["unusable"] = 1
    got = part_of(page.build(ROOT, replace(stored, replays=((one, report),))), "f")
    assert "Calls that failed the audit: 0 of 12." in got and "without a passed audit" not in got
    assert "Packets without a usable reply: 0 of 4 controls, 1 of 4 negatives, 0 of 4 extracts." in got


def test_the_fixed_words_on_the_open_attempt_fit_their_source() -> None:
    said = plain(page._open_attempt(ROOT))
    source = " ".join((ROOT / "results/h/README.md").read_text(encoding="utf-8").split())
    assert "This session took 78 minutes. The plan has a general cap of 45" in source
    assert "The request allowed 80" in source
    assert "took 78 minutes. The limit was 45 minutes" in said and "request allowed 80" in said
    for x in records.read(ROOT / "results/h/flagged-astra.json"):
        assert plain(page.esc(x["why"])) in said


@pytest.mark.parametrize("reader", ["real_read", "second_real_read"])
def test_the_words_on_the_flagged_places_follow_the_readers(tmp_path: Path, reader: str) -> None:
    to = tmp_path / "results/h"
    to.mkdir(parents=True)
    for name in ("scores.json", "flagged-astra.json"):
        shutil.copy(ROOT / "results/h" / name, to)
    said = plain(page._open_attempt(tmp_path))
    assert "failed its audit on 2 places" in said and "Neither calls any of them a real read" in said
    places = records.read(to / "flagged-astra.json")
    places[0][reader] = True
    (to / "flagged-astra.json").write_text(json.dumps(places), encoding="utf-8")
    assert "At least one reader reported a real read at 1 place." in plain(page._open_attempt(tmp_path))


def test_the_readers_can_report_different_places(tmp_path: Path) -> None:
    to = tmp_path / "results/h"
    shutil.copytree(ROOT / "results/h", to)
    shutil.copytree(ROOT / "results/h2", to.parent / "h2")
    copy(tmp_path, HEBREW)
    places = records.read(to / "flagged-astra.json")
    places[0]["real_read"] = places[1]["second_real_read"] = True
    (to / "flagged-astra.json").write_text(json.dumps(places), encoding="utf-8")
    scores = records.read(to / "scores.json")
    scores["astra"]["standing"] = "not scored"
    scores["astra"]["reasons"] = [f"a real read outside the folder: {x['what']}" for x in places]
    (to / "scores.json").write_text(json.dumps(scores), encoding="utf-8")
    assert "For each of 2 places, at least one reader reported a real read." in page.build(tmp_path, take(tmp_path))


def test_the_counts_of_the_second_attempt_name_their_source() -> None:
    said = plain(page._second_attempt(ROOT))
    assert "from results/h2/closing.json, and this build did not count them again" in said
    after = records.read(ROOT / "results/h2/reading-after-the-fact.json")
    assert "could not trace 58 of its 237 scripts" in said and after


def test_the_second_attempt_is_described_with_its_changes_and_its_review(stored: collect.Collected) -> None:
    route = next(r for r in ROUTES if r.key == "h2")
    source = " ".join((ROOT / "results/h2/README.md").read_text(encoding="utf-8").split())
    assert "revised brief" in route.about and "The brief. One sentence is out" in source
    assert "repaired version" in source and "The check of keys reads a key as the public scorer does" in source
    assert "Codex has reviewed this page; it runs Astra, the same model" in source
    got = page.build(ROOT, stored)
    assert "a separate Astra session in Codex" in part_of(got, "h2")
    assert "its final check is still open" in source and "its final check is" not in plain(got)


def test_a_route_that_nobody_judged_quotes_no_opinion(stored: collect.Collected) -> None:
    for r in ROUTES:
        said = page.Story(ROOT, r, stored, True).opinions
        done = [b for _, blocks in said for b in blocks if text.NOT_YET not in b]
        assert bool(done) == (r.judge != NOBODY), r.key


def test_an_opinion_that_is_gone_is_not_called_open(stored: collect.Collected, tmp_path: Path) -> None:
    (tmp_path / "results/g").mkdir(parents=True)
    (tmp_path / "results/g/findings.md").write_text("# G\n\n**A link.** Yes.\n", encoding="utf-8")
    got = page.build(tmp_path, EMPTY)
    opinions = plain(got[got.index('<section aria-labelledby="astra">') :].split("</section>")[0])
    assert "This opinion was not found in the files of the route" in opinions and "Not yet checked" not in opinions


def test_the_numbers_of_route_d2_come_from_its_files(stored: collect.Collected) -> None:
    built = page.build(ROOT, stored)
    got = part_of(built, "d2")
    one, two = ({tuple(sorted(x)) for x in records.read(ROOT / f"results/d2/matches-m{n}.json")["pairs"]} for n in "12")
    assert f"named {len(one)} and {len(two)} pairs of drawings, and {len(one & two)} pairs stand in both lists" in got
    result = records.read(ROOT / "results/d2/test.json")
    assert result["result"] == "too few pairs" and "too few pairs" in got and "Opinion by: nobody yet" in got
    assert result["M1"]["matches"] == result["M2"]["matches"] == 0
    states = [x["states"] for x in result["counts"].values()]
    unclear, every = sum(x["unclear"] for x in states), sum(sum(x.values()) for x in states)
    assert f"{unclear} of the {every} cut-outs have no clear page or label" in part_of(built, "next")
    source = " ".join((ROOT / "results/d2/findings.md").read_text(encoding="utf-8").split())
    assert "All 25 pairs named by both sessions are of this kind" in source
    assert "The map fixed the outcome before any matching" in source


def test_the_numbers_of_the_notes_of_route_g_fit_their_source() -> None:
    source = (ROOT / "results/g/restart.md").read_text(encoding="utf-8")
    note = next(r.note for r in ROUTES if r.key == "g-restart")
    bare = next(x for x in source.splitlines() if x.startswith("| Bare tall sign |"))
    assert re.findall(r"\d+ of \d{3}\b", note) == ["0 of 223", "2 of 389"]
    assert [x.strip().split(" (")[0] for x in bare.split("|")[2::2]][:2] == ["0 of 223", "2 of 389"]
    assert "about as common after marks (13.0%) as at spaces (11.2%) on the new sheets" in source
    assert "known before: MarcoP (2019) and quimqu (2026) reported it" in note and "did not find" not in note
    for said in ("The pattern was known", "MarcoP 2019", "quimqu 2026", "had reported it before us"):
        assert said in source
    assert "the excess stays when the last sign is held equal" in source and "the excess stayed when" in note
    left_out = next(r.note for r in ROUTES if r.key == "g")
    why = "simulators without a normalised probability"
    assert why in left_out and f"STRING, HABIT and self-citation are {why}" in (
        ROOT / "results/g/findings.md"
    ).read_text(encoding="utf-8")


def test_the_limit_of_the_latin_model_fits_its_source() -> None:
    said = "No medieval medical or herbal work was found for the Latin"
    assert said in (ROOT / "data/corpora/SOURCES.md").read_text(encoding="utf-8")
    assert sum(said in x for x in page.OPEN) == 1


def test_the_committed_page_is_the_one_that_the_stored_results_give(stored: collect.Collected) -> None:
    """It takes the stored statuses as they are. "python -m arena report" judges them again before it writes."""
    assert page.build(ROOT, stored) == (ROOT / "report/index.html").read_text(encoding="utf-8")


@pytest.mark.parametrize("version", ["2.2", "2.1"])
@pytest.mark.parametrize("accepted,counts", [(9, "0 candidates, 1 lead"), (16, "1 candidate, 0 leads")])
def test_head_counts_each_rule_separately(stored: collect.Collected, version: str, accepted: int, counts: str) -> None:
    one = judged_cell(stored, read=17, accepted=accepted, d=True)
    quiet = judged_cell(stored)
    other = "2.1" if version == "2.2" else "2.2"
    for i, p in enumerate(one.report["rules"]):
        if p["rule"] == other:
            one.report["rules"][i] = quiet.report["rules"][i]
    head = plain(page.build(ROOT, replace(stored, cells=(one,))).split("</header>")[0])
    assert f"Rule {version}: {counts}" in head and f"Rule {other}: 0 candidates, 0 leads" in head
    assert "none under either rule" not in head and "made" in head


def test_no_outdated_rule_or_missing_calculation(stored: collect.Collected) -> None:
    # Separate table headings. Flattening them would join "official" in one to "Rule 2.1" in the next.
    got = plain(page.build(ROOT, stored).replace("</th>", ". </th>"))
    assert "none under either rule" in got
    for bad in ("proposed", "owner has not decided", "official rule 2.1", "until phase 11"):
        assert bad not in got.lower()
    for source in ("i/findings.md", "i/summary.json", "c/coded_words.json", "c/checks.json", "p2/rule22.json"):
        assert f"results/{source}" in got
    for number in ("71.977%", "79.414%", "54.70%", "57.29%", "30.33%", "12 to 5", "190, 186, 62 and 2"):
        assert number in got


def test_interim_notice_tracks_the_opinions(stored: collect.Collected, tmp_path: Path) -> None:
    assert "This report is interim." in page.build(ROOT, stored).split("</header>")[0]
    base = next(c for c in stored.cells if c.route == "p2")
    assert "interim" in page.build(tmp_path, replace(EMPTY, cells=(base,))).split("</header>")[0].lower()


def test_report_credits_and_release_decision(stored: collect.Collected) -> None:
    markup = page.build(ROOT, stored)
    inventory = part_of(markup, "d1")
    assert "Fable agents (inventory and mask checks)" in inventory
    assert "Astra (writing marks and last repair)" in inventory
    owner = markup.split('id="owner"')[1].split("</section>")[0]
    pending, done = owner.split("<strong>Decided.</strong>")
    assert "<strong>Open.</strong> The owner has yet to approve the paper." in pending
    assert "chose the repository address and the licences" in done
    assert "2026-12-18" in done and "Routes D1, F, H and H2" in done and "results/redaction.json" in done
    for pointer in ("project's plan", "phase 6", "plan.md", "spec.md", ".workflow-state", "c:/users", "app" + "data"):
        assert pointer not in plain(markup).lower()


@pytest.mark.parametrize("opinion,pending", [
    ("Not yet checked.", True),
    ("**Not yet** checked.", True),
    ("Not yet  checked.", True),
    ("Not yet check**ed**.", True),
    ("Agrees.", False),
])
def test_interim_notice_uses_visible_opinion_text(tmp_path: Path, opinion: str, pending: bool) -> None:
    source = tmp_path / "results/g/findings.md"
    source.parent.mkdir(parents=True)
    source.write_text(f"# G\n\n**Result.** A link.\n\n## Opinion of Astra\n\n{opinion}\n", encoding="utf-8")
    head = page.build(tmp_path, EMPTY).split("</header>")[0].lower()
    assert ("interim" in head) == pending


def test_the_760_keys_have_their_own_credit_and_opinion(stored: collect.Collected) -> None:
    got = page.build(ROOT, stored)
    base, tuning = part_of(got, "p2"), part_of(got, "rule22")
    assert "Built by: Fable. Opinion by: nobody yet." in base and "760 true keys" not in base
    assert "760 true keys" in tuning and "Astra" in tuning and "Opinion by: Codex" in tuning
    assert "results/p2/rule22.md" in tuning and "results/p2/rule22.json" in tuning
    opinions = part_of(got, "astra")
    assert "Base: the first whole cell Built by: Fable. Opinion by: nobody yet. Not yet checked." in opinions
    assert "Astra designed the rule. A Codex session checked this recount" in opinions
    assert "It agrees with both sets of counts" in opinions and "cause of their difference is not shown" in opinions


def test_quoted_findings_disclose_the_rule_name_changes(stored: collect.Collected) -> None:
    got = plain(page.build(ROOT, stored))
    assert "In quotations, the names of both rules have been brought up to date for display." in got


def test_each_rule_name_edit_matches_a_stored_quotation(stored: collect.Collected) -> None:
    blocks = []
    for route in ROUTES:
        story = page.Story(ROOT, route, stored, True)
        if route.key not in ("i", "rule22", "v"):
            blocks.extend(b for source in story.texts for _, b in text.lead(source))
        blocks.extend(b for _, opinion in story.opinions for b in opinion)
    expected = [text.current_names(b) for b in blocks]
    for pattern, replacement in text.NAME_EDITS:
        assert any(pattern.search(b) for b in blocks), pattern
        blocks = [pattern.sub(replacement, b) for b in blocks]
    assert blocks == expected


def test_spaces_explains_unavailable_draws() -> None:
    data = records.read(ROOT / "results/i/summary.json")
    latin = next(x for x in data["strata"]["A"]["comparisons"]
                 if (x["family"], x["form"], x["context"]) == ("latin", "raw", "p1"))
    latin["reduction"].update(below=None, reason="19 defined draws of 20")
    got = calculations.spaces(data)
    assert "Latin" in got and "19 defined draws of 20" in got and "None" not in got
    assert "Italian" in got and "79.414%" in got


def test_spaces_explains_a_missing_manuscript_score() -> None:
    data = records.read(ROOT / "results/i/summary.json")
    group = data["strata"]["A"]
    group["manuscript"]["raw"]["scores"]["p1"].update(reduction=None, reason="no fit gaps")
    for comparison in group["comparisons"]:
        comparison["reduction"].update(below=None, reason="no manuscript score")
    got = calculations.spaces(data)
    assert "no fit gaps" in got and "None" not in got and "79.414%" in got
    assert "exceeded" not in got.split("In B")[0]


def test_spaces_keeps_negative_and_zero_gains() -> None:
    data = records.read(ROOT / "results/i/summary.json")
    for group, gain in zip(("A", "B"), (-0.125, 0), strict=True):
        data["strata"][group]["manuscript"]["raw"]["scores"]["p1"]["reduction"] = gain
    got = calculations.spaces(data)
    assert "helped predict" not in got and "-12.500%" in got and "0.000%" in got
    assert "increased" in got and "unchanged" in got


def test_coded_words_shows_the_stored_error_regardless_of_cell_name() -> None:
    rows = {
        "first": {"cell": "nomenclator-latin-5-v2", "error": 0.05, "all": 0.3033, "controls": 20},
        "second": {"cell": "simple-hebrew", "error": 0.125, "all": None, "family": "simple"},
    }
    got = calculations.coded_words({"cells": rows})
    assert "nomenclator-latin-5-v2 (5% copying error) averaged 30.33%" in got
    assert "simple-hebrew (12.5% copying error) had no codes" in got


def test_coded_words_keeps_every_run_even_when_names_repeat() -> None:
    data = records.read(ROOT / "results/c/coded_words.json")
    rows = data["cells"]
    first = "20261217T085349Z-nomenclator-hebrew-5-e02f"
    rows["second"] = rows[first] | {"run": "second", "all": 0.42}
    rows["extra"] = rows[first] | {"run": "extra", "cell": "new-cell", "all": 0.08}
    got = calculations.coded_words(data)
    assert got == calculations.coded_words({"cells": dict(reversed(rows.items()))})
    assert f"({first})" in got and "(second)" in got
    assert "54.70%" in got and "42.00%" in got and "new-cell" in got and "8.00%" in got
    assert "simple-arabic-5" in got and "simple-hebrew-5" in got


@pytest.mark.parametrize("group", ["calibration", "negative_check"])
def test_tuning_uses_each_negative_groups_actual_size(group: str) -> None:
    data = records.read(ROOT / "results/p2/rule22.json")
    data[group]["rows"].pop()
    got = calculations.tuning(data)
    calibration, check = (31, 32) if group == "calibration" else (32, 31)
    assert f"0 of {calibration} in calibration and 0 of {check} in the check" in got
    assert "two groups of 32" not in got


def test_the_four_summaries_follow_the_source_values(tmp_path: Path) -> None:
    for source, field, value, expected in (
        ("i/summary.json", ["strata", "A", "manuscript", "raw", "scores", "p1", "reduction"], 0.125, "12.500%"),
        ("c/coded_words.json", ["cells", "20261217T085349Z-nomenclator-hebrew-5-e02f", "all"], 0.42, "42.00%"),
        ("c/checks.json", ["hebrew_56", "by_rule", "2.1", "stored_keys", "read"], 13, "13 to 5"),
        ("p2/rule22.json", ["true_grid", "rows", 0, -2], False, "189, 186, 62 and 2"),
    ):
        data = records.read(ROOT / "results" / source)
        here = data
        for k in field[:-1]:
            here = here[k]
        here[field[-1]] = value
        at = tmp_path / "results" / source
        at.parent.mkdir(exist_ok=True, parents=True)
        at.write_text(json.dumps(data), encoding="utf-8")
        assert expected in page.build(tmp_path, EMPTY)


def test_judge_cli_imports_without_the_results_checkout() -> None:
    """The package includes arena alone. Only a report with the tuning table needs its recount code."""
    subprocess.run([sys.executable, "-c", "import sys; sys.modules['results'] = None; import arena.__main__"],
                   cwd=ROOT, check=True)
