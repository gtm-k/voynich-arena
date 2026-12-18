"""Regression cases from the first review. No photographic outcomes."""

from dataclasses import asdict, replace
from pathlib import Path

import pytest

from routes.g import restart, text
from routes.v import build, design, packets, stats


@pytest.mark.parametrize(
    ("page", "n", "at", "pair", "wrong"),
    [
        ("f53r", 6, 30, ("y", "k"), "osokodykchody"),
        ("f53r", 7, 28, ("y", "k"), "nqokodykchdy"),
        ("f108r", 50, 7, ("l", "ch"), "oteedylchedyq"),
    ],
)
def test_wrong_line(page: str, n: int, at: int, pair: tuple[str, str], wrong: str) -> None:
    lines = design.index()[page]
    site = asdict(design.Site("A", page, n, len(lines), lines[n - 1][0], at, pair))

    def window(s: str) -> list[design.Row]:
        return [dict(sign=c.replace("C", "ch"), box=[i, 0, i + 1, 3]) for i, c in enumerate(s.replace("ch", "C"))]

    assert packets.align(site, window(wrong)) is None
    assert packets.align(site, window(site["text"]))


def test_photo_free_selection(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(design, "PHOTOS", tmp_path)
    assert design.photos()["f53r"] == "106_53r.jpg"
    assert "f90r1" not in design.photos()


def test_separator_cannot_exclude_own_sheet(monkeypatch: pytest.MonkeyPatch) -> None:
    """Move only the reported boundary, in both text readers. Other sheets may train on it."""
    original = restart.load
    data = text.load(design.ROOT)
    before = design.select()[0][3]

    def move(root: Path, split: restart.Which) -> list[restart.MarkedLine]:
        lines = original(root, split)
        for i, x in enumerate(lines):
            if x.page == "f50v" and x.locus == "3":
                k = x.words.index("ykeeey")
                lines[i] = replace(
                    x,
                    words=(*x.words[:k], "y", "keeey", *x.words[k + 1 :]),
                    kinds=(*x.kinds[: k + 1], "space", *x.kinds[k + 1 :]),
                )
        return lines

    line = [x for x in data if x.page == "f50v"][2]
    k = line.words.index("ykeeey")
    data[data.index(line)] = replace(
        line,
        words=(*line.words[:k], "y", "keeey", *line.words[k + 1 :]),
        gaps=(*line.gaps[:k], "certain", *line.gaps[k:]),
    )
    monkeypatch.setattr(restart, "load", move)
    monkeypatch.setattr(text, "load", lambda root: data)
    assert ("f50v", 3) in design.blocked_lines(design.index())
    after = design.select()[0][3]
    assert [g for g in before if g[0].sheet == "G2"] == [g for g in after if g[0].sheet == "G2"]
    assert all((s.page, s.line) != ("f50v", 3) for g in before for s in g)


def test_layout_and_reader_power() -> None:
    groups, counts = design.select()
    assert not {"f41r", "f84v"} & {s.page for gs in groups.values() for g in gs for s in g}
    assert counts["excluded_layouts"]
    reader = build.read(build.OUT / "design.json")["1b"]
    assert reader["pass"] and reader["herbal"]["6"]["detections"] == 788
    assert set(reader["curve"]) == {"6", "8", "9", "10"}


def test_tolerance_and_attainability() -> None:
    assert stats.vote([247 / 3, 100, 194 / 3]) == 0
    sheets = [str(i % 25) for i in range(150)]
    for t, n in ((2, 7), (3, 6)):
        result = stats.decide(t, True, sheets, [1] * n + [0] * (150 - n))
        assert result["status"] == "inconclusive"
        assert result["informative"] == n and result["minimum_p"] == 1 / 64


def test_direction_and_strength() -> None:
    sheets = [str(i % 16) for i in range(48)]
    for sign, word in ((1, "close"), (-1, "spaced")):
        result = stats.decide(2, True, sheets, [sign] * 48)
        assert result["status"] == "found" and word in result["sentence"]
    result = stats.decide(2, True, sheets, [1, -1] * 24)
    assert result["status"] == "not found" and "%" in result["sentence"]
    assert result["simulation"]["correlated"]["rho"] == 0.1
    assert result["simulation"]["stress"]["loss"] > 0
    assert result["simulation"]["stress"]["tie"] > 0
