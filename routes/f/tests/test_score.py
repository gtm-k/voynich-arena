"""Scoring on made replies. An extract is replaced by a made text, so no test can score the manuscript."""
from __future__ import annotations

import dataclasses
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from arena import models
from arena.models import CallRecord, finish
from arena.report import collect
from routes.f import folders, packets, run, score

SALT = "test"


@pytest.fixture(scope="module")
def texts() -> list[packets.Text]:
    with pytest.MonkeyPatch.context() as patch:
        def made(shape: int) -> packets.Text:
            t = packets.negative(2, 500 + shape)
            return dataclasses.replace(t, kind=packets.EXTRACT, name=f"made {shape}")
        patch.setattr(packets, "extract", made)
        return packets.texts(SALT)


def disguised(p: packets.Packet, key: dict[str, Any]) -> dict[str, Any]:
    """The true key in the signs of the packet; glyphs that the packet does not show are left out."""
    new = {g: s for s, g in p.back.items()}

    def rows(name: str, field: str) -> list[dict[str, Any]]:
        return [{**x, field: "".join(new[g] for g in x[field])} for x in key.get(name, []) if set(x[field]) <= set(new)]
    units, codes = rows("units", "glyphs"), rows("codes", "word")
    return {**key, "units": units, **({"codes": codes} if codes else {})}


def answer(language: str = "abstain", key: Any = None, voynich: bool = False) -> dict[str, Any]:
    return {"language": language, "key": key, "is_voynich": voynich, "note": "x", "complete": True}


def put(at: Path, reply: str, files: tuple[str, ...] = folders.NEEDED, outside: str = "") -> None:
    """A made Codex transcript with its record."""
    at.mkdir(parents=True, exist_ok=True)
    n = len(score.records(at)) + 1
    read = [f"cat {x}" for x in files] + ([f"cat {outside}"] if outside else [])
    rows: list[dict[str, Any]] = [{"type": "thread.started"}, {"type": "turn.started"}]
    rows += [{"type": "item.completed", "item": {"id": i, "type": "command_execution", "command": c}}
             for i, c in enumerate(read)]
    rows += [{"type": "item.completed", "item": {"id": "z", "type": "agent_message", "text": reply}},
             {"type": "turn.completed"}]
    path = at / f"t{n}.jsonl"
    path.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    start = "2026-12-17T00:00:00+00:00"
    finish(CallRecord("r", n, "x", "m", "0" * 64, {}, start, start), at, path, None, folders.REPLY, allow=at / "in",
           request="ask", cwd=str(at / "in"))


def test_true_keys_are_read_under_2_1(texts: list[packets.Text]) -> None:
    for p in packets.packets(SALT, "astra", texts):
        t = texts[p.text]
        if t.kind == packets.CONTROL:
            assert t.key
            row = score.judge(t, p, answer(t.language, disguised(p, t.key)))
            assert row["answer"] == "key" and row["edit_distance_share"] < 0.05, row
            assert row["rules"]["2.1"]["read"] and list(row["rules"]) == ["2.2", "2.1"]
    assert len(score.true_keys(texts)) == 4


def test_answers_that_are_no_reading(texts: list[packets.Text]) -> None:
    p = next(p for p in packets.packets(SALT, "astra", texts) if p.text == 0)
    t = texts[0]
    assert t.key
    assert score.judge(t, p, answer())["answer"] == "abstain"
    assert score.judge(t, p, None, "cut off")["answer"] == "unusable"
    assert score.judge(t, p, answer("latin", None))["answer"] == "invalid key"
    assert score.judge(t, p, answer("latin", "text"))["answer"] == "invalid key"
    assert score.judge(t, p, answer("italian", disguised(p, t.key)))["answer"] == "invalid key"  # two languages
    wrong = disguised(p, t.key)
    outs = [u["out"] for u in wrong["units"]]
    wrong["units"] = [{**u, "out": o} for u, o in zip(wrong["units"], outs[1:] + outs[:1], strict=True)]
    row = score.judge(t, p, answer("latin", wrong))
    assert not row["rules"]["2.1"]["read"] and row["edit_distance_share"] > 0.3


