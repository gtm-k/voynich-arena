"""Trials whose truth comes from their making, the line choice of the space audit, and the counts."""
from __future__ import annotations

import random
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from arena.core.ivtff import Line, Page, read_pages
from arena.models import schema_faults
from routes.d.inventory import calibrate, counts, spaces
from routes.d.inventory.photos import Photo, select

ROOT = Path(__file__).resolve().parents[4]


def crops() -> tuple[list[dict[str, Any]], dict[str, tuple[str, ...]], dict[str, Any]]:
    box = [20, 20, 180, 220]
    rows: list[dict[str, Any]] = [{"id": f"{kind}-{n}", "kind": kind, "photo": f"photo{n % 12}", "pixels": box}
                                  for kind in calibrate.KINDS for n in range(60)]
    # photo0 and photo1 may show the same page.
    pages: dict[str, tuple[str, ...]] = {f"photo{n}": (f"page{max(n, 1)}",) for n in range(12)}
    rng = np.random.default_rng(0)
    return rows, pages, {str(r["id"]): rng.random(193) for r in rows}


def test_sixty_trials_twenty_of_each_truth() -> None:
    trials = calibrate.plan(*crops(), seed=7)
    assert Counter(t["truth"] for t in trials) == {"same": 20, "near": 20, "none": 20}
    assert len({t["query"] for t in trials}) == 60


def test_truth_follows_from_the_making() -> None:
    rows, pages, looks = crops()
    entry = {r["id"]: r for r in rows}
    for t in calibrate.plan(rows, pages, looks, seed=7):
        kinds = {entry[c]["kind"] for c in t["candidates"]}
        assert len(set(t["candidates"])) == 4
        assert (t["match"] > 0) == (t["truth"] == "same")
        if t["match"]:
            assert t["candidates"][t["match"] - 1] == t["query"]
        assert kinds == {t["kind"]} if t["truth"] != "none" else t["kind"] not in kinds


def test_no_wrong_candidate_comes_from_a_photo_of_the_same_page() -> None:
    rows, pages, looks = crops()
    entry = {str(r["id"]): r for r in rows}
    for t in calibrate.plan(rows, pages, looks, seed=7):
        own = set(pages[str(entry[t["query"]]["photo"])])
        assert all(not own & set(pages[str(entry[c]["photo"])]) for c in t["candidates"] if c != t["query"])


def test_the_place_of_the_match_varies() -> None:
    assert len({t["match"] for t in calibrate.plan(*crops(), seed=7) if t["match"]}) == 4


def test_two_cuts_of_one_object_differ() -> None:
    rng = random.Random(1)
    a, b = (calibrate.window([100, 100, 300, 400], "plant_part", rng, (1000, 1000)) for _ in range(2))
    assert a != b and a[2] > a[0] and a[3] > a[1]


def test_trial_files_have_the_same_name_pattern_and_size(tmp_path: Path) -> None:
    rows, pages, looks = crops()
    trials = calibrate.plan(rows, pages, looks, seed=7)[:12]
    masked = {p: np.random.default_rng(1).integers(0, 255, (300, 300, 3), dtype=np.uint8) for p in pages}
    calibrate.build(trials, rows, masked, tmp_path, 7)
    files = sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*.png"))
    assert files[0] == "calibration-1/image_01.png" and files[-1] == "calibration-2/image_02.png" and len(files) == 12


def test_score_counts_a_wrong_number_against_precision() -> None:
    trials = [{"truth": "same", "match": 2}, {"truth": "same", "match": 1}, {"truth": "near", "match": 0},
              {"truth": "none", "match": 0}]
    got = calibrate.score(trials, [2, 3, 1, 0])
    assert got["right"] == 1 and got["precision"] == pytest.approx(1 / 3) and got["recall"] == 0.5
    assert got["false_by_truth"] == {"same": 1, "near": 1, "none": 0} and not got["qualified"]


def test_a_model_with_no_positive_answer_does_not_qualify() -> None:
    got = calibrate.score([{"truth": "same", "match": 2}], [0])
    assert got["precision"] is None and got["qualified"] is False


