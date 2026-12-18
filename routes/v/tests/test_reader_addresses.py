"""Phase 15 reader counterexamples. No prompts or observer calls."""

import pytest

from routes.v import reader, starts, stats
from routes.v.design import Row


def test_longer_flanks_and_wrong_band() -> None:
    data = reader.corpus("ZL")
    lines = data["f4v"]
    assert reader.join(lines, 4, dict(before="ncthey", after="choaii")) == 29
    assert reader.join(lines, 4, dict(before="incthy", after="choaii")) == 29
    lines = data["f2v"]
    assert reader.join(lines, 2, dict(before="esqoty", after="chorda")) == 31
    assert reader.join(lines, 3, dict(before="esqody", after="chorda")) is None


def test_all_readable_characters_and_competing_contexts() -> None:
    lines = [dict(text="afbcdykor"), dict(text="agbcdykor")]
    assert reader.join(lines, 1, dict(before="afbcd", after="ykor")) == 5
    assert reader.join(lines, 1, dict(before="a?bcd", after="ykor")) is None
    assert reader.join(lines[:1], 1, dict(before="z?bcd", after="ykor")) is None
    assert reader.join(lines[:1], 1, dict(before="a?bcd", after="ykor")) == 5


def fixture(*texts: str) -> tuple[Row, Row, Row]:
    page = dict(page="p", section="H", sheet="D", lines=len(texts), copy="")
    row = dict(skip=[], unclear=False, recognised=False, marks=[])
    lines = [dict(text=text, opens=False, bad=[], marks=[], spaces=[]) for text in texts]
    return {"P": page}, {"P": row}, {"p": lines}


def test_thirds_and_sign_are_required_for_matching(monkeypatch: pytest.MonkeyPatch) -> None:
    pages, rows, data = fixture("aachykorx", "bbshokory", "ccchoryko")
    rows["P"]["marks"] = [dict(line=1, before="aach", after="ykor")]
    data["p"][0]["marks"] = [4]
    data["p"][1]["spaces"] = [4]
    data["p"][2]["spaces"] = [6]
    monkeypatch.setattr(reader, "corpus", lambda source: data)
    assert starts.evaluate(pages, rows, data)["matched"]["n"] == 0
    assert reader.capacity({"p": pages["P"]}) == {}
    data["p"][2]["spaces"] = [4]
    assert reader.capacity({"p": pages["P"]}) == {"D": 1}
    result = starts.evaluate(pages, rows, data)
    assert result["matching"]["same_sign"] == result["matched"]["n"] == 1
    assert result["references"] == dict(offered=2, eligible=2, kept=1, share=0.5)


def test_route_g_single_y_does_not_reach_next_word() -> None:
    pages, rows, _ = fixture("unused")
    line = reader.corpus("ZL")["f16v"][1]
    assert line["spaces"][:2] == [6, 7]
    rows["P"]["marks"] = [dict(line=1, before="ytchor", after="ykycho")]
    result = starts.evaluate(pages, rows, {"p": [line]})
    assert result["share"]["n"] == 1 and result["share"]["estimate"] == 0


def test_separate_duplicate_and_unmapped_marks_by_density() -> None:
    pages, rows, data = fixture("abcdykorot", "ghijklorot")
    data["p"][0]["marks"] = [4]
    mark = dict(line=1, before="abcd", after="ykorot")
    rows["P"]["marks"] = [mark, dict(mark), dict(mark, line=2)]
    report = reader.agreement(pages, rows, data)
    count = report["total"]
    assert count["unmapped"] == count["duplicates"] == count["both"] == 1
    assert count["reader_only"] == 0 and count["reader"] == 3
    assert report["by_band_count"]["2"]["reader_confirmed"] == 1 / 3
    result = starts.evaluate(pages, rows, data)
    assert result["exclusions"]["duplicates"] == 2
    assert result["exclusions"]["unmapped"] == 1 and result["share"]["n"] == 0


@pytest.mark.parametrize("status", ["found", "not found"])
def test_join_selection_and_retained_power(status: str, monkeypatch: pytest.MonkeyPatch) -> None:
    pages, rows, data = fixture("abcdykorot", "zyxdokorot", "qwedoykiip")
    for line in data["p"][:2]:
        line["marks"] = [4]
        line["spaces"] = [6]
    data["p"][2]["spaces"] = [4]
    rows["P"]["marks"] = [dict(line=1, before="abcd", after="ykorot"), dict(line=2, before="?", after="?")]
    monkeypatch.setattr(stats, "decide", lambda *args: dict(status=status))
    monkeypatch.setattr(
        stats,
        "restart_curve",
        lambda sizes: {k: dict(detections=n, correlated=dict(detections=n - 100)) for k, n in (("6", 501), ("9", 909))},
    )
    result = starts.evaluate(pages, rows, data)
    joins = result["joins"]
    assert joins["all"]["share"] == 0.5 and joins["unclassified"] == 0
    assert joins["y_tall"]["share"] == 1 and joins["other"]["share"] == 0
    assert joins["warning"] and "Selection" in result["sentence"]
    assert result["references"]["offered"] == 3 and result["references"]["eligible"] == 2
    if status == "not found":
        assert all(s in result["sentence"] for s in ("501", "909", "401", "809", "smaller excess"))
        assert "9-point excess" in result["sentence"] and "independent cases" in result["sentence"]


def test_join_warning_is_strict() -> None:
    pages, rows, data = fixture(*(["abcdykorot"] * 20 + ["zyxdokorot"] * 20))
    for i, line in enumerate(data["p"]):
        line["text"] = line["text"][:-1] + chr(97 + i % 20)
        line["marks"] = [4]
        rows["P"]["marks"].append(dict(line=i + 1, before=line["text"][:4], after=line["text"][4:]))
    rows["P"]["marks"][0]["before"] = "?"
    assert not starts.evaluate(pages, rows, data)["joins"]["warning"]
    rows["P"]["marks"][1]["before"] = "?"
    assert starts.evaluate(pages, rows, data)["joins"]["warning"]