def test_nothing_is_scored_before_every_call_has_ended(texts: list[packets.Text], tmp_path: Path) -> None:
    dealt = {m: packets.packets(SALT, m, texts) for m in packets.MODELS}
    good = json.dumps(answer())
    for m in packets.MODELS:
        for n in range(1, 13):
            if (m, n) != ("fable", 12):
                put(score.place(tmp_path, m, n), good)
    with pytest.raises(score.NotReady, match="fable/12"):
        score.report(tmp_path, texts, dealt, {})
    put(score.place(tmp_path, "fable", 12), "cut")                       # one failed try: the second is still open
    with pytest.raises(score.NotReady):
        score.report(tmp_path, texts, dealt, {})
    put(score.place(tmp_path, "fable", 12), "cut")
    found = score.report(tmp_path, texts, dealt, {})
    total = [found["models"][m]["counts"][k] for m in packets.MODELS for k in ("control", "negative", "extract")]
    assert sum(x["abstain"] for x in total) == 23 and sum(x["unusable"] for x in total) == 1
    tries = found["models"]["fable"]["tries"]
    assert (tries["calls"], tries["ok"], tries["failed"]) == (13, 11, 2)
    assert [(x["packet"], x["try"]) for x in tries["lost calls"]] == [(12, 1), (12, 2)]
    assert tries["lost calls"][0]["reasons"]


def test_a_parked_model_is_named_and_has_no_counts(texts: list[packets.Text], tmp_path: Path) -> None:
    dealt = {m: packets.packets(SALT, m, texts) for m in packets.MODELS}
    for n in range(1, 13):
        put(score.place(tmp_path, "astra", n), json.dumps(answer()))
    found = score.report(tmp_path, texts, dealt, {"fable": "why"})
    assert found["models"]["fable"] == {"parked": "why"}
    assert found["models"]["astra"]["counts"]["control"]["abstain"] == 4
    put(score.place(tmp_path, "fable", 1), json.dumps(answer()))
    with pytest.raises(RuntimeError, match="there are calls"):
        score.report(tmp_path, texts, dealt, {"fable": "why"})


def test_a_reply_counts_only_with_its_audit_and_its_inputs(tmp_path: Path) -> None:
    good = json.dumps(answer())
    put(tmp_path / "a", good)
    assert score.reply_of(tmp_path / "a") == (answer(), "")
    put(tmp_path / "b", good, files=("text.txt", "key-format.md"))
    assert score.reply_of(tmp_path / "b")[0] is None and "languages.json" in score.reply_of(tmp_path / "b")[1]
    put(tmp_path / "c", good, outside="C:/elsewhere/file.txt")
    assert score.reply_of(tmp_path / "c")[0] is None and score.ended(tmp_path / "c")      # no second try


SEQUENCES = [(["ok"], 1), (["audit-failed", "failed", "ok"], 1), (["failed", "ok"], 2), (["failed", "failed", "ok"], 2),
             (["failed", "audit-failed", "ok"], 2)]


@pytest.mark.parametrize(("ends", "calls"), SEQUENCES)
def test_there_are_two_tries_at_most(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ends: list[str],
                                     calls: int) -> None:
    folder, results, seen = tmp_path / "in", tmp_path / "out", []
    folder.mkdir()
    at = score.place(results, "astra", 1)

    def made(args: Any, request: Any, transcript: Path, *rest: Any) -> list[str]:
        assert not score.ended(at)                                  # while a try runs, nothing may be scored
        seen.append(end := ends[len(seen)])
        command = "cat C:/elsewhere/x.txt" if end == "audit-failed" else "cat text.txt"
        rows = [{"type": "item.completed", "item": {"id": "1", "type": "command_execution", "command": command}}]
        reply = "cut" if end == "failed" else json.dumps(answer())
        rows.append({"type": "item.completed", "item": {"id": "2", "type": "agent_message", "text": reply}})
        transcript.write_text("\n".join(map(json.dumps, [{"type": "thread.started"}, {"type": "turn.started"}, *rows,
                                                          {"type": "turn.completed"}])), encoding="utf-8")
        return []
    monkeypatch.setattr(models, "_run", made)
    monkeypatch.setattr(run, "RESULTS", results)
    monkeypatch.setattr(run, "_read", lambda _: {"dealt": {"astra": [{"packet": 1, "folder": str(folder)}]}})
    (folder / "key-format.md").write_text("x")
    monkeypatch.setattr(folders, "prompt", lambda *_: "ask")
    for _ in range(2):                                              # a second start makes no new call
        run.astra()
        assert [x["outcome"] for x in score.records(at)] == seen == ends[:calls] and score.ended(at)


