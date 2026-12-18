"""Known truth for the sample and the geometry of the picture test. No model is called."""
from __future__ import annotations

from collections import Counter
from typing import Any

import pytest

from routes.g.picture import AFTER, BARE, Y_SPACE, choose, deal, eva, parts, to_page
from routes.g.picture_grade import BEFORE, SIZE, judged, schema, window
from routes.g.restart import FIRST, MARK, SPACE, MarkedLine


def page(name: str, hits: int, spaces: int, bare: int) -> MarkedLine:
    words = ("ykol", *["ytar"] * hits, *["ykain"] * spaces, *["kol"] * bare, "dy")
    kinds = (FIRST, *[MARK] * hits, *[SPACE] * (spaces + bare + 1))
    return MarkedLine(name, name, "H", "A", "1", False, words, kinds)


def test_the_sample_holds_all_hits_and_equal_groups_from_their_pages() -> None:
    lines = [page("p1", 2, 0, 3), page("p2", 1, 4, 3), page("p3", 0, 9, 9)]
    got = choose(lines, 5)
    assert Counter(x["group"] for x in got) == {AFTER: 3, Y_SPACE: 3, BARE: 3}
    assert {x["page"] for x in got} == {"p1", "p2"}
    assert Counter(x["page"] for x in got if x["group"] == BARE) == {"p1": 2, "p2": 1}
    assert [x["number"] for x in got] == list(range(1, 10)) and got == choose(lines, 5)
    assert len({(x["page"], x["word"]) for x in got}) == 9 and all(x["word"] > 1 for x in got)


def test_words_go_back_to_eva_letters() -> None:
    assert eva("yTCdS?\ue0c1") == "ycthchdsh?*"


def test_parts_cover_the_photo_and_boxes_go_back_to_it() -> None:
    cuts = parts((1000, 2000))
    assert len(cuts) == 8 and cuts[0][:2] == (0, 0) and cuts[-1][2:] == (1000, 2000)
    for x, y in ((499, 499), (500, 500), (999, 1999)):
        assert any(a <= x < c and b <= y < d for a, b, c, d in cuts)
    found = {"number": 4, "image": 2, "box": [0.5, 0.25, 0.75, 0.5], "found": True}
    got = to_page(found, {2: ("p", (100, 200, 500, 600))})
    assert got["box"] == [300, 300, 400, 400]


def test_every_page_goes_to_one_call() -> None:
    sample = [{"page": p} for p in "aaaabbbccd"]
    got = deal(sample, 2)
    assert sorted(sum(got, [])) == list("abcd") and {sum(x["page"] in g for x in sample) for g in got} == {5}


def test_every_cut_out_has_the_same_size_and_starts_left_of_the_signs() -> None:
    for box in ([100, 100, 150, 200], [400, 90, 530, 235]):
        left, top, right, bottom = window(box)
        assert (right - left, bottom - top) == SIZE and left == box[0] - BEFORE
        assert top <= box[1] and bottom >= box[3]


def grades(after: int, spaces: int, bare: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """20 words in each group, of which so many get "whole sign like A"."""
    sample, answers = [], []
    for g, (group, yes) in enumerate(((AFTER, after), (Y_SPACE, spaces), (BARE, bare))):
        for i in range(20):
            sample.append({"number": 20 * g + i + 1, "group": group})
            answers.append({"number": 20 * g + i + 1, "before": "whole" if i < yes else "nothing", "like_a": i < yes})
    return answers, sample


@pytest.mark.parametrize(("counts", "word"), [
    ((16, 19, 4), "the ink supports y"), ((15, 16, 0), "the ink does not support y"),
    ((16, 20, 0), "the ink does not support y"), ((20, 15, 0), "this grader cannot decide"),
    ((20, 20, 10), "the ink supports y"), ((20, 20, 11), "this grader cannot decide")])
def test_the_rule_at_its_limits(counts: tuple[int, int, int], word: str) -> None:
    assert judged(*grades(*counts), [])["verdict"] == word


def test_wrong_places_are_counted_apart_and_a_missing_answer_stops() -> None:
    answers, sample = grades(20, 20, 0)
    got = judged(answers, sample, [1, 60])
    assert (got[AFTER]["graded"], got[AFTER]["wrong place"], got[BARE]["wrong place"]) == (19, 1, 1)
    assert judged(answers, sample, range(1, 9))["verdict"] == "this grader cannot decide"
    with pytest.raises(ValueError, match="not one answer"):
        judged(answers[1:], sample, [])
    assert schema(3)["properties"]["answers"]["minItems"] == 3
