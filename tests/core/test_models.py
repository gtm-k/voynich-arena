from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import pytest

from arena import models

SCHEMA: dict[str, Any] = {
    "type": "object", "required": ["language", "complete"], "additionalProperties": False,
    "properties": {"language": {"enum": ["latin", "abstain"]}, "score": {"type": "number", "minimum": 0},
                   "complete": {"const": True}},
}
GOOD = '{"language": "latin", "score": 1.5, "complete": true}'


def test_good_reply() -> None:
    data, faults = models.check_reply(GOOD, SCHEMA)
    assert faults == [] and data == {"language": "latin", "score": 1.5, "complete": True}
    assert models.check_reply(f"```json\n{GOOD}\n```", SCHEMA)[1] == []


@pytest.mark.parametrize("text", [
    "", "I abstain.", GOOD[:-1], GOOD[:30], "[]", GOOD + " and more",
    '{"language": "latin"}',                                   # no closing field
    '{"language": "latin", "complete": false}',
    '{"language": "latin", "complete": 1}',                    # 1 is not true
    '{"complete": true, "language": "latin"}',                 # the field does not close the reply
    '{"language": "klingon", "complete": true}',
    '{"language": "latin", "score": -1, "complete": true}',
    '{"language": "latin", "score": NaN, "complete": true}',
    '{"language": "latin", "score": 1e400, "complete": true}',     # overflows to infinity
    '{"language": "latin", "score": -1e400, "complete": true}',
    '{"language": "latin", "score": true, "complete": true}',  # a truth value is not a number
    '{"language": "latin", "extra": 1, "complete": true}',
    '{"language": "latin", "language": "abstain", "complete": true}',
])
def test_bad_reply_is_a_fault(text: str) -> None:
    data, faults = models.check_reply(text, SCHEMA)
    assert data is None and faults


def test_schema_with_an_unknown_rule_is_refused() -> None:
    with pytest.raises(ValueError):
        models.check_reply(GOOD, SCHEMA | {"oneOf": []})


FAKE = '''
import json, pathlib, sys, time
args = sys.argv[1:]
plan = json.loads(pathlib.Path(__file__).with_name("plan.json").read_text())
count = pathlib.Path(__file__).with_name("count")
n = int(count.read_text()) if count.exists() else 0
count.write_text(str(n + 1))
step = plan[min(n, len(plan) - 1)]
pathlib.Path(__file__).with_name("args.json").write_text(json.dumps([args, sys.stdin.read()]))
time.sleep(step.get("sleep", 0))
def say(x): print(json.dumps(x), flush=True)
say({"type": "thread.started"})
say({"type": "turn.started"})
if "command" in step:
    say({"type": "item.completed", "item": {"id": "1", "type": "command_execution", "command": step["command"]}})
say({"type": "item.completed", "item": {"id": "2", "type": "agent_message", "text": step["reply"]}})
data = step.get("file", step["reply"]).encode(step.get("code_page", "utf-8"))
pathlib.Path(args[args.index("-o") + 1]).write_bytes(data)
if step.get("end", True):
    say({"type": "turn.completed"})
sys.exit(step.get("code", 0))
'''