def test_an_interrupted_packet_stops_with_its_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run, "RESULTS", tmp_path)
    monkeypatch.setattr(run, "_read", lambda _: {"dealt": {"astra": [{"packet": 1, "folder": "x"}]}})
    put(score.place(tmp_path, "astra", 1), "cut")                     # one failed try, and the second never came
    with pytest.raises(RuntimeError, match="interrupted packets.*01.*NN-broken"):
        run.astra()


def test_the_second_set_has_its_own_calls_and_report(texts: list[packets.Text], tmp_path: Path,
                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    dealt = {m: [{"packet": p.number, "folder": f"{m}/{p.number}", "signs": p.back, "input_sha256": {}}
                 for p in packets.packets(SALT, m, texts)] for m in packets.MODELS}
    asked = []
    monkeypatch.setattr(run, "RESULTS", tmp_path)
    (tmp_path / "run.json").write_text(json.dumps({"salt": SALT}), encoding="utf-8")
    (tmp_path / "packets.json").write_text(json.dumps({"dealt": dealt}), encoding="utf-8")
    monkeypatch.setattr(packets, "texts", lambda _: texts)

    def ask(name: str, folder: Path, out: Path) -> None:
        asked.append((name, folder))
        put(out, json.dumps(answer()))
        about = {"run_id": name, "role": "astra", "model": run.ASTRA, "input_sha256": {},
                 "brief_sha256": hashlib.sha256(folders.prompt_at(folder.as_posix(), "astra").encode()).hexdigest()}
        (out / "calls.jsonl").write_text(json.dumps(score.records(out)[0] | about) + "\n", encoding="utf-8")
    monkeypatch.setattr(run, "ask_astra", ask)
    run.main(["astra-2"])
    assert sorted(asked) == [(f"f-astra-2-{n:02d}-1", Path(f"fable/{n}")) for n in range(1, 13)]
    assert not (tmp_path / "astra").exists() and not (tmp_path / "fable").exists()
    run.main(["score-2"])
    found = json.loads((tmp_path / "astra-2" / "report.json").read_text(encoding="utf-8"))
    assert list(found["models"]) == ["astra-2"] and found["models"]["astra-2"]["counts"]["control"]["abstain"] == 4
    kinds = {p.number: texts[p.text].kind for p in packets.packets(SALT, "fable", texts)}
    assert {x["packet"]: x["kind"] for x in found["models"]["astra-2"]["packets"]} == kinds
    assert not (tmp_path / "report.json").exists()
    assert run.main(["score-2"]) == 0                                  # the same as the stored report
    stored = tmp_path / "astra-2" / "report.json"
    stored.write_text(stored.read_text(encoding="utf-8").replace('"abstain": 4', '"abstain": 3', 1), encoding="utf-8")
    before = stored.read_bytes()
    assert run.main(["score-2"]) != 0 and stored.read_bytes() == before


def test_another_transcript_in_its_place_is_found(tmp_path: Path) -> None:
    put(tmp_path / "a", json.dumps(answer()))
    put(tmp_path / "b", json.dumps(answer(voynich=True)))
    (tmp_path / "a" / "t1.jsonl").write_bytes((tmp_path / "b" / "t1.jsonl").read_bytes())
    with pytest.raises(RuntimeError, match="not the transcript that was audited"):
        score.reply_of(tmp_path / "a")


def test_a_key_with_too_many_decimals_is_not_rounded(texts: list[packets.Text], tmp_path: Path) -> None:
    p = next(p for p in packets.packets(SALT, "astra", texts) if p.text == 0)
    assert texts[0].key
    good = json.dumps(answer("latin", disguised(p, texts[0].key)))
    exact = good.replace("1.0", "1.0000000000000001", 1)
    for name, reply in (("a", good), ("b", f"```json\n{good}\n```"), ("c", exact)):
        put(tmp_path / name, reply)
    rows = [score.judge(texts[0], p, *score.reply_of(tmp_path / x)) for x in "abc"]
    assert [r["answer"] for r in rows] == ["key", "key", "invalid key"] and "6 decimals" in rows[2]["why"]


def test_blindness_rule() -> None:
    def rows(right: int, wrong: int) -> list[dict[str, Any]]:
        return [{"kind": packets.EXTRACT, "answer": "abstain", "says_voynich": i < right} for i in range(4)] + \
               [{"kind": packets.NEGATIVE, "answer": "abstain", "says_voynich": i < wrong} for i in range(8)]
    seen = {(r, w): score.counts(rows(r, w))["guess"]["blind"] for r, w in ((2, 0), (3, 2), (4, 0), (3, 3), (4, 3))}
    assert seen == {(2, 0): True, (3, 2): False, (4, 0): False, (3, 3): True, (4, 3): True}


@pytest.mark.parametrize(("right", "no_extract", "wrong", "no_other", "blind"), [
    (0, 4, 0, 8, "undetermined"), (4, 0, 0, 8, "undetermined"), (4, 0, 0, 2, False), (2, 1, 0, 0, "undetermined"),
    (1, 1, 0, 0, True), (0, 4, 3, 0, True), (3, 1, 2, 0, False)])
def test_missing_guesses(right: int, no_extract: int, wrong: int, no_other: int, blind: bool | str) -> None:
    rows: list[dict[str, Any]] = []
    for kind, size, yes, gone in ((packets.EXTRACT, 4, right, no_extract), (packets.NEGATIVE, 8, wrong, no_other)):
        rows += [{"kind": kind, "answer": "unusable"}] * gone
        rows += [{"kind": kind, "answer": "abstain", "says_voynich": i < yes} for i in range(size - gone)]
    got = score.counts(rows)["guess"]
    assert got["blind"] == blind and got["missing guesses"] == {"extracts": no_extract, "others": no_other}


def test_the_decoder_of_the_folder(texts: list[packets.Text], tmp_path: Path) -> None:
    for p in packets.packets(SALT, "astra", texts):
        t = texts[p.text]
        if t.kind != packets.CONTROL or not t.key:
            continue
        folder = tmp_path / f"{p.number}"
        folders.make(folder, p)
        done = subprocess.run([sys.executable, "decode.py"], cwd=folder, capture_output=True,
                              input=json.dumps(disguised(p, t.key)).encode())
        assert done.returncode == 0, done.stderr
        assert done.stdout.decode().startswith("valid; covered 1.000")
        bad = subprocess.run([sys.executable, "decode.py"], cwd=folder, capture_output=True, input=b"{}")
        assert bad.returncode == 1 and b"not valid" in bad.stderr


@pytest.mark.parametrize("damage", ["audit", "gone"])
def test_a_credited_reply_without_a_passed_audit_fails_the_replay_and_the_report(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], damage: str) -> None:
    """f-astra-04 is a control that was read. The stored counts stay as they are, so the two must differ."""
    results = tmp_path / "results" / "f"
    shutil.copytree(run.RESULTS, results)
    monkeypatch.setattr(run, "RESULTS", results)
    assert run.main(["score"]) == 0 and run.replay(results)[1] == []
    at = results / "astra" / "04" / "calls.jsonl"
    row = json.loads(at.read_text(encoding="utf-8"))
    row["audit"]["passed"] = False
    at.write_text("" if damage == "gone" else json.dumps(row | {"outcome": "audit-failed"}) + "\n", encoding="utf-8")
    if damage == "audit":
        assert run.main(["score"]) == 1 and "read, rule 2.2: stored 4, computed 3" in capsys.readouterr().out
    faults = collect.collect(tmp_path).faults
    assert any(x.startswith("f, first set:") for x in faults)


