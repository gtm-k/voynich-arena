"""Step A regression cases. No observer answers or calls."""

import json
from collections import Counter
from pathlib import Path

import pytest
from PIL import Image

from arena import models
from arena.core.files import sha256
from routes.v import build, calibration, design, packets, pilot, pipeline, reader, session, stats
from routes.v.design import Row
from routes.v.tests.test_reader import controls, mark
from routes.v.tests.test_run import GOOD, fake, fixture


@pytest.mark.parametrize(
    "earlier,expected",
    [
        ('{"progress":"examining images"}', "ok"),
        ('{"id":"RNDK","progress":"examining images"}', "ok"),
        ('{"progress":{"rows":[1,2,3]}}', "ok"),
        ("```json\n" + GOOD + "\n```", "failed"),
        ('{"complete":false}', "failed"),
        (GOOD, "failed"),
    ],
)
def test_json_progress_and_two_answers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, earlier: str, expected: str
) -> None:
    out, base, call = fixture(tmp_path)
    fake(monkeypatch, [GOOD])
    launch = models._run

    def logged(args: list[str], request: Path, tr: Path, err: Path, cap: float, stall: float) -> list[str]:
        result = launch(args, request, tr, err, cap, stall)
        lines = tr.read_bytes().splitlines()
        lines.insert(2, json.dumps(dict(type="item.completed", item=dict(type="agent_message", text=earlier))).encode())
        tr.write_bytes(b"\n".join(lines))
        return result

    monkeypatch.setattr(models, "_run", logged)
    session.attempt(out, base, call, 1, set())
    assert session.records(out)[0]["outcome"] == expected
    assert not list(out.glob("*.alarm.json"))