class Fake:
    def __init__(self, tmp: Path) -> None:
        self.tmp, self.folder, self.out = tmp, tmp / "in", tmp / "results"
        self.folder.mkdir()
        (self.folder / "1.png").write_bytes(b"picture")
        (tmp / "fake.py").write_text(FAKE, encoding="utf-8")

    def call(self, *plan: dict[str, Any], cap: float = 30.0, run_id: str = "r1", role: str = "matcher",
             images: tuple[str, ...] = ("1.png",), **more: Any) -> models.Outcome:
        (self.tmp / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        more.setdefault("command", [sys.executable, str(self.tmp / "fake.py")])
        return models.codex_call(run_id, role, self.folder, "Look at the picture.", SCHEMA, self.out,
                                 images=images, cap_seconds=cap, **more)

    def records(self) -> list[dict[str, Any]]:
        return [json.loads(x) for x in (self.out / "calls.jsonl").read_text(encoding="utf-8").splitlines()]


@pytest.fixture
def fake(tmp_path: Path) -> Fake:
    return Fake(tmp_path)


def test_codex_call_records_what_it_did(fake: Fake) -> None:
    got = fake.call({"reply": GOOD})
    assert got.usable and got.data is not None and got.data["language"] == "latin"
    args, prompt = json.loads((fake.tmp / "args.json").read_text())
    assert prompt == "Look at the picture."
    assert args[args.index("--sandbox") + 1] == "read-only"
    assert Path(args[args.index("-C") + 1]) == fake.folder
    assert args[-1].endswith("1.png")
    (record,) = fake.records()
    assert record["outcome"] == "ok" and record["audit"]["passed"]
    assert set(record["input_sha256"]) == {"1.png"}


def test_one_retry_then_failed(fake: Fake) -> None:
    got = fake.call({"reply": GOOD[:20]})
    assert not got.usable and got.data is None
    assert [(r["attempt"], r["outcome"]) for r in fake.records()] == [(1, "failed"), (2, "failed")]


def test_retry_can_succeed(fake: Fake) -> None:
    assert fake.call({"reply": "cut", "end": False}, {"reply": GOOD}).usable
    assert [r["outcome"] for r in fake.records()] == ["failed", "ok"]


@pytest.mark.parametrize("plan", [{"reply": GOOD, "end": False}, {"reply": GOOD, "code": 3}])
def test_cut_off_run_is_failed_even_with_a_good_reply(fake: Fake, plan: dict[str, Any]) -> None:
    assert not fake.call(plan).usable


def test_reply_without_a_passed_audit_is_not_usable(fake: Fake) -> None:
    got = fake.call({"reply": GOOD, "command": "cat ../other/secret.txt"})
    assert got.record.outcome == "audit-failed" and not got.usable and got.data is None
    assert "secret.txt" in got.record.faults[0]
    assert len(fake.records()) == 1              # a second try would not make the first one clean


def test_cap_stops_the_call(fake: Fake) -> None:
    start = time.monotonic()
    got = fake.call({"reply": GOOD, "sleep": 60}, cap=1.0)
    assert not got.usable and time.monotonic() - start < 20
    assert any("cap" in x for x in got.record.faults)


def test_results_inside_the_input_folder_are_refused(fake: Fake) -> None:
    with pytest.raises(ValueError):
        models.codex_call("r", "x", fake.folder, "p", SCHEMA, fake.folder / "out", command=["none"])


def test_a_record_that_breaks_its_schema_is_refused(fake: Fake) -> None:
    good = fake.call({"reply": GOOD}).record
    good.outcome = "maybe"
    with pytest.raises(ValueError):
        models.append_record(fake.out, good)


# Repairs after the phase review

def claude_file(tmp: Path, reply: str, stop: str = "end_turn") -> Path:
    rows = [{"type": "user", "uuid": "a", "parentUuid": None, "message": {"role": "user", "content": "go"}},
            {"type": "assistant", "uuid": "b", "parentUuid": "a",
             "message": {"model": "m-1", "stop_reason": stop, "content": [{"type": "text", "text": reply}]}}]
    p = tmp / "agent.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return p


def record() -> models.CallRecord:
    return models.CallRecord("r1", 1, "matcher", "", "0" * 64, {}, models.now(), models.now())


def test_reply_is_taken_from_the_transcript_and_must_match(tmp_path: Path) -> None:
    (tmp_path / "in").mkdir()
    path, other = claude_file(tmp_path, GOOD), GOOD.replace("latin", "abstain")
    got = models.finish(record(), tmp_path / "o", path, None, SCHEMA, allow=tmp_path / "in")
    assert got.usable and got.record.model == "m-1" and len(got.record.reply_sha256) == 64
    assert models.finish(record(), tmp_path / "o", path, GOOD + "\n", SCHEMA, allow=tmp_path / "in").usable
    bad = models.finish(record(), tmp_path / "o", path, other, SCHEMA, allow=tmp_path / "in")
    assert not bad.usable and bad.record.outcome == "failed"


def test_reply_file_that_differs_or_is_not_utf8_fails(fake: Fake) -> None:
    assert not fake.call({"reply": GOOD, "file": GOOD.replace("latin", "abstain")}).usable
    bad = {"reply": GOOD, "file": GOOD.replace("latin", "lat\u00edn"), "code_page": "latin-1"}
    got = fake.call(bad, run_id="r2")
    assert not got.usable and any("UTF-8" in x for x in got.record.faults)


def test_attachments_stay_in_the_input_folder_and_are_recorded(fake: Fake) -> None:
    outside = fake.tmp / "hidden.jpg"
    outside.write_bytes(b"x")
    for name in (str(outside), "../hidden.jpg", "none.png"):
        with pytest.raises(ValueError):
            fake.call({"reply": GOOD}, images=(name,))
    assert not (fake.out / "calls.jsonl").exists()
    assert fake.call({"reply": GOOD}).record.attachments == ["1.png"]


@pytest.mark.parametrize("name", ["../x", "a/b", "a\\b", "", "..", "a:b", "x."])
def test_run_id_and_role_are_safe_names(fake: Fake, name: str) -> None:
    for given in ({"run_id": name}, {"role": name}):
        with pytest.raises(ValueError):
            fake.call({"reply": GOOD}, **given)


def test_a_run_id_is_not_used_twice(fake: Fake) -> None:
    fake.call({"reply": GOOD})
    before = {p.name: p.read_bytes() for p in fake.out.iterdir()}
    assert "r1.matcher.1.reply.txt" in before
    with pytest.raises(ValueError):
        fake.call({"reply": GOOD})
    assert {p.name: p.read_bytes() for p in fake.out.iterdir()} == before
    assert fake.call({"reply": GOOD}, role="checker").usable


def test_a_launch_failure_is_recorded_and_tried_again(fake: Fake) -> None:
    got = fake.call({"reply": GOOD}, command=[str(fake.tmp / "no-such-program")])
    assert not got.usable
    assert [(r["attempt"], r["outcome"]) for r in fake.records()] == [(1, "failed"), (2, "failed")]
    assert any("start" in x for x in fake.records()[0]["faults"])


def test_stall_stops_the_call(fake: Fake) -> None:
    start = time.monotonic()
    got = fake.call({"reply": GOOD, "sleep": 60}, stall_seconds=1.0)
    assert time.monotonic() - start < 20 and "stalled" in got.record.faults


def test_model_is_the_given_one_or_the_config_default(fake: Fake, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CODEX_HOME", str(fake.tmp))
    assert fake.call({"reply": GOOD}).record.model == "unknown"
    (fake.tmp / "config.toml").write_text('model = "m-config"\n', encoding="utf-8")
    assert fake.call({"reply": GOOD}, run_id="r2").record.model == "m-config"
    assert fake.call({"reply": GOOD}, run_id="r3", model="m-given").record.model == "m-given"


def test_usable_judges_a_stored_row(fake: Fake) -> None:
    fake.call({"reply": GOOD})
    fake.call({"reply": GOOD, "command": "cat ../other/secret.txt"}, run_id="r2")
    fake.call({"reply": "cut"}, run_id="r3")
    rows = fake.records()
    assert [r["outcome"] for r in rows] == ["ok", "audit-failed", "failed", "failed"]
    assert [models.usable(r) for r in rows] == [True, False, False, False]
    assert not models.usable({**rows[0], "audit": {**rows[0]["audit"], "passed": False}})
    assert not models.usable({})


# Second repair

@pytest.mark.parametrize("copy", [GOOD.replace('"latin"', '"latin "'), GOOD.replace(", ", ",  "),
                                  GOOD.replace('"latin"', '"la\ttin"'), "not JSON"])
def test_the_copy_of_the_reply_must_be_the_same_text(tmp_path: Path, copy: str) -> None:
    (tmp_path / "in").mkdir()
    for shown in (GOOD, copy):
        path = claude_file(tmp_path, shown)
        assert models.finish(record(), tmp_path / "o", path, f"\n{GOOD}\n", SCHEMA,
                             allow=tmp_path / "in").usable is (shown == GOOD)


def test_the_copy_itself_must_be_valid_json(tmp_path: Path) -> None:
    free = {"type": "object"}
    (tmp_path / "in").mkdir()
    path = claude_file(tmp_path, '{"a": "x y", "complete": true}')
    got = models.finish(record(), tmp_path / "o", path, '{"a": "x\ty", "complete": true}', free, allow=tmp_path / "in")
    assert not got.usable and any("copy" in x and "JSON" in x for x in got.record.faults)


@pytest.mark.parametrize("reply", [GOOD.replace("latin", "\ud800"), GOOD.replace("latin", "\\ud800"),
                                   GOOD.replace("1.5", "1" * 5000), GOOD.replace("1.5", "[" * 100000)])
def test_a_reply_that_cannot_be_read_is_recorded(tmp_path: Path, reply: str) -> None:
    (tmp_path / "in").mkdir()
    for copy in (None, reply):
        got = models.finish(record(), tmp_path / "o", claude_file(tmp_path, reply), copy, {"type": "object"},
                            allow=tmp_path / "in")
        assert not got.usable and got.record.faults
    assert len((tmp_path / "o/calls.jsonl").read_text(encoding="utf-8").splitlines()) == 2


def test_the_request_file_is_created_once(fake: Fake, monkeypatch: pytest.MonkeyPatch) -> None:
    """Two callers can both pass the first check. The second one must not start."""
    fake.out.mkdir(exist_ok=True)
    (fake.out / "r1.matcher.1.request.txt").write_bytes(b"of the first caller")
    monkeypatch.setattr(models.Path, "glob", lambda *_: iter(()))
    with pytest.raises(ValueError, match="run id"):
        fake.call({"reply": GOOD})
    assert (fake.out / "r1.matcher.1.request.txt").read_bytes() == b"of the first caller"
    assert not (fake.tmp / "count").exists() and not (fake.out / "calls.jsonl").exists()