def test_split_keeps_the_kind_of_each_space() -> None:
    assert spaces.split("<%>daiin.ch[o:a]l,dy<->ok<!note>.s@152;<$>") == (
        ("daiin", "chol", "dy", "ok", "s?"), ("certain", "uncertain", "drawing", "certain"))


def herbal(words: str = "okal.daiin,chol.chor") -> tuple[list[Page], list[Photo]]:
    lines = [Line("f1r", "1", "@", "L0", "x.y.z.w"), *(Line("f1r", str(n), "+", "P0", words) for n in range(2, 60))]
    return [Page("f1r", {"I": "H"}, lines)], [Photo("001", ("f1r",), True, "herbal")]


def test_lines_are_chosen_by_hash_from_paragraphs_only() -> None:
    pages, photo = herbal()
    got = spaces.choose(pages, photo)
    assert len(got) == 40 and got == spaces.choose(pages, photo) and [c.num for c in got] != sorted(c.num for c in got)
    assert all(int(c.num) == c.ordinal + 1 for c in got)      # the label line before them does not count
    assert spaces.choose(pages, [Photo("001", ("f1r",), False, "herbal")]) == []


def test_real_choice_holds_forty_open_herbal_lines() -> None:
    got = spaces.choose(read_pages(ROOT / "data/open/text/ZL3b-n.txt"), select(ROOT))
    assert len(got) == 40 and len({(c.page, c.num) for c in got}) == 40


def test_the_prompt_does_not_tell_which_space_is_uncertain() -> None:
    (c, *_), (d, *_) = (spaces.choose(*herbal(w)) for w in ("okal.daiin,chol.chor", "okal,daiin.chol.chor"))
    assert spaces.prompt([c]) == spaces.prompt([d]) and c.junctions != d.junctions


def answer(c: spaces.Chosen) -> dict[str, object]:
    return {"image": 1, "found": True, "top": 0.1, "bottom": 0.12,
            "word_gaps": [{"after": n, "left": 0.1 * n, "right": 0.1 * n + 0.02} for n in range(1, len(c.words))],
            "inner_gaps": [{"word": w, "left": 0.5, "right": 0.505} for w in spaces.inside(c)]}


def test_gap_over_height_by_kind() -> None:
    c = spaces.choose(*herbal())[0]
    reply = {"lines": [answer(c)], "complete": True}
    assert schema_faults(reply, spaces.schema(1)) == []
    row = spaces.measure(c, answer(c), (1000, 1000))
    assert row["ok"] and [g["kind"] for g in row["gaps"][:3]] == list(c.junctions)
    assert row["gaps"][0]["ratio"] == pytest.approx(1.0)
    got = spaces.summary([row])
    assert got["certain"]["gaps"] == 2 and got["uncertain"]["gaps"] == 1
    assert got["inside"]["median"] == pytest.approx(0.25)


def test_ink_check_tells_a_true_gap_from_a_wrong_place() -> None:
    picture = np.full((100, 100, 3), 200, dtype=np.uint8)
    picture[40:60, 10:30] = picture[40:60, 50:90] = 20
    right = {"top": 0.4, "bottom": 0.6, "word_gaps": [{"left": 0.3, "right": 0.5}, {"left": 0.9, "right": 0.95}]}
    assert spaces.ink_shares(picture, right, ["certain"] * 2) == (0.0, 1.0)
    wrong = {"top": 0.4, "bottom": 0.6, "word_gaps": [{"left": 0.1, "right": 0.3}, {"left": 0.9, "right": 0.95}]}
    assert spaces.ink_shares(picture, wrong, ["certain"] * 2)[0] > 0.5
    assert spaces.ink_shares(picture, wrong, ["drawing", "certain"])[0] == 0      # paint over a drawing does not count


def test_checked_lines_have_blank_gaps_and_a_usual_height() -> None:
    row: dict[str, Any] = {"ok": True, "height_px": 24.0, "ink_in_gaps": 0.01, "ink_between_gaps": 0.3}
    rows = [row, row, row, {**row, "height_px": 120.0}, {**row, "ink_in_gaps": 0.2}, {"ok": False}]
    assert len(spaces.checked(rows)) == 3 and spaces.checked([]) == []


