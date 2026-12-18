"""Faults specific to the last, single-chance photograph revision."""

import json
from copy import deepcopy

import pytest
from PIL import Image

from routes.v import build, design, packets, session


def test_starts_can_run_without_gap_files(monkeypatch):
    from routes.v import revision

    captured = []
    monkeypatch.setattr(revision.pipeline, "committed", lambda *a, prepared: captured.extend(prepared))
    monkeypatch.setattr(revision.pipeline, "check_photo", lambda *a: None)
    revision.root_checks("pin", "flank-pilot")
    assert "flank-pilot.json" in captured and not any("gap" in name for name in captured)


def test_starts_only_preparation_never_builds_gaps(tmp_path, monkeypatch):
    from routes.v import revision as r

    monkeypatch.setattr(r, "base", lambda: tmp_path / "packets")
    monkeypatch.setattr(r.pipeline, "check_photos", lambda _, name: name == "1b" or pytest.fail(name))
    monkeypatch.setattr(r.pilot, "prepare", lambda *args: pytest.fail("gap archive"))
    monkeypatch.setattr(r.decks, "gap_pilot", lambda *args: pytest.fail("gap deck"))
    monkeypatch.setattr(
        r.pages,
        "prepare",
        lambda _, pilot, attempt: build.read(
            build.OUT / (("reader-pilot-2.json" if attempt == 2 else "reader-pilot.json") if pilot else "reader.json")
        ),
    )
    monkeypatch.setattr(r, "historical", lambda stage: (dict(pages={}, controls={}), {}))
    monkeypatch.setattr(r.flanks, "prepare", lambda *args: {})
    monkeypatch.setattr(r.prospects, "simulate", lambda *args: {})
    written = []
    monkeypatch.setattr(r, "store", lambda name, _: written.append(name))
    r.prepare(starts_only=True)
    assert written == ["flank-pilot.json", "starts-operating.json"]


def test_stream_one_flank_call_at_a_time(monkeypatch):
    from routes.v import flanks

    plan = dict(pages={}, controls={"x": []})
    mark = dict(line=1, left=100, right=200)
    rows = {"x": dict(marks=[mark] * 53)}
    monkeypatch.setattr(flanks, "constructed_pages", lambda *args: [("x", (None, [200]))])
    pending = []
    monkeypatch.setattr(flanks, "enlarge", lambda *args: pending.append(1))

    def emit(base, run, items, *args):
        assert 0 < len(pending) == len(list(items)) <= flanks.LOAD
        pending.clear()
        return {}

    monkeypatch.setattr(packets, "packet", emit)
    assert len(flanks.prepare(None, plan, rows, False)["calls"]) == 3


def test_only_issued_pairs_vote_on_screen_and_orders(monkeypatch):
    import numpy as np

    from routes.v import prospects

    monkeypatch.setattr(prospects.operating, "TRIALS", 2)
    monkeypatch.setattr(prospects.operating, "letters", lambda _: 6)
    plan = dict(controls=[[i, i + 1] for i in range(0, 128, 2)], sites=[{}] * 128)
    table = np.zeros((128, 3, 3, 3, 2))
    table[1::2, ..., 0] = 1

    def passes():
        return prospects.gap_main(np.random.default_rng(1), 1.0, plan, table).all()

    assert passes()
    table[1:61:2, ..., 1] = 1  # 30 wins plus 30 ties is exactly 75% among the primary pairs.
    assert not passes()
    table[1:17:2, ..., 0] = 0
    table[..., 1] = 0
    assert not passes()  # Eight ties among issued primary pairs.
    table[1:17:2] = np.nan
    assert passes()  # The same eight pairs were never issued.


def test_unreported_interruption_withholds_spaces():
    from routes.v import starts
    from routes.v.tests.test_reader_addresses import fixture

    pages, rows, data = fixture("abcdykorot")
    data["p"][0].update(marks=[4], spaces=[6])
    assert starts.collect(pages, rows, data)[2] == []
    data["p"][0]["marks"] = []
    assert len(starts.collect(pages, rows, data)[2]) == 1


