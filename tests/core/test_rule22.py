"""The stored evidence of rule 2.2 (results/p2): the recount, the reading of the fields, the replay and the files."""
from __future__ import annotations

import copy
import json
import os
import re
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from results.p2 import rule22

ROOT = Path(rule22.__file__).resolve().parents[2]
PRIVATE = Path(os.environ.get("RULE22_EVIDENCE", ""))      # the private evidence file; the test is skipped without it
NO_TRACE = r"[A-Za-z]:[/\\]|/Users/|/home/"


@pytest.fixture(scope="module")
def data() -> dict[str, Any]:
    return rule22.read()


@pytest.fixture(scope="module")
def kept() -> dict[str, Any]:
    return dict(json.loads(rule22.EVIDENCE.read_text(encoding="utf-8")))


def test_the_recount_gives_the_historical_counts_and_those_of_the_frozen_judge(data: dict[str, Any]) -> None:
    counts = rule22.by_error(data)
    assert [c["keys"] for c in counts.values()] == [190, 190, 190, 190]
    assert [c["2.2"] for c in counts.values()] == [190, 186, 62, 2]
    assert [c["2.1"] for c in counts.values()] == [190, 190, 127, 100]
    assert [c["2.2 now"] for c in counts.values()] == [190, 187, 62, 2]
    assert [c["2.1 now"] for c in counts.values()] == [190, 190, 127, 102]
    guide = (ROOT / "GUIDE.md").read_text(encoding="utf-8")
    assert re.search(r"190,\s+186,\s+62\s+and\s+2 of 190", guide)
    assert re.search(r"190,\s+187,\s+62\s+and\s+2", guide) and re.search(r"190,\s+190,\s+127\s+and\s+102", guide)


def test_the_family_and_language_tables_add_up_to_the_error_table(data: dict[str, Any]) -> None:
    for rule in ("2.2", "2.1"):
        for split, names, size in ((rule22.by_family, rule22.FAMILIES, 38), (rule22.by_language, rule22.LANGUAGES, 0)):
            table = split(data, rule)
            assert set(table) == set(names)
            if size:
                assert all(n == size for row in table.values() for _, n in row.values())
            for e, c in rule22.by_error(data).items():
                assert sum(row[e][0] for row in table.values()) == c[rule]


def test_latin_has_20_keys_in_each_cell_and_the_other_languages_6(data: dict[str, Any]) -> None:
    table = rule22.by_language(data, "2.2")
    assert {name: {n for _, n in row.values()} for name, row in table.items()} == {
        "german": {30}, "italian": {30}, "latin": {100}, "latin_abbr": {30}}
    cells = Counter((r["language"], r["family"], r["error"]) for r in rule22.rows_of(data, "true_grid"))
    assert {k[0]: v for k, v in cells.items()} == {"german": 6, "italian": 6, "latin": 20, "latin_abbr": 6}
    guide = (ROOT / "GUIDE.md").read_text(encoding="utf-8")
    assert re.search(r"Latin\s+gives\s+20\s+of\s+the\s+38", guide)


def test_the_odd_seeds_are_the_seed_of_a_missing_key_plus_20(data: dict[str, Any]) -> None:
    rows = rule22.rows_of(data, "true_grid")
    have = {(r["language"], r["family"], r["error"], r["seed"]) for r in rows}
    odd = [r for r in rows if r["seed"] in (321, 325, 326, 327, 328, 338)]
    assert len(odd) == 11 and {r["seed"] for r in odd} == {321, 325, 326, 327, 328, 338}
    for r in odd:
        assert (r["language"], r["family"], r["error"], r["seed"] - 20) not in have


def test_texts_without_meaning(data: dict[str, Any]) -> None:
    assert rule22.texts(data) == {"calibration": {"texts": 32, "2.2": 0, "2.1": 24},
                                  "negative_check": {"texts": 32, "2.2": 0, "2.1": 23}}


def test_the_files_have_their_origin_and_no_trace_of_this_computer(data: dict[str, Any]) -> None:
    for name in ("rule22.json", "rule22-evidence.json"):
        text = (ROOT / "results" / "p2" / name).read_text(encoding="utf-8")
        assert not re.search(NO_TRACE, text), name
    origin = data["provenance"]
    assert origin["sha256"] == rule22.SOURCE_SHA256
    assert origin["sha256"].startswith("2733d086908fb4831ea8af87") and origin["sha256"].endswith("c694a8")
    assert (origin["fixed"], origin["designed_by"]) == ("2026-12-17 01:06", "gpt-6.3-astra")
    assert (ROOT / "results" / "p2" / "rule22.json").read_text(encoding="utf-8") == rule22.dump(data)
    assert rule22.EVIDENCE.read_text(encoding="utf-8") == rule22.dump_evidence(json.loads(
        rule22.EVIDENCE.read_text(encoding="utf-8")))