def test_a_line_with_a_missing_gap_is_reported_and_not_used() -> None:
    c = spaces.choose(*herbal())[0]
    cut = {**answer(c), "word_gaps": []}
    got = spaces.summary([spaces.measure(c, cut, (1000, 1000)), spaces.measure(c, {**cut, "found": False}, (9, 9))])
    assert got["lines_used"] == 0 and len(got["not_used"]) == 1 and got["certain"]["median"] is None


def test_counts_on_small_numbers() -> None:
    assert counts.pairs_across([2, 3, 4]) == 2 * 3 + 2 * 4 + 3 * 4
    assert 10 ** counts.log10_permutations([3, 4]) == pytest.approx(6 * 24)
    assert counts.fewest_matched([5]) == 4 and counts.fewest_matched([4]) is None      # 5*4*3*2 = 120; 4! = 24
    assert counts.fewest_matched([11]) == 2 and counts.fewest_matched([]) is None


def test_groups_join_photos_that_may_show_one_page() -> None:
    got = counts.groups({"1": ("a", "b"), "2": ("c",), "3": ("b", "d")})
    assert sorted(got) == [(["1", "3"], ["a", "b", "d"]), (["2"], ["c"])]


def test_second_count_needs_a_photo_and_a_box() -> None:
    def page(name: str, sign: str, kinds: str) -> Page:
        return Page(name, {"I": sign}, [Line(name, str(n), "@", k, "x") for n, k in enumerate(kinds.split())])
    pages = [page("a", "P", "Lf Lf Lf Lc"), page("b", "P", "Lf Lf"), page("c", "P", "Lf"), page("h", "H", "")]
    boxes = {"1": Counter(plant_part=2, jar=1, label=4), "2": Counter(plant_part=2, label=2), "3": Counter(plant=1)}
    got = counts.photographed(pages, {"1": ("a",), "2": ("b",), "3": ("h",)}, boxes)
    parts = got["pharma_parts"]
    assert parts["objects_with_label_line_and_box_at_most"] == 4 and parts["possible_pairs"] == 4
    assert parts["pairs_part_with_part_on_another_page"] == 2 * 2 and got["pages_without_photo"] == ["c"]
    assert got["fewer_boxes_than_label_lines"] == [{"pages": ["a"], "kind": "plant_part", "boxes": 2, "label_lines": 3}]


def test_source_map_says_unresolved_where_the_page_is_not_certain() -> None:
    def page(name: str, sign: str, kinds: str) -> Page:
        return Page(name, {"I": sign}, [Line(name, str(n), "@", k, "x") for n, k in enumerate(kinds.split(), 1)])
    pages = [page("a", "P", "Lf P0 Lf"), page("b", "P", "Lf"), page("h", "H", "")]
    photos = [Photo("1", ("a",), True, "pharma"), Photo("2", ("a", "b"), False, "pharma"),
              Photo("3", ("b", "h"), False, "mixed")]
    def crop(photo: str, kind: str) -> dict[str, Any]:
        return {"object": f"o{photo}{kind}", "kind": kind, "photo": photo, "box": [0, 0, 1, 1]}
    usable = {"p": crop("1", "plant_part"), "q": crop("1", "plant_part"), "r": crop("1", "plant_part"),
              "s": crop("2", "plant_part"), "t": crop("3", "plant")}
    got = counts.source_map(usable, pages, photos, {"a": "S1", "b": "S2", "h": "S3"})
    assert "ONLY" in got["warning"] and next(iter(got)) == "warning"
    assert got["crops"]["p"]["page"] == "a" and got["crops"]["p"]["label_lines_possible"] == ["a.1", "a.3"]
    assert got["crops"]["p"]["sheets"] == ["S1"]
    assert got["crops"]["s"]["page"] == "unresolved" and got["crops"]["s"]["possible_pages"] == ["a", "b"]
    assert got["crops"]["t"]["page"] == "h"                  # the only herbal page that this photo can show
    parts = got["counts"]["plant_part"]
    assert parts["objects"] == 4 and parts["with_certain_page"] == 3 and parts["of_them_with_label_at_most"] == 2
    assert parts["page_unresolved"] == {"a b": 1}


