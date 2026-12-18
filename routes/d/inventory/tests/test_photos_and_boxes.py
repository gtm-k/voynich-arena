"""Which photos are used, how fold-outs become panels, and how replies become boxes. No real photo is read."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from arena.models import check_reply
from routes.d.inventory import boxes, detect, photos
from routes.d.inventory.photos import Panel

ROOT = Path(__file__).resolve().parents[4]


def table(root: Path, pages: str, images: str) -> None:
    (root / "data").mkdir()
    (root / "data/sheets.csv").write_text("page,section,use\n" + pages)
    (root / "data/image_pages.csv").write_text("image,label,status,pages,candidates\n" + images)


def test_only_photos_whose_every_page_is_open(tmp_path: Path) -> None:
    table(tmp_path, "a,H,open\nb,H,reserve\nc,P,open\nd,S,open\ne,Z,open\n",
          "1,x,known,a,a\n2,x,known,a b,a b\n3,x,panel not settled,,c b\n4,x,known,d,d\n5,x,known,e,e\n"
          "6,x,known,a c,a c\n7,x,no-page,,\n")
    got = photos.select(tmp_path)
    assert [(p.name, p.kind, p.settled) for p in got] == [("1", "herbal", True), ("5", "zodiac", True),
                                                          ("6", "mixed", True)]


def test_real_list_is_open_and_holds_the_three_sections() -> None:
    got = photos.select(ROOT)
    assert {p.kind for p in got} == {"herbal", "pharma", "zodiac", "mixed"}
    assert len({p.name for p in got}) == len(got)


def test_panels_overlap_and_cover_the_photo() -> None:
    assert photos.panels("x", 2700, 3700) == [Panel("x", 0.0, 1.0)]
    got = photos.panels("x", 9000, 3700)
    assert got[0].left == 0 and got[-1].right == pytest.approx(1)
    assert all(a.right > b.left for a, b in zip(got, got[1:], strict=False)) and len(got) == 3


def test_panel_file_has_no_page_name_and_no_metadata(tmp_path: Path) -> None:
    marks: dict[str, Any] = {"exif": b"Exif\x00\x00secret", "comment": b"secret"}
    Image.new("RGB", (800, 400), "white").save(tmp_path / "001_secret.jpg", **marks)
    job = detect.job("run", [Panel("001_secret", 0.0, 0.5)], tmp_path)
    folder = tmp_path / "in"
    folder.mkdir()
    assert job.fill(folder) == ["image_1.jpg"]
    assert b"secret" not in (folder / "image_1.jpg").read_bytes() and "secret" not in job.prompt


def test_boxes_of_a_panel_become_boxes_of_the_photo() -> None:
    got = boxes.to_photo(Panel("x", 0.5, 1.0), [{"kind": "jar", "box": [0.0, 0.1, 0.5, 0.2]}])
    assert got[0].box == pytest.approx((0.5, 0.1, 0.75, 0.2))


def test_an_object_on_two_panels_is_kept_once_and_whole() -> None:
    left, right = Panel("x", 0.0, 0.6), Panel("x", 0.4, 1.0)
    cut, whole = boxes.Box("jar", (0.5, 0.1, 0.6, 0.2)), boxes.Box("jar", (0.5, 0.1, 0.7, 0.2))
    other = boxes.Box("jar", (0.1, 0.1, 0.2, 0.2))
    assert set(boxes.merge_drawings([(left, [cut, other]), (right, [whole])])) == {whole, other}


def test_overlapping_drawings_of_one_panel_are_all_kept() -> None:
    a, b = boxes.Box("leaf", (0.1, 0.1, 0.5, 0.5)), boxes.Box("leaf", (0.2, 0.2, 0.5, 0.5))
    assert len(boxes.merge_drawings([(Panel("x", 0, 1), [a, b])])) == 2
    assert len(boxes.merge_drawings([(Panel("x", 0, 0.6), [a, b]), (Panel("x", 0.55, 1), [])])) == 2


def test_an_object_cut_in_both_panels_becomes_one_box() -> None:
    a, b = boxes.Box("leaf", (0.2, 0.1, 0.6, 0.5)), boxes.Box("leaf", (0.4, 0.1, 0.8, 0.5))
    assert boxes.merge_drawings([(Panel("x", 0, 0.6), [a]), (Panel("x", 0.4, 1), [b])]) == [
        boxes.Box("leaf", (0.2, 0.1, 0.8, 0.5))]


GOOD = {"images": [{"image": 1, "drawings": [], "writing": [{"kind": "text", "box": [0.1, 0.1, 0.2, 0.2]}]}],
        "complete": True}


def test_a_panel_without_a_usable_reply_leaves_its_photo_out() -> None:
    plan = {"a": {"panels": [["p", 0.0, 0.6]]}, "b": {"panels": [["p", 0.4, 1.0]]}, "c": {"panels": [["q", 0.0, 1.0]]}}
    found, missing = detect.collect(plan, {"a": GOOD, "b": None, "c": GOOD})
    assert missing == ["p"] and list(found) == ["q"]


def test_wrong_image_order_or_an_empty_box_is_a_fault() -> None:
    assert boxes.order_faults(GOOD) == []
    bad = {"images": [{"image": 1, "drawings": [], "writing": [{"kind": "text", "box": [0.2, 0.1, 0.2, 0.2]}]}]}
    assert boxes.order_faults(bad)
    assert boxes.order_faults({"images": [{"image": 2, "drawings": [], "writing": []}]})


def test_schema_takes_the_example_of_the_prompt_and_refuses_pixels() -> None:
    example = boxes.PROMPT.format(count=1).split("nothing else:\n")[1].split('"images" has')[0]
    assert check_reply(example, boxes.schema(1))[1] == []
    assert check_reply(example.replace("0.4]", "400]"), boxes.schema(1))[1]


def test_group_size_is_part_of_the_run_id(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(detect, "all_panels", lambda _, chosen: [Panel(p.name, 0.0, 1.0) for p in chosen])
    one, two = detect.all_jobs(Path("x"), 1), detect.all_jobs(Path("x"), 2)
    assert not {j.run_id for j in one} & {j.run_id for j in two}
    assert len(one) == len({j.run_id for j in one})
