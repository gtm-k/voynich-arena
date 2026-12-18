"""Fake sessions exercising the actual audit, retry and freeze paths."""

import json
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from arena import models
from arena.core.files import sha256
from routes.v import packets, pipeline, session

Row = dict[str, Any]


def fixture(tmp_path: Path) -> tuple[Path, Path, Row]:
    base, out = tmp_path / "images", tmp_path / "results"
    out.mkdir()
    call = packets.packet(base, "BXZQ", [("RNDK", Image.new("L", (50, 50), 180))], "grade", {})
    assert sorted(p.name for p in (base / "BXZQ").iterdir()) == ["RNDK.png"]
    assert all(x not in packets.prompt(call).lower() for x in ("f28v", "yk", "drawing", "triple", "predict", "high"))
    return out, base, call


def fake(monkeypatch: pytest.MonkeyPatch, replies: list[str], tool: bool = False) -> None:
    def run(args: list[str], request: Path, transcript: Path, *args2: object) -> list[str]:
        reply = replies.pop(0)
        Path(args[args.index("-o") + 1]).write_bytes(reply.encode())
        events: list[Row] = [{"type": "thread.started", "thread_id": request.name}, {"type": "turn.started"}]
        if tool:
            events.append({"type": "item.completed", "item": {"type": "command_execution", "command": "pwd"}})
        events += [
            {"type": "item.completed", "item": {"type": "agent_message", "text": reply}},
            {"type": "turn.completed"},
        ]
        transcript.write_bytes("".join(json.dumps(e) + "\n" for e in events).encode())
        return []

    monkeypatch.setattr(models, "_run", run)


GOOD = '{"rows":[{"id":"RNDK","unclear":true,"recognised":false,"left":0,"right":0,"height":0,"join":false}],'
GOOD += '"complete":true}'