def test_undetected_second_mark_in_simulation(monkeypatch):
    import numpy as np

    from routes.v import prospects

    monkeypatch.setattr(prospects, "correct", lambda *args: 1)
    lines = [dict(marks=[1, 4], spaces=[2])]
    draws = list(prospects.band_draws(np.random.default_rng(42), lines, 1, 1000, 0.97))
    first, second, space = [d[1] for d in draws]
    assert (first & ~second).any() and np.array_equal(space, first & second)


def test_kth_mark_join_warning_even_without_power():
    from routes.v import starts
    from routes.v.tests.test_reader_addresses import fixture

    pages, rows, data = fixture("abcdykorot")
    data["p"][0].update(marks=[4, 6])
    rows["P"]["marks"] = [dict(line=1, before="abcd", after="ykorot"), dict(line=1, before="?", after="?")]
    result = starts.evaluate(pages, rows, data)
    for which in ("joins", "later_joins"):
        rates = result[which]
        assert rates["y_tall"]["share"] == 1 and rates["other"]["share"] == 0
        assert rates["unclassified"] == 0 and rates["warning"]
    assert "five percentage points" in result["sentence"] and "ZL" in result["sentence"]


def test_revision_rejects_bad_pin_and_changed_layout_lock(monkeypatch, tmp_path):
    from routes.v import revision

    with monkeypatch.context() as before_close:
        before_close.setattr(revision, "OUT", tmp_path)
        with pytest.raises(ValueError, match="supply the reviewed"):
            revision.step("freeze-flank-pilot", "bad")
    monkeypatch.setattr(revision, "ANCHOR", "0" * 64)
    with pytest.raises(ValueError, match="changed historical anchor"):
        revision.historical("reader-pilot-2")


def test_one_chance_floors() -> None:
    from routes.v import prospects

    good = {"trials": 20000, "97": dict(joint=18000, powered=14400), "85": dict(joint=2000)}
    assert prospects.admit(good)
    for rate, key, value in [("97", "joint", 17999), ("97", "powered", 14399), ("85", "joint", 2001)]:
        bad = deepcopy(good)
        bad[rate][key] = value
        assert not prospects.admit(bad)


def test_strip_schema_and_blinding() -> None:
    call = packets.packet(None, "ABC", [("X", Image.new("L", (4, 4)))], "flank", {})
    answer = dict(id="X", unclear=False, recognised=False, before="chshey", after="a")

    def parse():
        return session.parse(call, json.dumps(dict(rows=[answer], complete=True)))

    assert parse()["X"] == answer
    assert "six" in packets.prompt(call) and "chy" not in packets.prompt(call)
    for field, value in [("before", "123"), ("after", "abcdefg"), ("left", 17), ("unclear", True)]:
        old = answer.copy()
        answer[field] = value
        with pytest.raises(ValueError):
            parse()
        answer.clear()
        answer.update(old)


def test_frozen_geometry_only_and_missing_flank():
    from routes.v import flanks

    plan = {"pages": {}, "controls": {"a": []}}
    row = dict(
        unclear=False,
        recognised=False,
        skip=[],
        marks=[dict(line=2, left=200, right=300, before="foobar", after="abcd")],
    )
    clean = flanks.geometry(plan, {"a": row})
    assert clean["a"]["marks"] == [dict(line=2, left=200, right=300)]
    assert row["marks"][0]["before"] == "foobar"
    key = {"X": ["a", 0]}
    reply = {"X": dict(lost=True, unclear=True, recognised=False)}
    new = flanks.merge(clean, key, reply)
    assert new["a"]["marks"][0]["before"] == "??????"
    assert new["a"]["marks"][0]["after"] == "??????"
    with pytest.raises(ValueError):
        flanks.merge(clean, {}, {})
    with pytest.raises(ValueError):
        flanks.merge(clean, dict(key, Y=["a", 0]), dict(reply, Y=reply["X"]))