@pytest.mark.parametrize(("field", "value"), [
    ("run_id", "f-astra-05-1"), ("role", "x"), ("model", "x"), ("brief_sha256", "0" * 64),
    ("input_sha256", {"text.txt": "0" * 64})])
@pytest.mark.parametrize("name", ["astra", "astra-2"])
def test_a_call_about_another_packet_or_question_is_a_difference(tmp_path: Path, name: str, field: str,
                                                                 value: Any) -> None:
    """The reply itself stays as it is, so the counts do not change. Packet 4 is a control that was read."""
    results = tmp_path / "f"
    shutil.copytree(run.RESULTS, results)
    at = results / name / "04" / "calls.jsonl"
    row = json.loads(at.read_text(encoding="utf-8"))
    at.write_text(json.dumps(row | {field: value}, ensure_ascii=False) + "\n", encoding="utf-8")
    found = run.replay(results if name == "astra" else results / name)[1]
    assert any("packet 4" in x and field in x for x in found) and any("calls.jsonl" in x for x in found)


def test_a_good_try_after_a_failed_audit_is_a_difference(tmp_path: Path) -> None:
    """The contract allows a second try after a broken reply, and none after a failed audit."""
    results = tmp_path / "f"
    shutil.copytree(run.RESULTS, results)
    at = results / "astra" / "04" / "calls.jsonl"
    row = json.loads(at.read_text(encoding="utf-8"))
    bad = row | {"outcome": "audit-failed", "audit": {"passed": False, "reasons": ["x"]}}
    at.write_text("".join(json.dumps(x) + "\n" for x in (bad, row | {"attempt": 2})), encoding="utf-8")
    assert any("packet 4: a try that the rule does not allow" in x for x in run.replay(results)[1])