def test_partial_thread_scan_warns(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    log = tmp_path / "peer.transcript.jsonl"
    log.write_bytes(b'{"type":"thread.started","thread_id":"valid"}\n{"type":"thread.started"}\nthread.started')
    assert session.thread_ids(log) == {"valid"}
    assert session.thread_ids(tmp_path / "gone.jsonl") == set()
    assert "peer.transcript.jsonl:2" in caplog.text and "peer.transcript.jsonl:3" in caplog.text
    assert "gone.jsonl" in caplog.text


def test_call_budget_before_render(monkeypatch: pytest.MonkeyPatch) -> None:
    x = design.Site("A", "f1r", 1, 28, "abcd", 1, ("b", "c"))
    monkeypatch.setattr("routes.v.pictures.photo", lambda name: pytest.fail("image before budget"))
    with pytest.raises(ValueError, match="budget"):
        packets.prepare(None, 3, [[x, x]] * 1570)


def test_joint_control_operating_points() -> None:
    from routes.v import operating

    d = build.read(build.OUT / "design.json")
    for key in ("1b", "2", "3"):
        op = d[key]["operating"]
        first, second, main = (
            ("reader-pilot", "reader-pilot-2", "reader") if key == "1b" else ("pilot", "pilot-2", "locations-" + key)
        )
        assert op == operating.simulate(
            int(key[0]), *(build.read(build.OUT / f"{name}.json") for name in (first, second, main))
        )
        assert op["trials"] >= 20_000
        assert op["97"]["joint"] >= 0.90 and op["85"]["joint"] <= 0.10
        for p in ("97", "85"):
            r = op[p]
            assert r["pilot_once"] <= r["pilot_twice"] and r["joint"] <= min(r["main"], r["pilot_twice"])
            assert r["joint_fail"] == pytest.approx(1 - r["joint"])
        counts = [
            op["97"]["pilot_once"],
            op["97"]["pilot_twice"],
            op["97"]["main"],
            op["97"]["joint"],
            op["85"]["pilot_twice"],
            op["85"]["joint_fail"],
        ]
        label = "2 (stopped)" if key == "2" else key
        row = "|" + label + "|" + "|".join(f"{round(p * op['trials']):,}" for p in counts) + "|"
        assert row in (build.OUT / "contract.md").read_text(encoding="utf8")


def test_two_distinct_prepared_pilots() -> None:
    for prefix in ("pilot", "reader-pilot"):
        first, second = (build.read(build.OUT / f"{prefix}{s}.json") for s in ("", "-2"))
        assert len(first["calls"]) == len(second["calls"]) == (3 if prefix == "pilot" else 1)
        assert not {h for c in first["calls"] for h in c["hashes"].values()} & {
            h for c in second["calls"] for h in c["hashes"].values()
        }
    assert stats.PILOT_FAIL == "The pilot calls missed their pass marks. The comparison did not run."


def test_control_density_multiplicity_and_height() -> None:
    for name in ("reader", "reader-pilot", "reader-pilot-2"):
        plan = build.read(build.OUT / f"{name}.json")
        if "pilot" in name:
            assert [p["page"] for p in plan["pages"].values()] == ["f1r"]
        rows = list(plan["controls"].values())
        assert max(len({x["line"] for x in v}) for v in rows) >= 40
        assert {0, 1, 2, 3} == {
            sum(x["kind"] == "cross" and x["line"] == n for x in v) for v in rows for n in {x["line"] for x in v}
        }
        a, b = [Counter(x["height"] for v in rows for x in v if x["kind"] == kind) for kind in ("cross", "miss")]
        assert len(a) >= 2 and all(a[h] * b.total() == b[h] * a.total() for h in set(a) | set(b))


def test_reader_lost_skipped_wrong_and_precision_alone() -> None:
    keys, rows = controls()
    rows["0"] = dict(lost=True, unclear=True)
    rows["1"]["skip"] = [2]
    rows["2"]["marks"] = [mark(1, 466)]
    c = reader.control(keys, rows)
    assert (c["lost_rows"], c["skipped_rows"], c["incorrect"], c["cross"]) == (3, 1, 1, 18)
    for k in list(rows)[:9]:
        rows[k] = dict(lost=True, unclear=True)
    r = reader.evaluate(dict(controls=keys), rows)
    assert "missing" in r["sentence"].lower()
    keys, rows = controls()
    rows["0"]["marks"].extend([mark(1, x) for x in (550, 650, 750, 850)])
    check = reader.control(keys, rows)
    assert not check["pass"] and check["cross"] == check["miss"] == check["blank"] == 20


def test_swapped_pilot_replayed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pipeline, "OUT", tmp_path)
    monkeypatch.setattr(pipeline, "committed", lambda files, pin: None)
    monkeypatch.setattr(pipeline, "pilot_lock", lambda *args: {})
    for f in ("pilot.json", "pilot.lock.json"):
        build.save(tmp_path / f, {})
    good: Row = {
        "pass": True,
        "found": 16,
        "known_words_found": 4,
        "natural_exact": 4,
        "natural_body_error": 0,
        "both_iou_at_least_half": 16,
        "median_relative_body_error": 0,
        "orders": 6,
        "errors": [0, 0],
    }
    monkeypatch.setattr(pilot, "evaluate", lambda *a: {"by_test": {"2": good, "3": {"pass": False}}})
    build.save(
        tmp_path / "pilot-score.json", dict(lock=sha256(tmp_path / "pilot.lock.json"), by_test={"2": good, "3": good})
    )
    with pytest.raises(ValueError, match="pilot"):
        pipeline.require_pilot("a" * 40, 3)


def rehearsal(plan: Row) -> Row:
    rows = {}
    for k, x in plan["sites"].items():
        if x["page"] == "plant":
            rows[k] = calibration.ideal_row(x)
        else:
            boxes = x["truth"]["boxes"]
            window = [dict(sign=c, box=boxes[int(i > x["start"])]) for i, c in enumerate(x["text"])]
            rows[k] = dict(unclear=False, recognised=False, body=24, window=window)
    sizes = {k: h for call in plan["calls"] if call["role"] == "grade" for k, h in call["tasks"].items()}
    for pairs in plan["by_test"].values():
        for a, b, lo, hi in pairs:
            for k, gap in ((a, lo), (b, hi)):
                rows[k] = dict(
                    unclear=False,
                    recognised=False,
                    left=0,
                    right=1 + round(sizes[k] * gap),
                    join=False,
                    height=sizes[k],
                )
    return rows


