"""Physical gaps and address collisions on the open pages."""

from routes.v import address, build, packets, reader
from routes.v.design import Row


def target(test: int, page: str, line: int, start: int) -> Row:
    sites: dict[str, Row] = build.read(build.OUT / f"locations-{test}.json")["sites"]
    return next(s for s in sites.values() if (s["page"], s["line"], s["start"]) == (page, line, start))


def test_f107v_missing_ra_cannot_move_boxes() -> None:
    site = target(3, "f107v", 28, 18)
    assert site["text"][18:] == "raraiin"
    window = [dict(sign=c, box=[i]) for i, c in enumerate(site["text"])]
    assert packets.align(site, window) == [[18], [19]]
    assert packets.align(site, window[:18] + window[20:]) is None


def test_f6v_omission_reads_on_outward() -> None:
    lines = reader.corpus("ZL")["f6v"]
    assert reader.join(lines, 4, dict(before="yokody", after="ytody")) == 33
    assert reader.join(lines, 4, dict(before="eyokod", after="ytody")) is None


def test_f8r_inserted_y_is_not_the_physical_y() -> None:
    site = target(2, "f8r", 16, 4)
    window = [dict(sign=c, box=[i]) for i, c in enumerate(site["text"])]
    assert packets.align(site, window) == [[4], [5]]
    window.insert(5, dict(sign="y", box=[-1]))
    assert packets.align(site, window) is None


def test_twin_and_one_edit_neighbour() -> None:
    text = "abcdefgijklm"
    # Deleting b exposes a seventh character. The second line is exactly that reading.
    page = ("z" + text, "zacdefgijklm")
    assert address.resolve(page, ("abcdef", "gijklm")) == (0, 7)
    assert address.resolve(page, ("abcdxf", "gijklm")) is None
    assert address.resolve((text, text), ("abcdef", "gijklm")) is None
    assert address.resolve((text,), ("abcdxf", "gijklm")) == (0, 6)


def test_short_edge_collision_still_counts_for_tolerance() -> None:
    # The neighbour need not supply enough right characters to count as a successful join.
    page = ("abcdefgik", "abcdefgxk")
    assert address.index(page).tolerance[0, 6] == 0
    assert address.resolve(page, ("abcdxf", "gik")) is None


def test_stopped_triples_have_no_jobs() -> None:
    report = build.read(build.OUT / "design.json")
    assert report["2"]["status"] == "too few" and not report["2"]["pass"]
    assert report["2"]["location_calls"] == report["2"]["grade_calls_at_most"] == 0
    assert not build.read(build.OUT / "locations-2.json")["calls"]
    for name in ("pilot.json", "pilot-2.json"):
        plan = build.read(build.OUT / name)
        assert set(plan["by_test"]) == set(plan["screens"]) == {"3"}
        assert len(plan["calls"]) == 3
        cards = {k for pair in plan["by_test"]["3"] for k in pair[:2]}
        assert cards == {k for call in plan["calls"] if call["role"] == "grade" for k in call["tasks"]}
    assert report["calls"] == {"pilots": 8, "initial": 90, "maximum": 180}