@pytest.mark.parametrize("name", ["../x", "//host/share", "//host/share/x.jsonl", "..", "", "a/b", "a\\b", "C:x",
                                  "C:/x", "a:b", "x.jsonl\n", ".hidden", "NUL", None, 3])
def test_a_transcript_name_from_a_record_opens_nothing_outside_its_folder(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: Any) -> None:
    results = tmp_path / "results" / "f"
    shutil.copytree(run.RESULTS, results)
    at = results / "astra" / "04" / "calls.jsonl"
    row = json.loads(at.read_text(encoding="utf-8"))
    at.write_text(json.dumps(row | {"transcript": name}) + "\n", encoding="utf-8")
    opened: list[Path] = []

    def hashed(path: Path) -> str:
        opened.append(path)
        return str(row["transcript_sha256"])
    monkeypatch.setattr(score, "sha256", hashed)
    monkeypatch.setattr(score, "unread", lambda path: opened.append(path) or [])
    with pytest.raises(RuntimeError, match="not a plain file name"):
        score.reply_of(at.parent)
    assert opened == []
    monkeypatch.undo()
    faults = collect.collect(tmp_path).faults
    assert any(x.startswith("f, first set:") and "not a plain file name" in x for x in faults)


@pytest.mark.parametrize("name", ["astra", "astra-2"])
def test_stored_set_replays_by_version_with_official_first(name: str) -> None:
    folder = run.RESULTS if name == "astra" else run.RESULTS / name
    before = (folder / "report.json").read_bytes()
    report, faults = run.replay(folder)
    assert not faults
    assert (folder / "report.json").read_bytes() == before
    assert report["models"][name] == json.loads(before)["models"][name]
    assert all(list(t) == ["control", "2.2", "2.1"] for t in report["true keys of the controls"])
    assert all(list(p["rules"]) == ["2.2", "2.1"] for p in report["models"][name]["packets"] if "rules" in p)
    if name == "astra":
        assert "second set" in report["models"]["fable"]["parked"]