def test_retry_then_freeze(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out, base, call = fixture(tmp_path)
    fake(monkeypatch, [GOOD.replace("RNDK", "ABCD"), GOOD])
    session.run(out, base, [call])
    session.run(out, base, [call])
    assert len((out / "calls.jsonl").read_text().splitlines()) == 2
    assert session.checked(out, base, [call])["RNDK"]["unclear"]
    lock = out / "lock.json"
    pipeline.freeze(lock, {"a": "1"}, session.checked(out, base, [call]))
    pipeline.verify(lock, {"a": "1"}, session.checked(out, base, [call]))
    with pytest.raises(ValueError):
        pipeline.verify(lock, {"a": "2"}, session.checked(out, base, [call]))
    with pytest.raises(FileExistsError):
        pipeline.freeze(lock, {"a": "1"}, {})
    next(out.glob("*.2.reply.txt")).write_bytes(b"{}")
    with pytest.raises(ValueError):
        session.checked(out, base, [call])


def test_twice_broken_is_lost(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out, base, call = fixture(tmp_path)
    fake(monkeypatch, ["{}", "{}"])
    session.run(out, base, [call])
    session.run(out, base, [call])
    assert len(session.records(out)) == 2
    assert session.checked(out, base, [call])["RNDK"]["lost"]


@pytest.mark.parametrize("decision", ["outside", "clear"])
def test_quarantine(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, decision: str) -> None:
    out, base, call = fixture(tmp_path)
    fake(monkeypatch, [GOOD], True)
    with pytest.raises(ValueError, match="two readers"):
        session.run(out, base, [call])
    alarm = next(out.glob("*.alarm.json"))
    proof = json.loads(alarm.read_bytes())
    assert "pwd" in str(proof) and proof["transcript_sha256"]

    def submit(readers: list[str]) -> None:
        votes = [dict(reader=k, decision=decision, reason="examined command and transcript") for k in readers]
        alarm.with_suffix(".votes.json").write_text(json.dumps(dict(alarm=sha256(alarm), votes=votes)))

    submit(["A", "A"])
    with pytest.raises(ValueError):
        session.run(out, base, [call])
    submit(["A", "B"])
    if decision == "outside":
        with pytest.raises(ValueError, match="void"):
            session.run(out, base, [call])
    else:
        fake(monkeypatch, [GOOD])
        session.run(out, base, [call])
        assert len(session.records(out)) == 2
        assert not session.checked(out, base, [call])["RNDK"].get("lost")


def test_stall_and_unrelated_failed_log(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out, base, call = fixture(tmp_path)

    def stalled(args: list[str], request: Path, transcript: Path, *rest: object) -> list[str]:
        transcript.write_bytes(b"")
        return ["stalled"]

    monkeypatch.setattr(models, "_run", stalled)
    session.run(out, base, [call])
    assert len(session.records(out)) == 2
    other = packets.packet(base, "OTHER", [("RNDQ", Image.new("L", (20, 20)))], "grade", {})
    fake(monkeypatch, [GOOD.replace("RNDK", "RNDQ")])
    session.run(out, base, [other])
    assert "RNDQ" in session.checked(out, base, [other])


def test_recovered_notice_and_fenced_progress(tmp_path: Path) -> None:
    path = tmp_path / "trial.jsonl"
    events: list[Row] = [
        {"type": "thread.started", "thread_id": "run"},
        {"type": "turn.started"},
        {"type": "error", "message": "Reconnecting..."},
        {"type": "item.completed", "item": {"type": "agent_message", "text": "```checking```"}},
        {"type": "item.completed", "item": {"type": "agent_message", "text": GOOD}},
        {"type": "turn.completed"},
    ]
    path.write_text("\n".join(map(json.dumps, events)))
    session.events(path, set())


def test_extra_file_fails_before_call(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out, base, call = fixture(tmp_path)
    (base / "BXZQ" / "key.txt").write_bytes(b"x")
    fake(monkeypatch, [])
    with pytest.raises(ValueError):
        session.run(out, base, [call])


def test_one_join(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        pipeline.verify(tmp_path / "lock.json", {}, {})
    pipeline.claim(tmp_path)
    with pytest.raises(FileExistsError):
        pipeline.claim(tmp_path)


def test_alignment() -> None:
    target = {"text": "abcdekal", "start": 3, "pair": ["d", "e"]}
    window = [{"sign": c, "box": [i * 30, 20, i * 30 + 25, 55]} for i, c in enumerate("abcdekal")]
    assert packets.align(target, window) == [[90, 20, 115, 55], [120, 20, 145, 55]]
    assert packets.align(target, window[4:]) is None
    assert packets.align(target, window + window) is None


def test_reversed_ink_boxes_excluded() -> None:
    target = {"text": "ab", "start": 0, "pair": ["a", "b"]}
    window = [{"sign": "a", "box": [300, 10, 340, 50]}, {"sign": "b", "box": [100, 10, 140, 50]}]
    assert packets.boxes(target, {"unclear": False, "window": window, "detail": 1}) is None


def test_bad_record_cannot_buy_retry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out, base, call = fixture(tmp_path)
    fake(monkeypatch, [GOOD])
    session.run(out, base, [call])
    log = out / "calls.jsonl"
    row = json.loads(log.read_bytes())
    row.update(outcome="failed", faults=["disagree"])
    log.write_text(json.dumps(row) + "\n")
    with pytest.raises(ValueError, match="valid answer marked failed"):
        session.run(out, base, [call])


def test_duplicate_thread(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out, base, call = fixture(tmp_path)
    fake(monkeypatch, [GOOD])
    session.run(out, base, [call])
    transcript = next(out.glob("*.transcript.jsonl"))
    threads: set[str] = set()
    session.events(transcript, threads)
    with pytest.raises(ValueError):
        session.events(transcript, threads)


def test_progress_is_not_an_answer(tmp_path: Path) -> None:
    path = tmp_path / "trial.jsonl"
    events: list[Row] = [
        {"type": "thread.started", "thread_id": "run"},
        {"type": "turn.started"},
        {"type": "item.completed", "item": {"type": "agent_message", "text": "Checking images."}},
        {"type": "item.completed", "item": {"type": "agent_message", "text": GOOD}},
        {"type": "turn.completed"},
    ]
    path.write_text("\n".join(map(json.dumps, events)))
    session.events(path, set())
    events[2]["item"]["text"] = GOOD
    path.write_text("\n".join(map(json.dumps, events)))
    with pytest.raises(ValueError):
        session.events(path, set())


def test_later_thread_reuse_cannot_poison_first_lock(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out, base, call = fixture(tmp_path)
    first, second = out / "runs" / "2", out / "runs" / "3"
    fake(monkeypatch, [GOOD, GOOD])
    session.run(first, base, [call])
    # This simulator uses the request name as thread id. Reusing it in another log must hold only the second job.
    with pytest.raises(session.Hold):
        session.run(second, base, [call])
    assert session.checked(first, base, [call])["RNDK"]["unclear"]
