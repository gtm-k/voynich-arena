"""Astra calls. Recheck the evidence of each call before accepting a list."""
from __future__ import annotations

import json
import re
import shutil
from dataclasses import asdict
from pathlib import Path

from arena import models
from arena.audit import audit
from arena.core.files import sha256
from arena.models import check_reply, hash_inputs
from routes.d.inventory import calls, steps
from routes.d.match import cards
from routes.d.match.common import Pair, Row


def schema(call: Row) -> Row:
    code = {"type": "string", "pattern": "^[A-Z]{3}$"}
    row = {"type": "object", "required": ["x", "matches"], "additionalProperties": False,
           "properties": {"x": code, "matches": {"type": "array", "items": code}}}
    n = len(call["allowed"])
    return {"type": "object", "required": ["rows", "complete"], "additionalProperties": False,
            "properties": {"rows": {"type": "array", "minItems": n, "maxItems": n, "items": row},
                           "complete": {"const": True}}}


def parse(call: Row, text: str) -> list[Pair]:
    data, faults = check_reply(text, schema(call))
    if not text.lstrip().startswith("{"):
        raise ValueError("expected bare JSON without a code fence")
    if data is None:
        raise ValueError(f"invalid reply {faults}")
    out: list[Pair] = []
    for x, row in zip(call["allowed"], data["rows"], strict=True):
        ys = row["matches"]
        if x != row["x"] or len(set(ys)) != len(ys) or not set(ys) <= set(call["allowed"][x]):
            raise ValueError("wrong row, duplicate or unoffered match")
        out.extend((x, y) for y in ys)
    return out


def jobs(base: Path, who: str, m: Row) -> list[calls.Job]:
    source = base / who
    cards.verify(source, m)

    def job(call: Row) -> calls.Job:
        def fill(folder: Path) -> list[str]:
            for name in call["images"]:
                shutil.copyfile(source / name, folder / name)
            if hash_inputs(folder) != {n: m["sha256"][n] for n in call["images"]}:
                raise ValueError("call images changed")
            return list(call["images"])
        return calls.Job(call["run"], "match", cards.prompt(call), schema(call), fill)

    return [job(c) for c in m["calls"]]


def records(out: Path) -> list[Row]:
    return [json.loads(s) for s in (out / "calls.jsonl").read_text(encoding="utf-8").splitlines()]


def events_of(transcript: Path) -> list[Row]:
    return [json.loads(s) for s in transcript.read_text(encoding="utf-8").splitlines() if s.strip()]


def answer(call: Row, events: list[Row]) -> list[Pair]:
    """The general audit keeps only the last message. Check earlier ones for another answer."""
    messages = [item["text"] for e in events if e.get("type") == "item.completed"
                and ((item := e["item"]).get("type") or item.get("item_type")) == "agent_message"]
    if not messages:
        raise ValueError("missing answer")
    if any(re.search(r'"(?:rows|matches|complete)"\s*:', text) or text.lstrip().startswith("{")
           for text in messages[:-1]):
        raise ValueError("two answer messages in one attempt")
    return parse(call, messages[-1])


def attempt(out: Path, folder: Path, job: calls.Job, call: Row, number: int,
            expected: dict[str, str], threads: set[str]) -> list[Pair] | None:
    """Check the candidate record before the only append. Arena's finish would append too early."""
    stem = f"{job.run_id}.match.{number}"
    request = out / f"{stem}.request.txt"
    transcript = out / f"{stem}.transcript.jsonl"
    reply = out / f"{stem}.reply.txt"
    with request.open("xb") as f:
        f.write(job.prompt.encode())
    images = list(call["images"])
    record = models.CallRecord(job.run_id, number, job.role, calls.MODEL, steps.digest(job.prompt),
                               hash_inputs(folder), models.now(), "", attachments=images)
    launcher = str(calls.LAUNCHER) if calls.LAUNCHER.exists() else shutil.which("codex") or "codex"
    args = [launcher, "exec", "-", "--json", "--sandbox", "read-only", "--skip-git-repo-check",
            "-C", str(folder), "-o", str(reply), "-m", calls.MODEL, "-c", f'model_reasoning_effort="{calls.EFFORT}"']
    for name in images:
        args.extend(["-i", str(folder / name)])
    print(job.run_id, "attempt", number, flush=True)
    record.faults = models._run(args, request, transcript, out / f"{stem}.stderr.txt", models.DEFAULT_CAP, models.STALL)
    record.end = models.now()
    result = audit(transcript, deny=None, allow=str(folder), request=job.prompt, cwd=str(folder))
    record.transcript, record.transcript_sha256 = transcript.name, result.sha256
    record.audit = {k: getattr(result, k) for k in ("passed", "mode", "reasons", "harness", "notes")}
    record.faults.extend(result.reasons)
    try:
        if reply.is_file():
            record.reply, record.reply_sha256 = reply.name, sha256(reply)
        try:
            answer(call, events_of(transcript))
        except ValueError as exc:
            record.faults.append(str(exc))
        record.outcome = "failed" if record.faults else "ok"
        pairs = verify_attempt(out, folder, call, expected, asdict(record), threads)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        reason = str(exc) if isinstance(exc, ValueError) else f"cannot check evidence ({type(exc).__name__})"
        record.outcome = "audit-failed"
        record.audit["passed"] = False
        record.audit["reasons"].append(reason)
        record.faults.append(reason)
        pairs = None
    models.append_record(out, record)
    print(job.run_id, record.outcome, record.faults, flush=True)
    if record.outcome == "audit-failed":
        raise ValueError(f"{job.run_id} failed audit. Session void. {record.faults[-1]}")
    return pairs


