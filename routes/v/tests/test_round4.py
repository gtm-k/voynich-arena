"""Counterexamples from the fourth repair brief. No observer calls."""

from pathlib import Path

import pytest

from arena.core.files import sha256
from routes.v import build, design, packets, pilot, pipeline, reader, session, starts, stats
from routes.v.design import Row
from routes.v.tests.test_reader import controls
from routes.v.tests.test_reader_addresses import fixture


@pytest.mark.parametrize("missing", [False, True])
def test_pilot_donor_before_claim_and_replay(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, missing: bool) -> None:
    monkeypatch.setattr(pipeline, "OUT", tmp_path)
    monkeypatch.setattr(pipeline, "PHOTOS", tmp_path)
    monkeypatch.setattr(pipeline, "PREPARED", ["pilot.json", "design.json"])
    monkeypatch.setattr(pipeline, "base", lambda: tmp_path)
    monkeypatch.setattr(pipeline, "committed", lambda *args: None)
    monkeypatch.setattr(session, "checked", lambda *args: {})
    monkeypatch.setattr(pilot, "evaluate", lambda *args: {"by_test": {}, "sentence": ""})
    donor = tmp_path / "004_1r.jpg"
    donor.write_bytes(b"original")
    build.save(tmp_path / "design.json", {"photos": {donor.name: sha256(donor)}})
    build.save(tmp_path / "pilot.json", dict(calls=[]))
    pin = "a" * 40
    pipeline.b0("freeze-pilot", pin)
    if missing:
        donor.unlink()
    else:
        donor.write_bytes(b"thumbnail")
    with pytest.raises((ValueError, FileNotFoundError)):
        pipeline.b0("score-pilot", pin)
    assert not (tmp_path / "pilot-score-start.json").exists()
    donor.write_bytes(b"original")
    pipeline.b0("score-pilot", pin)
    donor.write_bytes(b"thumbnail")
    with pytest.raises(ValueError, match="photo"):
        pipeline.gap_result(pin, "pilot")


def test_reader_request_matches_character_gate() -> None:
    plan = build.read(build.OUT / "reader-pilot.json")
    text = " ".join(packets.prompt(plan["calls"][0]).lower().split())
    keys = plan["controls"]
    rows = {
        k: dict(
            unclear=False,
            skip=[],
            marks=[dict(x, before=x["before"][-6:], after=x["after"][:5]) for x in truth if x["kind"] == "cross"],
        )
        for k, truth in keys.items()
    }
    result = reader.control(keys, rows)
    assert result["pass"] and not result["address_pass"] and result["correct_letters"] == 968
    assert "exactly six" in text and "only at a line edge" in text and "one ? per unreadable" in text


@pytest.mark.parametrize("layout", [True, False])
def test_reader_pilots_combined_status(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], layout: bool
) -> None:
    monkeypatch.setattr(pipeline, "OUT", tmp_path)
    monkeypatch.setattr(pipeline, "committed", lambda *args: None)
    keys, first = controls()
    for row in first.values():
        row["marks"][0]["before"] = "?"
    second = controls()[1]
    for row in second.values():
        row["marks"] = []
    monkeypatch.setattr(pipeline, "reader_lock", lambda pin, s: first if layout and s == "reader-pilot" else second)
    for stage in ("reader-pilot", "reader-pilot-2"):
        build.save(tmp_path / f"{stage}.json", dict(controls=keys))
        build.save(tmp_path / f"{stage}.lock.json", {})
        pipeline.reader_trial("score-" + stage, "pin", stage)
        printed = capsys.readouterr().out
    expected = reader.JOIN_FAIL if layout else stats.PILOT_FAIL
    assert expected in printed
    assert build.read(tmp_path / "reader-pilot-2-score.json")["sentence"] == expected
    assert (tmp_path / "score-1b.json").exists() is not layout
    if layout:
        assert pipeline.require_reader("pin")["stage"] == "reader-pilot"


def test_exclude_unknown_previous_from_reference_count() -> None:
    pages, rows, data = fixture("abc?ykor", "abcdykor")
    for line in data["p"]:
        line["spaces"] = [4]
    assert starts.evaluate(pages, rows, data)["references"] == dict(offered=2, eligible=1, kept=0, share=0)


@pytest.mark.parametrize("lost", ["P", "R"])
def test_either_repeat_member_lost(lost: str) -> None:
    pages, rows, _ = fixture(*(["abcdykor"] * 11))
    pages["R"] = dict(pages["P"], copy="P")
    rows["R"] = dict(rows["P"])
    rows[lost].update(unclear=True, lost=True)
    report = reader.agreement(pages, rows, None)
    for block in (report["total"], report["pages"]["p"], report["by_band_count"]["11"]):
        assert block["missing"] == 11 and not block.get("compared")
        assert block["lost_pages"] == 1


