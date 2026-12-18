"""Blind page packets and independent stopping. No live calls or real observations."""

import json
from pathlib import Path

import pytest
from PIL import Image

from routes.v import build, packets, pages, pipeline, reader, session
from routes.v.design import Row


def mark(line: int, x: int = 450) -> Row:
    return dict(line=line, left=x, right=x + 60, before="abcd", after="ykor")


def answer(code: str, *marks: Row) -> Row:
    return dict(id=code, unclear=False, recognised=False, skip=[], marks=list(marks))


def test_reader_schema(tmp_path: Path) -> None:
    page = pages.numbered(Image.new("RGB", (700, 1000), "white"), [200, 222])
    call = packets.packet(tmp_path, "RUN", [("Q", page)], "read", {"Q": 2})
    request = packets.prompt(call).lower()
    assert all(s not in request for s in ("yk", "tall", "hypothesis", "restart", "transcriber", "f1r"))
    assert list((tmp_path / "RUN").iterdir()) == [tmp_path / "RUN" / "Q.png"]

    def parse(row: Row) -> Row:
        return session.parse(call, json.dumps(dict(rows=[row], complete=True)))

    assert parse(answer("Q"))["Q"]["marks"] == []
    assert parse(answer("Q", mark(1)))["Q"]["marks"][0]["line"] == 1
    for row in [
        answer("Q", mark(3)),
        answer("Q", mark(1), mark(1)),
        dict(answer("Q", mark(1)), skip=[1]),
        dict(answer("Q", mark(2)), unclear=True),
    ]:
        with pytest.raises(ValueError):
            parse(row)


def controls() -> tuple[Row, Row]:
    keys: Row = {}
    answers: Row = {}
    for j in range(20):
        code = str(j)
        keys[code] = [dict(mark(1), kind="cross"), dict(kind="miss"), dict(kind="blank")]
        answers[code] = answer(code, mark(1))
    return keys, answers


def test_known_answers() -> None:
    keys, answers = controls()
    assert reader.control(keys, answers)["pass"]
    for i in range(3):
        answers[str(i)]["marks"].append(mark(2))
    assert not reader.control(keys, answers)["pass"]
    for i in range(3):
        answers[str(i)] = dict(unclear=True, lost=True)
    assert not reader.control(keys, answers)["pass"]


def test_reader_only_boundary_and_agreement_survive_no_power() -> None:
    keys, rows = controls()
    plan = {
        "controls": keys,
        "pages": {
            "X": dict(page="p", section="H", sheet="a", lines=2, copy=""),
            "R": dict(page="p", section="H", sheet="a", lines=2, copy="X"),
        },
    }
    first = dict(mark(1), after="ykorot")
    rows.update(X=answer("X", first, dict(mark(2), before="efgh", after="ykorot")), R=answer("R", first.copy()))
    line = dict(text="abcdykorot", bad=[], opens=False, marks=[4], spaces=[7])
    second = dict(line, text="efghykorot")
    data = {"ZL": {"p": [line, dict(second, marks=[])]}, "IT": {"p": [line, second]}}
    result = reader.evaluate(plan, rows, data)
    assert result["status"] == "measured"
    assert result["agreement"]["ZL"]["pages"]["p"]["reader_confirmed"] == 0.5
    assert result["agreement"]["ZL"]["sections"]["H"]["transcriber_confirmed"] == 1
    assert result["agreement"]["IT"]["total"]["both"] == 2
    assert result["repeat"]["total"]["both"] == 1
    assert result["starts"]["share"]["n"] == 2 and result["starts"]["share"]["estimate"] == 1
    assert result["starts"]["status"] == "too few"
    rows["X"]["marks"][0]["before"] = "XXXX"
    assert reader.evaluate(plan, rows, data)["agreement"]["ZL"]["total"]["unmapped"] == 1
    for i in range(3):
        rows[str(i)] = answer(str(i))
    failed = reader.evaluate(plan, rows, data)
    assert failed["status"] == "control failed" and "starts" not in failed and "agreement" not in failed