@pytest.mark.skipif(not (design.PHOTOS / "004_1r.jpg").exists(), reason="needs f1r")
def test_first_and_second_historical_pilots():
    from routes.v import revision

    for stage in ("pilot", "pilot-2", "reader-pilot", "reader-pilot-2"):
        lock = build.read(build.OUT / f"{stage}.lock.json")
        revision.old_score(stage, lock["answers"])
        with pytest.raises((ValueError, KeyError)):
            revision.old_score(stage, {})


def test_fail_closed_once_and_frozen_key(tmp_path, monkeypatch):
    from routes.v import revision

    monkeypatch.setattr(revision, "OUT", tmp_path)
    monkeypatch.setattr(revision.pipeline, "committed", lambda *a, **kw: None)
    monkeypatch.setattr(revision, "root_checks", lambda *a: None)
    monkeypatch.setattr(revision, "audit", lambda *a: {})
    monkeypatch.setattr(revision, "score", lambda *a: {"pass": False, "sentence": "miss"})
    build.save(tmp_path / "gap-pilot.json", {"calls": []})
    build.save(tmp_path / "gap-pilot.lock.json", {})
    revision.step("score-gap-pilot", "a" * 40)
    for action in ("score-gap-pilot", "run-gap-pilot", "freeze-gap-pilot", "run-gap-locations"):
        with pytest.raises(ValueError):
            revision.step(action, "a" * 40)
    (tmp_path / "gap-pilot-score.json").write_text('{"pass":true}')
    with pytest.raises(ValueError, match="summary"):
        revision.step("run-gap-locations", "a" * 40)


def test_recut_does_not_accept_edited_index(tmp_path, monkeypatch):
    from routes.v import revision

    monkeypatch.setattr(revision, "OUT", tmp_path)
    monkeypatch.setattr(revision.pipeline, "committed", lambda *a, **kw: None)
    build.save(tmp_path / "flanks.json", dict(key={"A": ["page", 2]}, calls=[]))
    with pytest.raises(ValueError, match="frozen"):
        revision.derived("flanks", "a" * 40, False, lambda base: dict(key={"A": ["page", 1]}, calls=[]))


def test_flank_tool_alarm(tmp_path, monkeypatch):
    from routes.v.tests.test_run import fake

    call = packets.packet(tmp_path / "images", "BRAVO", [("ABCD", Image.new("L", (4, 4)))], "flank", {})
    reply = {
        "rows": [dict(id="ABCD", unclear=False, recognised=False, before="yykykk", after="oooyyy")],
        "complete": True,
    }
    fake(monkeypatch, [json.dumps(reply)], True)
    with pytest.raises(session.Hold):
        session.run(tmp_path / "runs" / "flanks", tmp_path / "images", [call])


def test_strips_retain_old_denominator_and_ignore_original_text():
    from routes.v import flanks

    plan = build.read(build.OUT / "reader-pilot-2.json")
    old = build.read(build.OUT / "reader-pilot-2.lock.json")["answers"]
    deck = build.read(build.OUT / "flank-pilot.json")
    rows = flanks.geometry(plan, old)
    assert len(deck["calls"]) == 4 and len(deck["key"]) == 88
    assert len(deck["format"]) == 4 and sum(len(c["images"]) for c in deck["calls"]) == 92
    assert all(len(c["images"]) <= flanks.LOAD for c in deck["calls"])
    replies = {}
    for code, (k, i) in deck["key"].items():
        crossings = [t for t in plan["controls"][k] if t["kind"] == "cross"]
        target = crossings[i]
        replies[code] = dict(before=target["before"][-6:], after=target["after"][:6], recognised=False, unclear=False)
    for code in deck["format"]:
        replies[code] = dict(unclear=True, lost=True, recognised=False)
    report = flanks.evaluate(plan, rows, deck, replies, True)
    assert report["pass"] and report["controls"]["correct_letters"] == 1056
    assert report["format"]["lost"] == 4 and "does not test" in report["sentence"]
    for key in list(replies)[:6]:
        replies[key] = dict(unclear=True, lost=True, recognised=False)
    report = flanks.evaluate(plan, rows, deck, replies, True)
    assert not report["pass"] and report["controls"]["letters"] == 1056
    assert report["quality"]["lost"] == 6 and report["controls"]["correct_letters"] == 984


