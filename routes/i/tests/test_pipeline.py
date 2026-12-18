"""Exercise the report on invented lines, without scoring any manuscript text."""
from __future__ import annotations

import csv
import json
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pytest

from routes.g.text import load
from routes.i import lines, run
from routes.i.checks import checks, encode
from routes.i.families import DRAWS, FAMILIES, NATIVE
from routes.i.lines import ROOT, Line, Text, layout
from routes.i.report import comparisons, family_table


def test_layout_refuses_wrong_count_and_other_sheet(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = load(ROOT)
    keep = [x for x in rows if x.language in ("A", "B")]
    monkeypatch.setattr(lines, "load", lambda _: keep[1:])
    with pytest.raises(ValueError, match="layout"):
        layout()
    wrong = replace(keep[0], sheet="other")
    monkeypatch.setattr(lines, "load", lambda _: [wrong, *keep[1:]])
    with pytest.raises(ValueError, match="open page"):
        layout()


def test_every_used_sheet_is_open() -> None:
    with (ROOT / "data/sheets.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for text in layout().values():
        for split, part in [("fit", text.fit), ("validation", text.validation)]:
            used = {x.sheet for x in part}
            records = {(r["page"], r["sheet"]) for r in rows if r["use"] == "open" and r["split"] == split}
            assert {(x.page, x.sheet) for x in part} <= records
            assert all(r["use"] == "open" for r in rows if r["sheet"] in used)


def test_end_to_end_on_invented_lines(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    text = Text((Line.words(("aba", "baa", "a"), "x"), Line.words(("aa", "aba", "ba"), "y")),
                (Line.words(("aba", "bab", "aaaa"), "v"), Line.words(("ba", "ab", "a"), "w")))
    monkeypatch.setattr(run, "layout", lambda: {"A": text, "B": text})
    (tmp_path / "checks.json").write_text(encode(checks()), encoding="utf-8")
    (tmp_path / "README.md").write_text("test", encoding="utf-8")
    run.execute(tmp_path)
    rows = [json.loads(row) for row in (tmp_path / "draws.jsonl").read_text(encoding="utf-8").splitlines()]
    groups = Counter((row["stratum"], row["family"], row["form"]) for row in rows)
    assert len(groups) == 2 * (len(NATIVE) + 2 * (len(FAMILIES) - len(NATIVE)))
    assert set(groups.values()) == {DRAWS}
    assert all((row["source_start"] is not None) == (row["family"] in NATIVE) for row in rows)
    assert len({row["seed"] for row in rows}) == 2 * DRAWS * (len(FAMILIES) + 1)
    for row in rows:
        assert len(row["fit"]["lengths"]) == len(row["validation"]["lengths"]) == 2
        for part in ("fit", "validation"):
            info = row[part]["counts"]
            assert info["gaps"] == sum(row[part]["lengths"]) - 2
            assert info["eligible"] + info["excluded"] == info["gaps"]
    summary = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))
    report = (tmp_path / "findings.md").read_text(encoding="utf-8")
    assert report.index("Feaster") < report.index("Open paragraph") < report.index("What this does not show")
    assert "0.980" in report and "71.9%" in report
    assert len(summary["strata"]["A"]["comparisons"]) == 4 * len(FAMILIES)
    missing = comparisons(summary["strata"]["A"]["manuscript"], [])
    explanation = "\n".join(family_table("A", missing))
    assert "No comparison with known word ends available." in explanation and "exceeded" not in explanation
    with pytest.raises(ValueError, match="output exists"):
        run.execute(tmp_path)


def test_a_family_that_cannot_change_is_missing_and_named() -> None:
    rows = tuple(Line.words(("ab", "ba"), s) for s in ("x", "y"))
    text = Text(rows, rows)
    made = [x for x in run.families("A", text) if x["family"] == "shuffled"]
    assert len(made) == 2 * DRAWS and all("uninformative" in x["missing"] for x in made)
    manuscript = {form: run.describe(text.form(form), 1) for form in ("raw", "composite")}
    told = "\n".join(family_table("A", [x for x in comparisons(manuscript, made) if x["family"] == "shuffled"]))
    assert "comparison with shuffled lengths (raw EVA) is missing" in told and "uninformative" in told
    assert "from shuffled" not in told