@pytest.mark.skipif(not (design.PHOTOS / "004_1r.jpg").exists(), reason="needs the open calibration photo")
@pytest.mark.parametrize("deck", ["pilot", "pilot-2"])
@pytest.mark.parametrize("body,usable,passed", [(24, 4, True), (30, 4, False), (80, 0, False)])
def test_natural_crop_and_body_separate(deck: str, body: int, usable: int, passed: bool) -> None:
    plan = build.read(build.OUT / f"{deck}.json")
    rows = rehearsal(plan)
    for k, site in plan["sites"].items():
        if site["page"] == "f1r":
            rows[k]["body"] = body
    call = plan["calls"][0]
    reply = dict(rows=[dict(rows[k], id=k) for k in session.ids(call)], complete=True)
    rows.update(session.parse(call, json.dumps(reply)))
    # At six characters per side, lines 9 and 15 both begin d | aiinsh.
    if deck == "pilot-2" and usable:
        usable -= 1
    for check in pilot.evaluate(plan, rows)["by_test"].values():
        assert check["pass"] is passed and check["known_words_found"] == usable
        assert check["median_relative_body_error"] == 0
        if body == 30:
            assert check["natural_body_error"] == 0.25


def test_reader_pilot_character_and_format_boundaries() -> None:
    keys, rows = controls()
    plan = dict(controls=keys, pages={"real": dict(page="f1r")})
    rows["real"] = dict(unclear=False, marks=[])
    assert reader.pilot_check(plan, rows)["real"]["share"] is None
    rows["real"]["marks"] = [dict(mark(1), before="?", after="?")]
    # 25 x 8 readable characters. Twelve errors meet 94% exactly.
    for j in range(20, 25):
        keys[str(j)], rows[str(j)] = keys["19"], rows["19"]
    for j in range(12):
        rows[str(j)]["marks"][0]["after"] = "ykox"
    r = reader.pilot_check(plan, rows)
    assert r["pass"] and r["address_pass"] and r["real"]["share"] == 0
    assert r["character_share"] == 0.94
    rows["12"]["marks"][0]["after"] = "ykox"
    assert not reader.pilot_check(plan, rows)["address_pass"]
    rows["real"] = dict(lost=True, unclear=True)
    assert reader.pilot_check(plan, rows)["missing"]


def test_layout_gate_edges() -> None:
    keys, rows = controls()
    for j in (0, 1):
        rows[str(j)]["marks"] = [mark(1, 465), mark(2)]
    assert reader.control(keys, rows)["pass"]
    rows["2"]["marks"].append(mark(2))
    assert not reader.control(keys, rows)["pass"]
    keys, rows = controls()
    for j in (20, 21):
        keys[str(j)], rows[str(j)] = keys["19"], rows["19"]
    rows["0"]["marks"].extend(mark(1, x) for x in (550, 650, 750))
    check = reader.control(keys, rows)
    assert check["pass"] and check["precision"] == 0.88
    rows["0"]["marks"].append(mark(1, 850))
    assert not reader.control(keys, rows)["pass"]


def test_reader_second_attempt_before_main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pipeline, "OUT", tmp_path)
    monkeypatch.setattr(pipeline, "committed", lambda *args: None)
    monkeypatch.setattr(pipeline, "base", lambda: tmp_path)
    monkeypatch.setattr(pipeline, "PREPARED", ["reader-pilot.json", "reader-pilot-2.json"])
    keys, first = controls()
    second = controls()[1]
    for j in range(3):
        first[str(j)]["marks"] = []
    monkeypatch.setattr(session, "checked", lambda out, *args: first if out.name == "reader-pilot" else second)
    pin = "a" * 40
    for stage in ("reader-pilot", "reader-pilot-2"):
        build.save(tmp_path / f"{stage}.json", dict(calls=[], controls=keys))
    for stage in ("reader-pilot", "reader-pilot-2"):
        for prefix in ("freeze-", "score-"):
            pipeline.reader_trial(prefix + stage, pin, stage)
    assert pipeline.require_reader(pin)["stage"] == "reader-pilot-2"
    assert not (tmp_path / "score-1b.json").exists()
    pipeline.jobs(3).mkdir(parents=True)
    with pytest.raises(ValueError, match="precede"):
        pipeline.reader_trial("reader-pilot-2", pin, "reader-pilot-2")


