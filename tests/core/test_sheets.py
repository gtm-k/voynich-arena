from __future__ import annotations

from pathlib import Path

import pytest

from arena.core import sheets
from arena.core.sheets import PageInfo


def info(page: str, sheet: str, words: int, section: str = "H", language: str = "A") -> PageInfo:
    return PageInfo(page, sheet, section, language, words)


def order(ids: list[str]) -> list[str]:
    return sorted(ids, key=sheets.reserve_key)


def test_reserve_key_is_the_contract_hash() -> None:
    import hashlib
    assert sheets.reserve_key("A1") == hashlib.sha256(b"voynich-arena-v1:A1").hexdigest()
    assert sheets.split_key("A1") == hashlib.sha256(b"voynich-split-v1:A1").hexdigest()


def test_takes_sheets_in_hash_order_up_to_a_quarter() -> None:
    ids = order(["A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8"])
    got = sheets.draw_reserve([info(f"f{i}r", s, 100) for i, s in enumerate(ids)], pilot=())
    assert got == set(ids[:2])                       # exactly 25% is allowed


def test_first_sheet_too_large_is_passed_over() -> None:
    ids = order(["A1", "A2", "A3", "A4"])
    size = dict(zip(ids, [500, 100, 300, 100], strict=True))
    got = sheets.draw_reserve([info(f"f{i}r", s, size[s]) for i, s in enumerate(ids)], pilot=())
    assert got == {ids[1], ids[3]}                   # 500 too large, 100 fits, 300 does not, 100 fits


def test_single_sheet_stratum_has_no_reserve() -> None:
    assert sheets.draw_reserve([info("f1r", "A1", 100), info("f2r", "B1", 5, "Z")], pilot=()) == set()


def test_pilot_sheet_is_never_taken_but_counts() -> None:
    ids = order(["A1", "A2", "A3"])
    infos = [info("f1r", ids[0], 200), info("f2r", ids[1], 100), info("f3r", ids[2], 100)]
    assert sheets.draw_reserve(infos, pilot=("f1r",)) == {ids[1]}      # 100 of 400, total holds the pilot


def test_unknown_pilot_page_is_an_error() -> None:
    with pytest.raises(sheets.SheetError):
        sheets.draw_reserve([info("f1r", "A1", 1)], pilot=("f999r",))


def test_stratum_is_the_pair_with_most_words() -> None:
    infos = [info("f1r", "A1", 10, "T", "A"), info("f1v", "A1", 11, "H", "A")]
    assert sheets.strata(infos) == {"A1": "H/A"}


def test_stratum_tie_takes_the_alphabetically_first() -> None:
    infos = [info("f1r", "A1", 10, "T", "B"), info("f1v", "A1", 10, "H", "B"), info("f2r", "A1", 10, "H", "A")]
    assert sheets.strata(infos) == {"A1": "H/A"}


def test_missing_language_is_a_dash(project: Path) -> None:
    infos = {i.page: i for i in sheets.page_infos(project / "data/transliteration/ZL3b-n.txt")}
    assert infos["f71r"].language == "-"
    assert infos["f71r"].sheet == "K1"


def test_missing_sheet_value_is_an_error(project: Path) -> None:
    p = project / "data/transliteration/ZL3b-n.txt"
    p.write_text(p.read_text(encoding="utf-8").replace("$Q=K ", ""), encoding="utf-8")
    with pytest.raises(sheets.SheetError):
        sheets.page_infos(p)


def test_validation_split_is_30_percent_of_open_sheets_in_each_stratum() -> None:
    ids = [f"A{i}" for i in range(10)]
    got = sheets.draw_validation(dict.fromkeys(ids, "H/A"), reserved={"A0"})
    assert got == set(sorted((i for i in ids if i != "A0"), key=sheets.split_key)[:3])   # 2.7 rounds to 3
    assert sheets.draw_validation({"A1": "Z/-"}, reserved=set()) == set()


def build(project: Path) -> list[sheets.SheetRow]:
    return sheets.build_rows(project, pilot=("f4v",))


def test_rows_map_names_and_same_result_twice(project: Path, tmp_path: Path) -> None:
    rows = build(project)
    by = {r.page: r for r in rows}
    assert by["fRos"].it2a == "-" and by["fRos"].gc2a == "fRos"
    assert by["f116v"].gc2a == "-"
    assert by["f70v1"].images == "011_70v-part 012_70v-part"
    assert by["f4r"].use == "open" == by["f4v"].use
    sheets.write_rows(tmp_path / "a.csv", rows)
    sheets.write_rows(tmp_path / "b.csv", build(project))
    assert (tmp_path / "a.csv").read_bytes() == (tmp_path / "b.csv").read_bytes()
    assert b"\r" not in (tmp_path / "a.csv").read_bytes()
    assert sheets.read_rows(tmp_path / "a.csv") == rows


def test_split_is_empty_for_reserve_sheets(project: Path) -> None:
    rows = build(project)
    assert any(r.use == "reserve" for r in rows)
    assert all((r.split == "-") == (r.use == "reserve") for r in rows)


@pytest.mark.parametrize("name", ["IT2a-n.txt", "GC2a-n.txt"])
def test_unknown_page_name_is_an_error(project: Path, name: str) -> None:
    p = project / "data/transliteration" / name
    p.write_text(p.read_text(encoding="utf-8").replace("<f2r", "<f2x"), encoding="utf-8")
    with pytest.raises(sheets.SheetError):
        build(project)


def test_page_lost_from_another_file_is_an_error(project: Path) -> None:
    p = project / "data/transliteration/IT2a-n.txt"
    p.write_text("\n".join(x for x in p.read_text(encoding="utf-8").split("\n") if "f2r" not in x), encoding="utf-8")
    with pytest.raises(sheets.SheetError):
        build(project)


def test_photo_label_without_a_page_is_an_error(project: Path) -> None:
    p = project / "data/yale-manifest.json"
    p.write_text(p.read_text(encoding="utf-8").replace('"3r"', '"33r"'), encoding="utf-8")
    with pytest.raises(sheets.SheetError, match="33r"):
        build(project)


def test_photo_label_with_one_unknown_side_is_an_error(project: Path) -> None:
    p = project / "data/yale-manifest.json"
    p.write_text(p.read_text(encoding="utf-8").replace('"3r"', '"3r and 999r"'), encoding="utf-8")
    with pytest.raises(sheets.SheetError, match="999r"):
        build(project)