def test_revised_natural_sample_and_deal_are_fixed():
    from routes.v import real_lines

    old = build.read(build.OUT / "locations-3.json")
    new = build.read(build.OUT / "gap-locations.json")
    assert old["groups"] == new["groups"]
    for k, site in old["sites"].items():
        if site["page"] != "plant":
            assert site == new["sites"][k]
    families = deepcopy(new["groups"] + new["controls"])
    for k, site in new["sites"].items():
        if site["copy"]:
            next(g for g in families if site["copy"] in g).append(k)
    real_lines.check_deal([list(c["tasks"]) for c in new["calls"]], new["sites"], families)
    assert max(new["appearances"].values()) == 10
    assert len(new["calls"]) == 30 and len(build.read(build.OUT / "gap-pilot.json")["calls"]) == 3
    for name in ("gap-pilot", "gap-locations", "flank-pilot"):
        plan = build.read(build.OUT / f"{name}.json")
        assert all(c["revision"] == 2 for c in plan["calls"])


def test_rebuild_cannot_replace_key(tmp_path, monkeypatch):
    from routes.v import revision

    monkeypatch.setattr(revision, "OUT", tmp_path)
    revision.store("deck.json", {"width": 20})
    revision.store("deck.json", {"width": 20})
    with pytest.raises(ValueError, match="changed prepared"):
        revision.store("deck.json", {"width": 19})


def test_lock_and_claim_follow_audit(tmp_path, monkeypatch):
    from routes.v import revision

    monkeypatch.setattr(revision, "OUT", tmp_path)
    monkeypatch.setattr(revision.pipeline, "OUT", tmp_path)
    monkeypatch.setattr(revision, "base", lambda: tmp_path)
    monkeypatch.setattr(revision, "root_checks", lambda *a: None)
    monkeypatch.setattr(revision.pipeline, "committed", lambda *a, **kw: None)
    monkeypatch.setattr(revision.pipeline, "evidence", lambda *a: {"pin": "same"})
    data = {"m": {"left": 9}}
    monkeypatch.setattr(session, "checked", lambda *a: data)
    build.save(tmp_path / "gap-pilot.json", {"calls": []})
    revision.step("freeze-gap-pilot", "a" * 40)
    data["m"]["left"] = 10
    with pytest.raises(ValueError, match="freeze"):
        revision.step("score-gap-pilot", "a" * 40)
    assert not (tmp_path / "gap-pilot-score-start.json").exists()


def test_power_uses_nine_points_and_reserves_ambiguous_bands(monkeypatch):
    import numpy as np

    from routes.v import prospects

    lines = [dict(opens=False, text="oydoydoydoyd", bad=[], marks=[1, 4], spaces=[2, 5])]
    monkeypatch.setattr(prospects.reader, "corpus", lambda _: {"p": lines})
    monkeypatch.setattr(prospects.reader, "contexts", lambda _: {i: ("o", "y") for i in (1, 2, 4, 5)})
    monkeypatch.setattr(prospects, "correct", lambda _, n, at, p: float(at == 1))
    seen = []

    def decision(t, sizes, points):
        seen.append((t, sizes, points))
        return {"pass": False}

    monkeypatch.setattr(prospects.stats, "ideal", decision)
    plan = {"pages": {"A": dict(page="p", copy="", sheet="s")}}
    out = prospects.start_power(np.random.default_rng(1), plan, 4, 1)
    assert seen == [(1, (), 9)] and out["mean_retained"] == 0


def test_operating_counts_and_contract():
    from routes.v import prospects

    doc = (build.OUT / "contract-2.md").read_text(encoding="utf8")
    for test in ("starts", "gap"):
        result = build.read(build.OUT / f"{test}-operating.json")
        assert prospects.admit(result) and result["pass"]
        assert result["97"]["powered"] <= result["97"]["joint"] == result["97"]["passed"]
        for key in ("pilot", "main", "joint"):
            assert f"{result['97'][key]:,}" in doc