def test_contract_sources_and_history() -> None:
    contract = (build.OUT / "contract.md").read_text(encoding="utf8")
    assert len(contract.split()) < 1700
    for text in ("28 September 2019", "3 November 2026", "thread-2945", "thread-6265", "66f9d81"):
        assert text in contract
    assert "Mask, found" not in contract and "Mask, found" in (build.OUT / "changes.md").read_text(encoding="utf8")
    assert "room is not measured" in contract.lower()


def test_dry_run_real_transcriptions() -> None:
    assert build.dry_run(build.read(build.OUT / "reader.json")) == {"empty": 0, "constructed": 503}


def test_pilot_boundaries() -> None:
    gate: Row = dict(
        found=10,
        known_words_found=2,
        natural_exact=2,
        both_iou_at_least_half=9,
        median_relative_body_error=0.15,
        natural_body_error=0.15,
        orders=5,
        errors=[0.149, 0.149],
    )
    assert pilot.passes(gate)
    for name in ("found", "known_words_found", "natural_exact", "both_iou_at_least_half", "orders"):
        assert not pilot.passes({**gate, name: gate[name] - 1})
    for name in ("median_relative_body_error", "natural_body_error"):
        assert not pilot.passes({**gate, name: 0.15001})
    for errors in ([0.15, 0.10], [0.10, 0.15]):
        assert not pilot.passes(dict(gate, errors=errors))


def test_second_pilot_retries_only_live_width(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pipeline, "OUT", tmp_path)
    monkeypatch.setattr(pipeline, "committed", lambda *args: None)
    monkeypatch.setattr(pipeline, "base", lambda: tmp_path)
    monkeypatch.setattr("routes.v.pictures.photo", lambda n: Image.new("RGB", (2972, 3766), "white"))
    monkeypatch.setattr("routes.v.pictures.render", lambda *args: Image.new("L", (1200, 760)))
    monkeypatch.setattr(pipeline, "PREPARED", ["pilot.json", "pilot-2.json"])
    monkeypatch.setattr(pipeline, "PHOTOS", tmp_path)
    donor = tmp_path / "004_1r.jpg"
    donor.write_bytes(b"fixture")
    build.save(tmp_path / "design.json", {"photos": {donor.name: sha256(donor)}})
    plans = [build.read(build.OUT / f"pilot{s}.json") for s in ("", "-2")]
    answers = {}
    for stage, plan in zip(("pilot", "pilot-2"), plans, strict=True):
        build.save(tmp_path / f"{stage}.json", plan)
        answers.update(rehearsal(plan))
    for _, k, *_ in plans[0]["by_test"]["3"]:
        answers[k]["unclear"] = True
    counts = []

    def checked(out: Path, base: Path, calls: list[Row]) -> Row:
        counts.append(len(calls))
        return {k: answers[k] for c in calls for k in session.ids(c)}

    monkeypatch.setattr(session, "checked", checked)
    pin = "a" * 40
    for stage in ("pilot", "pilot-2"):
        pipeline.b0("freeze-" + stage, pin)
        pipeline.b0("score-" + stage, pin)
    assert counts[-1] == 3
    assert set(build.read(tmp_path / "pilot-2-score.json")["by_test"]) == {"3"}
    pipeline.require_pilot(pin, 3)
    with pytest.raises(ValueError):
        pipeline.require_pilot(pin, 2)
    with pytest.raises(ValueError):
        pipeline.b0("pilot-2", pin)
