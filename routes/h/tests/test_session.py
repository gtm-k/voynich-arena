"""The session file of Codex: everything that it did stays, and what is not known stops the conversion."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from arena.audit import audit, read_transcript
from routes.h import close, session
from routes.h.tests.test_close import SHIPPED, attempt


def event(kind: str, **load: Any) -> dict[str, Any]:
    return {"type": "event_msg", "payload": {"type": kind, **load}}


def item(kind: str, **load: Any) -> dict[str, Any]:
    return event("item_completed", item={"type": kind, "id": "i", **load})


def call(name: str = "exec", number: str = "c1", script: str = "await tools.exec_command({cmd:'cat kit.py'})",
         ) -> dict[str, Any]:
    load = {"type": "custom_tool_call", "name": name, "call_id": number, "input": script}
    return {"type": "response_item", "payload": load}


def rows(folder: Path, extra: list[dict[str, Any]] | None = None, image: str = "images/1.jpg") -> list[dict[str, Any]]:
    url = "file:///" + folder.as_posix()
    return [
        {"type": "session_meta", "payload": {"id": "s", "cwd": str(folder), "creator_user_id": "somebody"}},
        event("task_started"), item("UserMessage", content=[{"type": "text", "text": "ask"}]), event("token_count"),
        call(), item("CommandExecution", command=["C:/x/pwsh.exe", "-Command", "cat kit.py"], cwd=url,
                     status="completed", aggregated_output="data:image/png;base64,AAAA"),
        {"type": "response_item", "payload": {"type": "custom_tool_call_output", "call_id": "c1", "output": "much"}},
        item("FileChange", changes={str(folder / "a.py"): {"type": "update", "move_path": str(folder / "b.py")}}),
        item("ImageView", path=f"{url}/{image}"), item("Reasoning"), *(extra or []),
        item("AgentMessage", content=[{"type": "Text", "text": "done"}]), event("task_complete")]


def output(number: str = "c2") -> dict[str, Any]:
    load = {"type": "custom_tool_call_output", "call_id": number, "output": "much"}
    return {"type": "response_item", "payload": load}


def text(given: list[dict[str, Any]]) -> str:
    return "".join(json.dumps(x) + "\n" for x in given)


def test_every_action_stays_and_the_audit_can_read_it(tmp_path: Path) -> None:
    got = session.convert(text(rows(tmp_path)))
    calls = read_transcript(got, "?").calls
    assert [(c.kind, c.text) for c in calls] == [
        ("command", "cat kit.py"), ("path", str(tmp_path / "a.py")), ("path", str(tmp_path / "b.py")),
        ("path", f"{tmp_path.as_posix()}/images/1.jpg")]
    assert calls[0].cwd == tmp_path.as_posix() and session.request(got) == "ask"
    assert "base64" not in got and "somebody" not in got and "much" not in got
    for name, image, passed in (("a", "images/1.jpg", True), ("b", "../other/1.jpg", False)):
        (tmp_path / name).write_text(session.convert(text(rows(tmp_path / "in", image=image))), encoding="utf-8")
        seen = audit(tmp_path / name, deny=None, allow=str(tmp_path / "in"), request="ask", cwd=str(tmp_path / "in"))
        assert seen.passed is passed, seen.reasons


@pytest.mark.parametrize(("extra", "fault"), [
    ([{"type": "new_row", "payload": {}}] * 2, "'row new_row': 2"),
    ([event("new_event")], "'row event_msg new_event': 1"),
    ([item("WebSearch", query="x")], "'item WebSearch': 1"),
    ([call("other", "c1"), rows(Path("C:/x"))[6]], "'tool other': 1"), ([call("exec", "c2")], "without an output': 1")])
def test_what_is_not_known_stops_the_conversion(tmp_path: Path, extra: list[dict[str, Any]], fault: str) -> None:
    with pytest.raises(ValueError, match="cannot be converted") as e:
        session.convert(text(rows(tmp_path, extra)))
    assert fault in str(e.value)


@pytest.mark.parametrize(("script", "fault"), [
    ("await tools.exec_command({cmd:'type secret.txt'})", "a script without an item"),
    ('await eval(load("cmd"))("type secret.txt")', "a script without an item"),
    ('text(await tools.write_stdin({session_id:1,chars:"open(1)"}))', "input typed into a running program"),
    ('text(await tools.write_stdin({session_id:1,chars:"",yield_time_ms:9}))', ""), ('text(load("cmd"))', ""),
    ('await eval(load("cmd"))("cat  \\"late.py\\"",{yield_time_ms:1})', "")])
def test_a_script_must_leave_its_trace(tmp_path: Path, script: str, fault: str) -> None:
    late = item("CommandExecution", command=["pwsh", "-Command", 'cat "late.py"'], cwd=str(tmp_path))
    given = text(rows(tmp_path, [call(number="c2", script=script), output(), call(number="c3"), late, output("c3")]))
    if not fault:
        assert "late.py" in session.convert(given)
        return
    with pytest.raises(ValueError, match=fault):
        session.convert(given)


def test_the_list_check_reads_the_converted_copy(tmp_path: Path) -> None:
    folder, _ = attempt(tmp_path, "astra", [])
    given, ask = tmp_path / "session.jsonl", tmp_path / "ask.md"
    ask.write_text("ask")
    command = ".venv/Scripts/python -S try.py"
    made = [call(number="c2", script=f"await tools.exec_command({{cmd:'{command}'}})"),
            item("CommandExecution", command=["pwsh", "-Command", command], cwd=str(folder)), output()]
    given.write_text(text(rows(folder, made)), encoding="utf-8")
    got = close.freeze("astra", folder, [(given, ask)], tmp_path / "results", SHIPPED, tmp_path / "whole")
    assert got["reasons"] == [f"Python ran with -S or -I: {command}"]


def test_a_turn_without_its_end_is_a_cut_transcript(tmp_path: Path) -> None:
    assert read_transcript(session.convert(text(rows(tmp_path)[:-1])), "?").faults


def test_the_freeze_stores_the_short_form_and_names_the_whole_file(tmp_path: Path) -> None:
    folder, _ = attempt(tmp_path, "astra", [])
    given, ask, whole = tmp_path / "session.jsonl", tmp_path / "ask.md", tmp_path / "whole"
    given.write_text(text(rows(folder)), encoding="utf-8")
    ask.write_text("something else", encoding="utf-8")
    with pytest.raises(RuntimeError, match="not the one that the session got"):
        close.freeze("astra", folder, [(given, ask)], tmp_path / "results", SHIPPED, whole)
    assert not whole.exists()
    ask.write_text("ask\n", encoding="utf-8")
    whole.mkdir()
    there = whole / "route-results-astra-session-1.jsonl"        # named after the results folder
    there.write_text("evidence of another freeze")
    with pytest.raises(RuntimeError, match="another file"):
        close.freeze("astra", folder, [(given, ask)], tmp_path / "results", SHIPPED, whole)
    assert there.read_text() == "evidence of another freeze" and not (tmp_path / "results" / "astra").exists()
    there.write_bytes(given.read_bytes())
    before = there.stat().st_mtime_ns
    got = close.freeze("astra", folder, [(given, ask)], tmp_path / "results", SHIPPED, whole)
    assert there.stat().st_mtime_ns == before                    # the same file is used again
    place = got["audits"][0]["whole session file"]
    assert Path(place["place"]).read_bytes() == given.read_bytes()
    assert place["sha256"] == hashlib.sha256(given.read_bytes()).hexdigest()
    assert "somebody" not in (tmp_path / "results" / "astra" / "transcript-1.jsonl").read_text(encoding="utf-8")


def test_the_whole_session_file_is_copied(tmp_path: Path) -> None:
    given, place = tmp_path / "session.jsonl", tmp_path / "whole" / "1.jsonl"
    given.write_bytes(b"a\r\n")
    close._archive(given, place, hashlib.sha256(b"a\r\n").hexdigest())
    assert place.read_bytes() == b"a\r\n"