def test_one_edit_unique_best_and_short_edge() -> None:
    text = "abcdefghiork"
    site = dict(text=text, start=5, pair=["f", "g"])
    lines = [dict(text=text), dict(text="abcdeqghiolk")]
    for before, after in [("abcdxf", "ghiork"), ("abdef", "ghiork"), ("abcdef", "ghioxk")]:
        window = [dict(sign=c, box=[i]) for i, c in enumerate(before + after)]
        assert packets.align(site, window) == [[len(before) - 1], [len(before)]]
        assert reader.join(lines, 1, dict(before=before, after=after)) == 6
    assert reader.join(lines, 1, dict(before="abdef", after="ghioxk")) is None
    assert reader.join(lines, 1, dict(before="abcdeq", after="ghiork")) is None
    assert reader.join(lines, 1, dict(before="abxdyf", after="ghizrk")) is None
    assert reader.join([dict(text="abcdefghi")], 1, dict(before="abcdef", after="gxi")) is None
    assert reader.join([dict(text="abcdefgh")], 1, dict(before="abcdef", after="gh")) == 6


def test_power_among_control_passes() -> None:
    d = build.read(build.OUT / "design.json")
    for key in ("2", "3"):
        op = d[key]["operating"]
        for rate in ("95", "97", "99"):
            r = op[rate]
            assert 0 < r["powered"] <= r["passed"] == round(r["joint"] * op["trials"])
            figure = f"{r['powered']:,}/{r['passed']:,}"
            for name in ("contract.md", "step-a.html"):
                assert figure in (build.OUT / name).read_text(encoding="utf8")
            if rate == "97":
                assert (r["powered"] >= 0.8 * r["passed"]) == (key == "3")
        assert stats.REQUIRED[int(key)] == (700 if key == "2" else 800)


def test_visible_crop_despite_box_and_scale_errors() -> None:
    from routes.v import operating

    # Half-width outward shift fails IoU, but padding still contains both signs.
    assert operating.usable_crop(pilot.WORDS[0][-1], -1, 0, 1, 96)
    assert not operating.usable_crop(pilot.WORDS[0][-1], 1, 0, 0, 96)


def test_real_address_challenges() -> None:
    from routes.v import sensitivity

    d = build.read(build.OUT / "design.json")
    for key, deck in [("1b", "reader"), ("2", "locations-2"), ("3", "locations-3")]:
        plan = build.read(build.OUT / f"{deck}.json")
        for source in ("ZL", "IT") if key == "1b" else ("ZL",):
            checks = d[key]["addresses_checked"][source]
            assert checks == sensitivity.challenge(plan, source)
            for kind in ("intended", "wrong_line", "next_space"):
                assert checks[f"{kind}_clean_0"]["wrong"] == 0
                for mode in ("substitution", "omission", "insertion", "mixed"):
                    for rate in (3, 6, 10):
                        row = checks[f"{kind}_{mode}_{rate}"]
                        assert 0 <= row["wrong"] <= row["accepted"] <= row["offered"]
                        if rate <= 6:
                            # A deliberately wrong line cannot yield a correct acceptance.
                            denominator = row["offered"] if kind == "wrong_line" else row["accepted"]
                            assert 100 * row["wrong"] < denominator
            for mode in sensitivity.MODES:
                probes = [v for name, v in checks.items() if name.endswith(f"_{mode}_6")]
                assert 100 * sum(v["wrong"] for v in probes) < sum(v["accepted"] for v in probes)


def test_retention_uses_surviving_sheet_counts(monkeypatch: pytest.MonkeyPatch) -> None:
    import numpy as np

    from routes.v import operating

    plan = dict(
        test=2, groups=[[k] for k in "abcd"], sites={k: dict(sheet=s) for k, s in zip("abcd", "AABC", strict=True)}
    )
    sizes = []

    def decision(t: int, counts: tuple[int, ...]) -> dict[str, bool]:
        assert t == 2
        sizes.append(counts)
        return {"pass": counts == (1, 1)}

    monkeypatch.setattr(stats, "ideal", decision)
    kept = np.array([[1, 1, 0, 0], [1, 0, 1, 0], [0, 1, 0, 1]], dtype=bool)
    assert operating.retained_power(plan, kept) == dict(passed=3, powered=2, mean_retained=2)
    assert sorted(sizes) == [(1, 1), (2,)]


@pytest.mark.skipif(not (design.PHOTOS / "004_1r.jpg").exists(), reason="needs the open calibration photo")
def test_pilot_geometry_matches_rendered_donor() -> None:
    from itertools import product

    from routes.v import bands, calibration, operating, pictures

    photo = pictures.photo("004_1r.jpg")
    centres = bands.table()["f1r"]
    targets = [(n, v[-1]) for n, v in enumerate(pilot.WORDS, 1)] + [(v[0], v[-1]) for v in pilot.SECOND]
    for n, truth in targets:
        strip = bands.numbered(photo, centres, n)
        dy = bands.RADIUS - round(centres[n - 1] * photo.height / 1000)
        for left, right, scale in product((-1, 0, 1), repeat=3):
            boxes = []
            for (x, y, r, b), error in zip(truth, (left, right), strict=True):
                dx = bands.MARGIN + error * round((r - x) / 2)
                boxes.append(calibration.normalized(strip, [x + dx, y + dy, r + dx, b + dy]))
            card = pictures.render(strip, boxes, 24 + scale * 6, 96)
            assert operating.pilot_crop(truth, left, right, scale) == (card is not None)


def test_nonparagraph_competitors_and_extra_character() -> None:
    mark = dict(before="abxcd", after="qwerty")
    line: Row = dict(text="abcdqwerty")
    assert reader.join([line], 1, mark) == 4
    line["other_lines"] = ("abcdqwerty",)
    assert reader.join([line], 1, mark) is None