def test_private_manifests_and_cost() -> None:
    plan = build.read(build.OUT / "reader.json")
    pilots = [build.read(build.OUT / f) for f in ("pilot.json", "reader-pilot.json")]
    assert sum(len(p["calls"]) for p in pilots) * 2 <= 10
    assert build.read(build.OUT / "design.json")["calls"]["initial"] < 200
    jobs = {k: c["run"] for c in plan["calls"] for k in session.ids(c)}
    pages = plan["pages"]
    assert len(pages) == 138 and len({x["page"] for x in pages.values()}) == 125
    assert not any(x["page"].startswith("f90") or x["page"] == "f1r" for x in pages.values())
    assert not set(jobs).intersection(k for p in pilots for c in p["calls"] for k in session.ids(c))
    assert all(jobs[k] != jobs[x["copy"]] for k, x in pages.items() if x["copy"])
    assert {"reader.json", "reader-pilot.json"} <= set(pipeline.PREPARED)
    for pilot in (plan, pilots[1]):
        assert all(c["role"] == "read" and len(c["images"]) <= 6 for c in pilot["calls"])
        assert all(isinstance(n, int) for c in pilot["calls"] for n in c["tasks"].values())


def test_failed_flanks_leave_band_result() -> None:
    keys, rows = controls()
    plan = dict(controls=keys, pages={"Z": dict(page="p", section="H", sheet="A", lines=1, copy="")})
    rows["Z"] = answer("Z", mark(1))
    text = {"ZL": {"p": [dict(text="abcdykor", marks=[4])]}}
    for k in ("1", "2", "3"):
        rows[k]["marks"][0]["before"] = "?"
    report = reader.evaluate(plan, rows, text)
    assert report["agreement"]["ZL"]["total"]["band_reader_confirmed"] == 1
    assert "reader_confirmed" not in report["agreement"]["ZL"]["total"]
    assert report["starts"]["status"] == "control failed" and "share" not in report["starts"]


def test_planted_reader_answers_and_unique_addresses() -> None:
    for name in ("reader.json", "reader-pilot.json"):
        plan = build.read(build.OUT / name)
        keys = plan["controls"]
        rows = {
            k: answer(
                k,
                *(
                    dict(
                        line=x["line"], left=x["left"], right=x["right"], before=x["before"][-6:], after=x["after"][:6]
                    )
                    for x in v
                    if x["kind"] == "cross"
                ),
            )
            for k, v in keys.items()
        }
        check = reader.control(keys, rows)
        assert check["joined"] == check["cross"] == 88
        assert check["blank"] == check["miss"] == 40
        for c in plan["calls"]:
            if all(k in rows for k in session.ids(c)):
                session.parse(c, json.dumps(dict(rows=[rows[k] for k in session.ids(c)], complete=True)))
    assert reader.join([dict(text="abcdykor")] * 2, 1, mark(1)) is None
    assert reader.join([dict(text="abcdykor")], 1, mark(1)) == 4
    assert reader.join([dict(text="abcd?kor")], 1, mark(1)) == 4


def test_reader_census_has_no_mark_filter() -> None:
    from routes.v import bands, design, pictures

    frame = pages.frame()
    eligible = {p for p, v in design.index().items() if v and p in design.photos()}
    assert eligible - design.EXCEPTIONAL - {design.PILOT} == set(frame)
    assert all(int(k[1:-1]) in pictures.FOLIOS for k in frame if k.endswith("r"))
    guides = bands.table()
    assert min(y - x for k in frame for x, y in zip(guides[k], guides[k][1:], strict=False)) >= 12
    plan = build.read(build.OUT / "reader.json")
    assert sorted(v["page"] for v in plan["pages"].values() if not v["copy"]) == sorted(frame)
    assert pages.profile(plan) == build.read(build.OUT / "design.json")["1b"]["frame"]


def test_valid_reader_replay_cannot_be_repeated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from routes.v.tests.test_run import fake

    folder = tmp_path / "packets"
    call = packets.packet(folder, "RR", [("Q", Image.new("RGB", (80, 100), "white"))], "read", {"Q": 2})
    out = tmp_path / "jobs"
    fake(monkeypatch, ["{}", json.dumps(dict(rows=[answer("Q", mark(1))], complete=True))])
    session.run(out, folder, [call])
    session.run(out, folder, [call])
    assert [x["outcome"] for x in session.records(out)] == ["failed", "ok"]
    assert session.checked(out, folder, [call])["Q"]["marks"] == [mark(1)]