def history(log: list[Row], run_id: str) -> list[Row]:
    attempts = [r for r in log if r["run_id"] == run_id]
    if (len(attempts) > 2 or [r["attempt"] for r in attempts] != list(range(1, len(attempts) + 1))
            or any(r["outcome"] != "failed" for r in attempts[:-1])):
        raise ValueError(f"{run_id} incomplete or duplicate attempts")
    return attempts


def check_thread(events: list[Row], threads: set[str]) -> None:
    ids = [e.get("thread_id") for e in events if e.get("type") == "thread.started"]
    if (len(ids) != 1 or not isinstance(ids[0], str) or not ids[0] or ids[0] in threads
            or sum(e.get("type") == "turn.started" for e in events) != 1):
        raise ValueError("expected a fresh single turn")
    threads.add(ids[0])


def verify_attempt(out: Path, folder: Path, call: Row, expected: dict[str, str], r: Row,
                   threads: set[str]) -> list[Pair] | None:
    """None is a failed reply eligible for retry. An empty list is a completed comparison."""
    run_id = call["run"]
    stem = f"{run_id}.match.{r['attempt']}"
    request = out / f"{stem}.request.txt"
    transcript = out / f"{stem}.transcript.jsonl"
    reply = out / f"{stem}.reply.txt"
    if r["audit"]["passed"] is not True or r["audit"]["mode"] != "allow":
        raise ValueError(f"{run_id} failed audit. Session void.")
    if (r["model"] != calls.MODEL or r["role"] != "match" or r["attachments"] != list(expected)
            or r["input_sha256"] != expected or r["transcript"] != transcript.name
            or r["brief_sha256"] != steps.digest(cards.prompt(call)) or sha256(request) != r["brief_sha256"]):
        raise ValueError(f"{run_id} call differs from the manifest")
    result = audit(transcript, deny=None, allow=str(folder), cwd=str(folder), request=cards.prompt(call))
    if not result.passed or result.sha256 != r["transcript_sha256"]:
        raise ValueError(f"{run_id} failed audit or changed transcript")
    if result.calls:
        raise ValueError(f"{run_id} used a tool")
    events = events_of(transcript)
    check_thread(events, threads)
    if (r["reply"] != reply.name or not reply.is_file() or sha256(reply) != r["reply_sha256"]
            or reply.read_bytes().decode().strip() != result.reply.strip()):
        raise ValueError(f"{run_id} changed reply")
    try:
        pairs = answer(call, events)
    except ValueError:
        if r["outcome"] == "failed" and r["faults"]:
            return None
        raise
    if not models.usable(r):
        raise ValueError(f"{run_id} valid answer marked as failed. Session void.")
    return pairs


def run(out: Path, base: Path, who: str, m: Row) -> None:
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    log = records(out) if (out / "calls.jsonl").exists() else []
    for r in log:
        if r["audit"]["passed"] is not True or r["outcome"] == "audit-failed":
            raise ValueError(f"{r['run_id']} failed audit. Session void.")
        if r["attempt"] == 2 and r["outcome"] == "failed":
            raise ValueError(f"{r['run_id']} failed twice. Session void. Keep both attempts for the run owner.")
    threads: set[str] = set()
    # This manifest's attempts are replayed below. Threads from the other matcher count too.
    runs = {call["run"] for call in m["calls"]}
    for r in log:
        if r["run_id"] not in runs:
            transcript = out / r["transcript"]
            if transcript.resolve().parent != out or sha256(transcript) != r["transcript_sha256"]:
                raise ValueError(f"{r['run_id']} changed transcript")
            check_thread(events_of(transcript), threads)
    for job, call in zip(jobs(base, who, m), m["calls"], strict=True):
        prior = history(log, job.run_id)
        for number in range(len(prior) + 1, 3):
            stem = f"{job.run_id}.match.{number}"
            if any(out.glob(f"{stem}.*")):
                raise ValueError(f"{stem} has unlogged files. Keep them and stop for the run owner.")
        folder = (base / "jobs" / job.run_id).resolve()
        expected = {name: m["sha256"][name] for name in call["images"]}
        if not prior:
            folder.mkdir(parents=True)
            job.fill(folder)
        for number in (1, 2):
            cards.verify_files(folder, expected)
            if number <= len(prior):
                pairs = verify_attempt(out, folder, call, expected, prior[number - 1], threads)
            else:
                pairs = attempt(out, folder, job, call, number, expected, threads)
            if pairs is not None:
                break
        else:
            raise ValueError(f"{job.run_id} failed twice. Session void. Keep both attempts for the run owner.")


def checked(out: Path, base: Path, m: Row, threads: set[str]) -> Row:
    cards.verify(base / m["who"], m)
    log = records(out)
    matches = []
    evidence = {}
    for call in m["calls"]:
        run_id = call["run"]
        attempts = history(log, run_id)
        folder = (base / "jobs" / run_id).resolve()
        expected = {name: m["sha256"][name] for name in call["images"]}
        if not attempts:
            raise ValueError(f"{run_id} missing attempt")
        cards.verify_files(folder, expected)
        for row in attempts:
            pairs = verify_attempt(out, folder, call, expected, row, threads)
        if pairs is None:
            raise ValueError(f"{run_id} no valid reply")
        matches += [cards.pair(m, call, x, y) for x, y in pairs]
        evidence[run_id] = {"reply": row["reply_sha256"], "transcript": row["transcript_sha256"]}
    return {"who": m["who"], "pairs": sorted([x, y] for x, y in matches), "calls": evidence}
