"""The packets: kinds, shapes, what stays outside, and nothing that tells what a packet is. No key is applied here."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from arena.core.files import sha256
from arena.core.units import LAYOUTS, count, manuscript_unit
from routes.f import folders, packets, run

SALT = "test"


@pytest.fixture(scope="module")
def texts() -> list[packets.Text]:
    return packets.texts(SALT)


def test_twelve_texts_four_of_each_kind(texts: list[packets.Text]) -> None:
    kinds = [t.kind for t in texts]
    assert len(kinds) == 12 and all(kinds.count(k) == 4 for k in set(kinds)) and len(set(kinds)) == 3
    assert len({t.name.split(",")[0] for t in texts if t.kind == packets.CONTROL}) == 4
    assert len({t.name for t in texts if t.kind == packets.NEGATIVE}) == 4


def test_every_judged_part_has_1500_words_and_every_shape_holds_one_of_each_kind(texts: list[packets.Text]) -> None:
    assert all(count(t.judged) >= 1500 for t in texts)
    shapes: dict[tuple[str, int], list[packets.Text]] = {}
    for t in texts:
        shapes.setdefault((t.layout, t.half), []).append(t)
    for same in shapes.values():
        assert len({t.kind for t in same}) == 3
        assert len({tuple(len(x.words) for x in t.solving) for t in same}) == 1


def test_extracts_come_from_the_solving_part_and_are_whole_pages(texts: list[packets.Text]) -> None:
    for layout in LAYOUTS:
        a, b = (t for t in texts if t.kind == packets.EXTRACT and t.layout == layout)
        unit = manuscript_unit(layout)
        assert a.solving + b.solving == unit.solving and a.judged == b.judged == unit.judged
        assert not {x.page for x in a.solving} & {x.page for x in b.solving}


@pytest.mark.parametrize("model", packets.MODELS)
def test_signs_are_new_plain_and_can_be_undone(texts: list[packets.Text], model: str) -> None:
    dealt = packets.packets(SALT, model, texts)
    assert sorted(p.text for p in dealt) == list(range(12)) and [p.number for p in dealt] == list(range(1, 13))
    for p in dealt:
        table = str.maketrans(p.back)
        assert [tuple(w.translate(table) for w in x.words) for x in p.lines] == [x.words for x in texts[p.text].solving]
        assert packets.text_file(p.lines).isascii()


def test_the_models_get_other_orders_and_signs(texts: list[packets.Text]) -> None:
    a, b = (packets.packets(SALT, m, texts) for m in packets.MODELS)
    assert [p.text for p in a] != [p.text for p in b]
    assert all(p.back != next(q for q in b if q.text == p.text).back for p in a)


def test_seeds_are_no_tuning_seeds() -> None:
    assert all(packets.derive(SALT, "x", i) > 999 for i in range(200))


def test_a_folder_holds_the_packet_and_tools_only(texts: list[packets.Text], tmp_path: Path) -> None:
    p = packets.packets(SALT, "astra", texts)[0]
    folders.make(tmp_path / "01", p)
    names = {x.relative_to(tmp_path / "01").as_posix() for x in (tmp_path / "01").rglob("*") if x.is_file()}
    assert names == {*folders.NEEDED, "decode.py", *(f"arena/{x}" for x in folders.DECODER)}
    rows = (tmp_path / "01" / "text.txt").read_text(encoding="utf-8").split("\n")
    assert [r for r in rows if r] == [" ".join(x.words) for x in p.lines]


def test_the_prompt_tells_nothing_of_the_packet(tmp_path: Path) -> None:
    a, b = folders.prompt(tmp_path / "01", "fable"), folders.prompt(tmp_path / "02", "fable")
    assert a.replace("/01", "/02") == b
    for name in folders.NEEDED:
        assert f"{(tmp_path / '01').resolve().as_posix()}/{name}\n" in a
    assert not {"FOLDER", "FILES", "TOOLS"} & set(a.split())


def test_language_tables() -> None:
    tables = folders.language_tables()
    assert set(tables) | {"abstain"} == set(folders.REPLY["properties"]["language"]["enum"])
    assert all(len(t["words"]) == 100 and set(t["letters_in_1000"]) == set(t["alphabet"]) for t in tables.values())
    assert json.loads(json.dumps(tables)) == tables


def test_the_language_file_is_the_one_of_the_stored_packets(tmp_path: Path) -> None:
    stored = json.loads((run.RESULTS / "packets.json").read_text(encoding="utf-8"))["dealt"]
    folders.make(tmp_path / "01", packets.packet(1, 0, packets.negative(0, 1), 1))
    for x in [*stored["astra"], *stored["fable"]]:
        assert sha256(tmp_path / "01" / "languages.json") == x["input_sha256"]["languages.json"]