def hard() -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, tuple[str, ...]]]:
    """Photos with five parts and five figures apart from each other, and one plant each."""
    rows: list[dict[str, Any]] = [
        {"id": f"{kind}-{p}-{n}", "kind": kind, "photo": f"p{p}", "masked_share": 0.9 if n == 4 else 0.2,
         "pixels": [1000 * n, 1000 * k, 1000 * n + 800, 1000 * k + 800]}
        for p in range(24) for k, kind in enumerate(calibrate.KINDS) for n in range(1 if kind == "plant" else 5)]
    pages: dict[str, tuple[str, ...]] = {f"p{p}": (f"page{p}",) for p in range(24)}
    paint = {p: np.array([n, 0, 0]) for n, p in enumerate(pages)}
    return calibrate.plan_hard(rows, pages, paint, 5), rows, pages


def test_set_b_takes_near_misses_from_the_same_photo_where_it_can() -> None:
    trials, rows, _ = hard()
    entry = {r["id"]: r for r in rows}
    assert Counter(t["truth"] for t in trials) == {"same": 20, "near": 20, "none": 20}
    for t in trials:
        photo = entry[t["query"]]["photo"]
        wrong = [entry[c] for c in t["candidates"] if c != t["query"]]
        assert entry[t["query"]]["masked_share"] <= calibrate.MOST_HIDDEN
        assert (t["match"] > 0) == (t["truth"] == "same") and len(set(t["candidates"])) == 4
        if t["kind"] != "plant" and t["truth"] != "none":
            assert {c["photo"] for c in wrong} == {photo}
        if t["kind"] == "plant" and t["truth"] == "near":      # one plant on a photo: the nearest paint colours
            assert max(abs(int(c["photo"][1:]) - int(photo[1:])) for c in wrong) <= 4


def test_near_misses_of_one_photo_do_not_show_the_query() -> None:
    assert calibrate.apart([0, 0, 100, 100], [200, 0, 300, 100])
    assert not calibrate.apart([0, 0, 100, 100], [50, 0, 150, 100])


def test_decoys_cover_15_to_30_percent_in_the_given_colours_and_differ() -> None:
    cut = np.zeros((300, 200, 3), dtype=np.uint8)
    paint = np.array([200, 180, 160], dtype=np.uint8)
    made = [calibrate.decoys(cut, [paint], random.Random(n)) for n in range(40)]
    assert all(0.15 <= share <= 0.30 for _, share in made)
    assert all(share == pytest.approx((out == paint).all(axis=2).mean()) for out, share in made)
    assert (made[0][0] != made[1][0]).any() and cut.max() == 0


def test_a_trial_without_an_answer_bars_the_model() -> None:
    got = calibrate.score([{"truth": "same", "match": 2}, {"truth": "near", "match": 0}], [2, None])
    assert got["no_answer"] == 1 and got["precision"] == 1 and not got["qualified"]


def test_label_lines_are_counted_by_page_and_type_without_text() -> None:
    pages = [Page("a", {"I": "P"}, [Line("a", "1", "@", "Lf", "x"), Line("a", "2", "+", "Lf", "y"),
                                    Line("a", "3", "@", "Lc", "z"), Line("a", "4", "@", "P0", "t")]),
             Page("b", {"I": "S"}, [Line("b", "1", "@", "Lx", "x")]), Page("c", {"I": "H"}, [])]
    assert counts.label_lines(pages) == {"a": {"Lc": 1, "Lf": 2}, "c": {}}
    got = counts.summary(pages, {"photo": Counter(plant_part=3)})
    assert got["pharma_parts"]["possible_pairs"] == 2 and got["boxes_by_kind"] == {"plant_part": 3}