def test_the_decisions_are_those_of_the_kept_evidence(data: dict[str, Any], kept: dict[str, Any]) -> None:
    made = rule22.make(kept)
    assert {k: v for k, v in data.items() if k in made} == made
    assert set(data) - set(made) == {"frozen_judge", "pin_check"}


@pytest.mark.skipif(not PRIVATE.is_file(), reason="set RULE22_EVIDENCE to the private evidence file to run this test")
def test_the_kept_evidence_is_the_part_of_the_private_file_that_it_says(kept: dict[str, Any]) -> None:
    assert rule22.extract(PRIVATE) == kept


def test_the_reading_of_the_fields_holds_in_the_kept_rows(kept: dict[str, Any]) -> None:
    rule22.check_gains(kept["batches"])
    for row in kept["batches"]["true_grid"]:
        value = row["vals"][0]
        assert value["lang"] == row["lang"] == row["gb_winner"] == row["s21_winner"]
        assert abs(value["gb"] - (value["f"] - value["t22"])) < 1e-9
        assert abs(value["s21"] - (value["f"] - value["t"])) < 1e-9


def test_the_three_keys_that_differ_and_the_cause(data: dict[str, Any]) -> None:
    found = rule22.differing_keys(data)
    assert [(r["language"], r["family"], r["error"], r["seed"]) for r in found] == [
        ("german", "nomenclator", 0.56, 306), ("latin_abbr", "simple", 0.56, 304),
        ("latin_abbr", "verbose_free", 0.05, 306)]
    check = data["pin_check"]
    assert all(all(files.values()) for name, files in check.items() if name in ("italian", "latin"))
    assert not any(check["latin_abbr"].values()) and not check["german"]["model.npz"]
    assert check == rule22.pin_check(json.loads(rule22.EVIDENCE.read_text(encoding="utf-8"))["pin"])


def test_the_replay_with_the_frozen_judge_is_the_stored_one(data: dict[str, Any], kept: dict[str, Any]) -> None:
    rows = kept["batches"]["true_grid"]
    grid = rule22.grid_rows(data)
    differing = {i for i, r in enumerate(grid) if (r["d_2_2"], r["d_2_1"]) != (r["now_2_2"], r["now_2_1"])}
    picked = sorted(differing | set(range(5, 760, 47)))
    stored = rule22.rows_of(data, "frozen_judge")
    assert [rule22.replay([rows[i]])[0] for i in picked] == [[stored[i]["d_2_2"], stored[i]["d_2_1"]] for i in picked]


def evidence() -> dict[str, Any]:
    """A small made-up evidence file in the shape of the real one."""
    def value(gain22: float, gain21: float) -> dict[str, Any]:
        return {"lang": "latin", "n": 9000, "f": -3.0, "t": -3.0 - gain21, "s21": gain21, "t22": -3.0 - gain22,
                "gb": gain22, "ok": True, "fails": []}

    def row(group: str, d22: bool, d21: bool) -> dict[str, Any]:
        return {"group": group, "lang": "latin", "family": "simple", "layout": "A", "err": 0.37, "seed": 301,
                "vals": [value(0.5 if d22 else -0.5, 0.5 if d21 else -0.5)],
                "gb_winner": "latin", "gb_D": d22, "s21_winner": "latin", "s21_D": d21}
    return {"key": {"gb": "gain over whole output frequencies (proposed 2.2)", "s21": "F minus T in 2.1",
                    "t": "T in 2.1", "ok": "passes conditions 2 to 4", "fails": "failed condition numbers in 2.1"},
            "batches": {"true_grid": [row("true", False, True), row("true", True, True)],
                        "calibration": [row("twin", False, True)], "negative_check": [row("copying", False, False)]}}


def test_make_reads_the_two_rules_from_the_right_fields() -> None:
    made = rule22.make(rule22.extract_from(evidence(), "0" * 64))
    assert [r[-2:] for r in made["true_grid"]["rows"]] == [[False, True], [True, True]]
    assert rule22.by_error(made)[0.37]["2.2"] == 1 and rule22.by_error(made)[0.37]["2.1"] == 2


def test_extract_refuses_a_file_whose_fields_are_not_what_the_recount_relies_on() -> None:
    swapped = copy.deepcopy(evidence())
    swapped["key"]["gb"], swapped["key"]["s21"] = swapped["key"]["s21"], swapped["key"]["gb"]
    with pytest.raises(ValueError, match="name gb"):
        rule22.extract_from(swapped, "0" * 64)
    broken = copy.deepcopy(evidence())
    broken["batches"]["true_grid"][0]["vals"][0]["gb"] += 1.0
    with pytest.raises(ValueError, match="not F minus"):
        rule22.extract_from(broken, "0" * 64)


def test_extract_refuses_a_file_with_another_hash(tmp_path: Path) -> None:
    other = tmp_path / "evidence.json"
    other.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="not the evidence file"):
        rule22.extract(other)
