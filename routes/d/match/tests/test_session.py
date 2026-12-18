"""Small packets and recorded events only. The process that would call Astra is replaced."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from arena import models
from arena.core.files import sha256, write_text
from routes.d.match import cards, session
from routes.d.match.common import Row

GOOD = '{"rows":[{"x":"AAA","matches":["CCC"]},{"x":"BBB","matches":[]}],"complete":true}'
EMPTY = GOOD.replace('["CCC"]', '[]')
UNFINISHED = '{"complete":false}'
FENCED = f"```json\n{GOOD}\n```"


def packet(base: Path, count: int = 1, who: str = "m1") -> Row:
    source = base / who
    source.mkdir()
    calls = []
    for n in range(count):
        name = f"card-{n}.png"
        call = {"run": f"{who}-job-{n}", "measure": "M1", "images": {name: ["AAA", "BBB", "CCC", "-", "-"]},
                "prompt": f"prompt-{n}.txt", "groups": [["AAA"], ["BBB"]], "y": ["CCC"],
                "allowed": {"AAA": ["CCC", "BBB"], "BBB": ["CCC"]}}
        (source / name).write_bytes(b"stand-in")
        write_text(source / str(call["prompt"]), cards.prompt(call))
        calls.append(call)
    return {"who": who, "calls": calls, "aliases": {"AAA": "a", "BBB": "b", "CCC": "c"},
            "sha256": models.hash_inputs(source)}


def events(thread: str, messages: list[str]) -> list[Row]:
    return [{"type": "thread.started", "thread_id": thread}, {"type": "turn.started"},
            *[{"type": "item.completed", "item": {"type": "agent_message", "text": s}} for s in messages],
            {"type": "turn.completed"}]


def lines(path: Path, rows: list[Row]) -> None:
    write_text(path, "".join(json.dumps(row) + "\n" for row in rows))


def scripted(monkeypatch: pytest.MonkeyPatch, *turns: list[str], thread: str | None = None) -> None:
    replies = iter(turns)

    def emit(args: list[str], request: Path, transcript: Path, errors: Path, cap: float, stall: float) -> list[str]:
        messages = next(replies)
        lines(transcript, events(thread or request.name, messages))
        write_text(Path(args[args.index("-o") + 1]), messages[-1])
        write_text(errors, "")
        return []

    monkeypatch.setattr(models, "_run", emit)


@pytest.mark.parametrize("bad", [
    [GOOD.replace("AAA", "ZZZ")], ['{"rows":[{"x":"BBB","matches":[]},{"x":"AAA","matches":["CCC"]}],"complete":true}'],
    [GOOD.replace('["CCC"]', '["CCC","CCC"]')], [GOOD.replace('["CCC"]', '["AAA"]')],
    [FENCED], [UNFINISHED], [EMPTY.replace("true", "false")], [GOOD, EMPTY], [EMPTY, GOOD],
    [UNFINISHED, GOOD], [FENCED, GOOD], ['I will use "complete":false if I cannot compare every pair.', GOOD],
], ids=["wrong-x", "order", "duplicate", "unoffered", "fence", "unfinished", "false-with-rows",
        "match-then-empty", "empty-then-match", "unfinished-then-match", "fence-then-match", "progress-with-field"])
def test_invalid_turn_uses_the_retry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bad: list[str]) -> None:
    out = tmp_path / "out"
    m = packet(tmp_path)
    scripted(monkeypatch, bad, ["Checking the remaining cards.", GOOD])
    session.run(out, tmp_path, "m1", m)
    assert [(r["attempt"], r["outcome"]) for r in session.records(out)] == [(1, "failed"), (2, "ok")]
    assert session.checked(out, tmp_path, m, set())["pairs"] == [["a", "c"]]


def test_two_failures_stop_now_and_on_restart(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = tmp_path / "out"
    m = packet(tmp_path, 2)
    scripted(monkeypatch, [UNFINISHED], [FENCED])
    for _ in range(2):
        with pytest.raises(ValueError, match="job-0.*void"):
            session.run(out, tmp_path, "m1", m)
        assert [r["outcome"] for r in session.records(out)] == ["failed", "failed"]
        assert not (tmp_path / "jobs/m1-job-1").exists()
        with pytest.raises(ValueError):
            session.checked(out, tmp_path, m, set())
    # A command for a different set of jobs must also see the terminal failure in the common log.
    other = packet(tmp_path, who="m2")
    with pytest.raises(ValueError, match="job-0.*void"):
        session.run(out, tmp_path, "m2", other)


@pytest.mark.parametrize(("fault", "reason"), [
    ("command", "used a tool"),
    ("thread", "expected a fresh single turn"),
    ("copy", "changed reply"),
])
def test_d2_refusal_stops_both_manifests(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                        fault: str, reason: str) -> None:
    out = tmp_path / "out"
    m1, m2 = packet(tmp_path, 2), packet(tmp_path, who="m2")
    second = events("first" if fault == "thread" else "second", [GOOD])
    if fault == "command":
        second.insert(2, {"type": "item.completed", "item": {"type": "command_execution", "command": "Get-ChildItem"}})
    turns = iter([(events("first", [UNFINISHED]), UNFINISHED), (second, EMPTY if fault == "copy" else GOOD)])

    def emit(args: list[str], request: Path, transcript: Path, errors: Path, cap: float, stall: float) -> list[str]:
        rows, reply = next(turns)
        lines(transcript, rows)
        write_text(Path(args[args.index("-o") + 1]), reply)
        return []

    monkeypatch.setattr(models, "_run", emit)
    with pytest.raises(ValueError, match=reason):
        session.run(out, tmp_path, "m1", m1)
    log = session.records(out)
    assert [r["outcome"] for r in log] == ["failed", "audit-failed"]
    assert log[1]["audit"]["passed"] is False and any(reason in f for f in log[1]["faults"])
    for m in (m1, m2):
        with pytest.raises(ValueError, match="m1-job-0 failed audit. Session void"):
            session.run(out, tmp_path, m["who"], m)
    assert session.records(out) == log
    assert [p.name for p in (tmp_path / "jobs").iterdir()] == ["m1-job-0"]


@pytest.mark.parametrize("started", [False, True], ids=["no-start", "exit-after-answer"])
def test_process_failure_voids_first_attempt(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, started: bool) -> None:
    out = tmp_path / "out"
    m = packet(tmp_path)

    def fail(args: list[str], request: Path, transcript: Path, errors: Path, cap: float, stall: float) -> list[str]:
        if not started:
            transcript.touch()
            return ["codex did not start: OSError"]
        lines(transcript, events("first", [GOOD]))
        write_text(Path(args[args.index("-o") + 1]), GOOD)
        return ["codex ended with code 1"]

    monkeypatch.setattr(models, "_run", fail)
    for _ in range(2):
        with pytest.raises(ValueError, match="void"):
            session.run(out, tmp_path, "m1", m)
    assert [(r["attempt"], r["outcome"]) for r in session.records(out)] == [(1, "audit-failed")]


def test_thread_from_other_manifest_voids_first_attempt(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = tmp_path / "out"
    m1, m2 = packet(tmp_path), packet(tmp_path, who="m2")
    scripted(monkeypatch, [GOOD], [GOOD], thread="shared")
    session.run(out, tmp_path, "m1", m1)
    with pytest.raises(ValueError, match="expected a fresh single turn"):
        session.run(out, tmp_path, "m2", m2)
    with pytest.raises(ValueError, match="m2-job-0 failed audit"):
        session.run(out, tmp_path, "m1", m1)
    assert [r["outcome"] for r in session.records(out)] == ["ok", "audit-failed"]


def test_unlogged_retry_is_preserved(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = tmp_path / "out"
    m = packet(tmp_path)
    scripted(monkeypatch, [UNFINISHED])
    orphan = out / "m1-job-0.match.2.reply.txt"
    write_text(orphan, GOOD)
    with pytest.raises(ValueError, match="unlogged"):
        session.run(out, tmp_path, "m1", m)
    assert orphan.read_text() == GOOD
    assert not (out / "calls.jsonl").exists()


def test_resume_only_the_unused_attempt(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = tmp_path / "out"
    m = packet(tmp_path, 2)
    scripted(monkeypatch, [UNFINISHED], [GOOD], [EMPTY])
    append = models.append_record

    def interrupt(folder: Path, record: models.CallRecord) -> None:
        append(folder, record)
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(models, "append_record", interrupt)
        with pytest.raises(KeyboardInterrupt):
            session.run(out, tmp_path, "m1", m)
    old = models.hash_inputs(out)
    log = (out / "calls.jsonl").read_bytes()
    session.run(out, tmp_path, "m1", m)
    session.run(out, tmp_path, "m1", m)
    assert (out / "calls.jsonl").read_bytes().startswith(log)
    assert all(sha256(out / name) == h for name, h in old.items() if name != "calls.jsonl")
    assert [(r["run_id"], r["attempt"]) for r in session.records(out)] == [
        ("m1-job-0", 1), ("m1-job-0", 2), ("m1-job-1", 1)]
    assert session.checked(out, tmp_path, m, set())["pairs"] == [["a", "c"]]


@pytest.mark.parametrize(("fault", "reason"), [
    ("two answers", "two answer messages in one attempt"),
    ("three attempts", "incomplete or duplicate attempts"),
    ("prior success", "incomplete or duplicate attempts"),
    ("thread", "expected a fresh single turn"),
    ("two turns", "expected a fresh single turn"),
    ("changed reply", "changed reply"),
    ("changed failed reply", "changed reply"),
    ("false failure", "valid answer marked as failed"),
])
def test_checked_refuses_bad_history(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fault: str, reason: str) -> None:
    out = tmp_path / "out"
    m = packet(tmp_path)
    scripted(monkeypatch, [UNFINISHED], [EMPTY])
    session.run(out, tmp_path, "m1", m)
    log = session.records(out)
    first, last = log
    match fault:
        case "three attempts":
            log.insert(1, {**first, "attempt": 2})
            last["attempt"] = 3
        case "prior success":
            first["outcome"] = "ok"
        case "thread" | "two turns" | "two answers":
            thread = "m1-job-0.match.1.request.txt" if fault == "thread" else "new"
            modified = events(thread, [GOOD, EMPTY] if fault == "two answers" else [EMPTY])
            if fault == "two turns":
                modified += events(thread, [EMPTY])[1:]
            path = out / last["transcript"]
            lines(path, modified)
            last["transcript_sha256"] = sha256(path)
        case "changed reply" | "changed failed reply":
            which = last if fault == "changed reply" else first
            write_text(out / which["reply"], GOOD)
        case "false failure":
            path = out / first["transcript"]
            lines(path, events("old", [GOOD]))
            first["transcript_sha256"] = sha256(path)
            write_text(out / first["reply"], GOOD)
            first["reply_sha256"] = sha256(out / first["reply"])
    lines(out / "calls.jsonl", log)
    with pytest.raises(ValueError, match=reason):
        session.checked(out, tmp_path, m, set())
