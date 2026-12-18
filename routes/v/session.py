"""Single-turn calls and evidence replay, adapted from Phase 7 routes/d/match/session.py."""

from __future__ import annotations

import json
import logging
import shutil
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256 as digest
from pathlib import Path
from threading import Lock

from arena import models
from arena.audit import Result, audit
from arena.core.files import sha256
from routes.d.inventory.calls import EFFORT, LAUNCHER, MODEL
from routes.v.design import Row
from routes.v.packets import prompt

WRITE = Lock()


def obj(**fields: Row) -> Row:
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def integer(top: int) -> Row:
    return {"type": "integer", "minimum": 0, "maximum": top}


def ids(call: Row) -> list[str]:
    return list(call["tasks"]) if call["role"] == "locate" else [Path(n).stem for n in call["images"]]


def schema(call: Row) -> Row:
    fields: dict[str, Row]
    flag = {"type": "boolean"}
    if call["role"] == "flank":
        side = {"type": "string", "pattern": "^[a-z?]{1,6}\\Z"}
        fields = {"before": side, "after": side}
    elif call["role"] == "read":
        flank = {"type": "string", "pattern": "^[a-z?]{1,16}$"}
        mark = obj(line=integer(100), left=integer(1000), right=integer(1000), before=flank, after=flank)
        fields = {
            "marks": {"type": "array", "items": mark, "maxItems": 256},
            "skip": {"type": "array", "items": integer(100), "maxItems": 100},
        }
    elif call["role"] == "locate":
        glyph = obj(
            sign={"type": "string", "pattern": "^(?:[a-z]{1,3}|[?])$"},
            box={"type": "array", "minItems": 4, "maxItems": 4, "items": integer(10000)},
        )
        fields = {"body": integer(380), "window": {"type": "array", "items": glyph, "maxItems": 64}}
    else:
        fields = {"left": integer(1199), "right": integer(1199), "height": integer(108), "join": flag}
    row = obj(id={"enum": ids(call)}, unclear=flag, recognised=flag, **fields)
    n = len(ids(call))
    return obj(rows={"type": "array", "minItems": n, "maxItems": n, "items": row}, complete={"const": True})


def parse(call: Row, body: str) -> Row:
    data, faults = models.check_reply(body, schema(call))
    if not body.strip().startswith("{") or data is None:
        raise ValueError(f"expected complete bare JSON {faults}")
    result: Row = {}
    for code, row in zip(ids(call), data["rows"], strict=True):
        if code != row["id"]:
            raise ValueError("wrong row order or alias")
        if call["role"] == "flank":
            if row["unclear"] and (row["before"], row["after"]) != ("??????", "??????"):
                raise ValueError("unclear flank requires question marks")
        elif call["role"] == "read":
            lines = set(range(1, call["tasks"][code] + 1))
            skip = set(row["skip"])
            if not skip <= lines or len(skip) != len(row["skip"]) or (row["unclear"] and (skip or row["marks"])):
                raise ValueError("invalid omitted bands")
            last = (0, 0)
            for m in row["marks"]:
                if m["line"] not in lines - skip or m["left"] >= m["right"] or (m["line"], m["left"]) < last:
                    raise ValueError("wrong band, reversed or overlapping marks")
                last = m["line"], m["right"]
        elif call["role"] == "locate":
            for item in row["window"]:
                x, y, r, b = item["box"]
                if x >= r or y >= b:
                    raise ValueError("reversed box")
            if row["unclear"] and (row["window"] or row["body"]):
                raise ValueError("unclear requires empty window")
            if not row["unclear"] and (not row["window"] or not row["body"]):
                raise ValueError("missing window")
        elif row["unclear"]:
            if any(row[k] for k in ("left", "right", "height", "join")):
                raise ValueError("unclear requires zeros")
        elif not row["height"] or row["height"] != call["tasks"].get(code, row["height"]):
            raise ValueError("missing height")
        result[code] = row
    return result


def folder_for(base: Path, call: Row) -> Path:
    p = base / str(call["run"])
    if (
        p.is_symlink()
        or p.resolve().parent != base.resolve()
        or not p.is_dir()
        or any(q.is_symlink() or not q.is_file() or q.resolve().parent != p.resolve() for q in p.iterdir())
        or sorted(call["images"]) != sorted(call["hashes"])
        or models.hash_inputs(p) != call["hashes"]
    ):
        raise ValueError("packet changed")
    return p.resolve()


class ExtraAnswer(ValueError):
    """A format failure in an otherwise auditable turn."""


def earlier_answer(text: str) -> bool:
    """Inspect outer objects, including fenced answers, without descending into progress data."""
    decoder = json.JSONDecoder()
    pos = 0
    while (pos := text.find("{", pos)) >= 0:
        try:
            obj, pos = decoder.raw_decode(text, pos)
        except ValueError:
            pos += 1
            continue
        if isinstance(obj.get("complete"), bool) or isinstance(obj.get("rows"), list):
            return True
        if "id" in obj and any(k in obj for k in ("window", "marks", "unclear")):
            return True
    return False


def events(path: Path, threads: set[str]) -> None:
    logs = [json.loads(s) for s in path.read_bytes().splitlines() if s.strip()]
    starts = [r["thread_id"] for r in logs if r["type"] == "thread.started"]
    messages = [
        r
        for r in logs
        if r["type"] == "item.completed" and (r["item"].get("type") or r["item"].get("item_type")) == "agent_message"
    ]
    earlier = [r["item"]["text"] for r in messages[:-1]]
    if (
        len(starts) != 1
        or not isinstance(starts[0], str)
        or not starts[0]
        or starts[0] in threads
        or sum(r["type"] == "turn.started" for r in logs) != 1
        or not messages
    ):
        raise ValueError("expected a fresh thread, one turn and one answer")
    threads.add(starts[0])
    # A progress message may name the current image or give a count of rows.
    if any(earlier_answer(s) for s in earlier):
        raise ExtraAnswer("multiple answers")


class Hold(ValueError):
    """Await a decision on this job only."""


def audit_fields(a: Result) -> Row:
    return {k: getattr(a, k) for k in ("passed", "mode", "reasons", "harness", "notes")}


def thread_ids(path: Path) -> set[str]:
    """Extract only ID events. An unrelated transcript can be incomplete or corrupt."""
    seen: set[str] = set()
    log = logging.getLogger(__name__)
    try:
        lines = path.read_bytes().splitlines()
    except OSError as error:
        log.warning("Incomplete thread scan for %s (%s)", path, error)
        return seen
    for n, line in enumerate(lines, 1):
        if b"thread.started" not in line:
            continue
        try:
            event = json.loads(line)
            if event.get("type") != "thread.started":
                continue
            key = event.get("thread_id")
            if not isinstance(key, str) or not key.strip():
                raise ValueError("invalid thread id")
            seen.add(key)
        except (ValueError, AttributeError):
            log.warning("Incomplete thread scan at %s:%d", path, n)
    return seen


def inspect(
    call: Row, tr: Path, reply: Path, a: Result, execution: list[str], threads: set[str]
) -> tuple[str, list[str], Row | None]:
    """Recompute the decision on replay. A transport error cannot excuse a tool read."""
    try:
        logs = [json.loads(x) for x in tr.read_bytes().splitlines() if x.strip()]
        if any(not isinstance(r, dict) for r in logs):
            raise ValueError("unreadable events")
        starts = [x.get("thread_id") for x in logs if x.get("type") == "thread.started"]
        if a.access or a.calls:
            threads.update(k for k in starts if isinstance(k, str))
            return "audit-failed", a.reasons or ["tool used"], None
        if len(starts) > 1 or any(not isinstance(k, str) or not k or k in threads for k in starts):
            raise ValueError("thread reused or invalid")
        recovered = call.get("revision") == 2 and sum(x.get("type") == "turn.completed" for x in logs) == 1
        notice = any(
            x.get("type") == "turn.failed"
            or (x.get("type") == "error" and not (recovered and str(x.get("message")).startswith("Reconnecting")))
            or (x.get("type") == "item.completed" and x["item"].get("type") == "error")
            for x in logs
        )
        if a.passed:
            events(tr, threads)
        elif (execution or notice or a.cut == ["no recorded reply"]) and all(
            r.get("type") in {"error", "turn.failed", "turn.completed", "thread.started", "turn.started"}
            or (
                r.get("type") in {"item.started", "item.completed"}
                and r["item"].get("type") in {"agent_message", "reasoning", "todo_list", "error"}
            )
            for r in logs
        ):
            threads.update(starts)
        else:
            raise ValueError("audit evidence incomplete")
        if execution or notice or not a.passed:
            return "failed", execution or ["transport or empty turn"], None
        if not reply.exists():
            return "failed", ["no output file"], None
        if reply.read_bytes().decode().strip() != a.reply.strip():
            raise ValueError("reply differs from transcript")
    except ExtraAnswer as exc:
        return "failed", [str(exc)], None
    except (ValueError, AttributeError, KeyError, TypeError, OSError) as exc:
        return "audit-failed", [str(exc)], None
    try:
        return "ok", [], parse(call, a.reply)
    except ValueError as exc:
        return "failed", [str(exc)], None


def alarm_data(tr: Path, faults: list[str], folder: Path) -> Row:
    """Expose the full tool context to two readers, withholding answers."""
    context = []
    for line in tr.read_bytes().splitlines():
        try:
            obj = json.loads(line)
            if isinstance(obj, dict) and isinstance(obj.get("item"), dict):
                item = obj["item"]
                if (item.get("type") or item.get("item_type")) in {"reasoning", "agent_message"}:
                    obj["item"] = {"type": "withheld"}
            context.append(obj)
        except ValueError:
            context.append("unreadable event")
    return dict(transcript=tr.name, transcript_sha256=sha256(tr), folder=str(folder), faults=faults, context=context)


def review(alarm: Path, proof: Row, a: Result) -> None:
    if alarm.is_symlink() or json.loads(alarm.read_bytes()) != proof:
        raise ValueError("alarm evidence changed")
    path = alarm.with_suffix(".votes.json")
    if not path.is_file() or path.is_symlink():
        raise Hold(f"{alarm.name} needs two readers")
    record = json.loads(path.read_bytes())
    votes = record.get("votes", [])
    if (
        record.get("alarm") != sha256(alarm)
        or len(votes) != 2
        or any(not isinstance(v.get(k), str) or not v[k].strip() for v in votes for k in ("reader", "reason"))
        or len({v["reader"].strip().casefold() for v in votes}) != 2
    ):
        raise Hold("two readers and reasons required")
    decisions = {v["decision"] for v in votes}
    if decisions == {"outside"}:
        with (alarm.parent / "void.json").open("x", encoding="utf8") as f:
            json.dump(
                {
                    "sentence": "Confirmed access outside the packet. This test is void.",
                    "alarm": alarm.name,
                    "decision": record,
                },
                f,
            )
        raise ValueError("Confirmed access outside the packet. This test is void.")
    if decisions != {"clear"} or a.cut or not a.calls:
        raise Hold("two readers must agree and evidence must be reviewable")


def verify(out: Path, base: Path, call: Row, row: Row, threads: set[str]) -> Row | None:
    p = folder_for(base, call)
    stem = f"{call['run']}.{call['role']}.{row['attempt']}"
    req, tr, reply, run = [
        out / f"{stem}.{n}" for n in ("request.txt", "transcript.jsonl", "reply.txt", "execution.json")
    ]
    brief = prompt(call)
    if (
        models.schema_faults(row, models.load_schema("call_record"))
        or row["role"] != call["role"]
        or row["model"] != MODEL
        or row["run_id"] != call["run"]
        or row["attachments"] != call["images"]
        or row["input_sha256"] != call["hashes"]
        or row["brief_sha256"] != digest(brief.encode()).hexdigest()
        or sha256(req) != row["brief_sha256"]
        or row["transcript"] != tr.name
        or any(q.is_symlink() for q in [req, tr, reply, run])
        or (row["reply"], row["reply_sha256"]) != ((reply.name, sha256(reply)) if reply.exists() else ("", ""))
    ):
        raise ValueError("record or reply changed")
    a = audit(tr, deny=None, allow=str(p), request=brief, cwd=str(p))
    if audit_fields(a) != row["audit"] or sha256(tr) != row["transcript_sha256"]:
        raise ValueError("audit evidence changed")
    execution = json.loads(run.read_bytes())
    reused = set(execution["reused"])
    observed = thread_ids(tr)
    if not reused <= observed:
        raise ValueError("thread evidence changed")
    # A later failed attempt in another log cannot invalidate an earlier verified answer.
    outcome, faults, data = inspect(call, tr, reply, a, execution["faults"], set(reused))
    if observed & threads and not reused:
        raise ValueError("duplicate thread in this stage")
    if not reused:
        threads.update(observed)
    if data is not None and not models.usable(row):
        raise ValueError("valid answer marked failed")
    if row["outcome"] != outcome or row["faults"] != faults:
        raise ValueError("attempt classification changed")
    if outcome == "audit-failed":
        review(out / f"{stem}.alarm.json", alarm_data(tr, faults, p), a)
    return data


def attempt(out: Path, base: Path, call: Row, n: int, threads: set[str]) -> Row | None:
    """Run the arena launcher with the same cap and stall monitor as D2."""
    p = folder_for(base, call)
    brief = prompt(call)
    run, role = call["run"], call["role"]
    stem = f"{run}.{role}.{n}"
    req, tr, reply = [out / f"{stem}.{x}" for x in ("request.txt", "transcript.jsonl", "reply.txt")]
    with req.open("xb") as f:
        f.write(brief.encode())
    rec = models.CallRecord(
        run,
        n,
        role,
        MODEL,
        digest(brief.encode()).hexdigest(),
        models.hash_inputs(p),
        models.now(),
        "",
        attachments=call["images"],
    )
    launcher = str(LAUNCHER) if LAUNCHER.exists() else shutil.which("codex") or "codex"
    args = [
        launcher,
        "exec",
        "-",
        "--json",
        "--sandbox",
        "read-only",
        "--skip-git-repo-check",
        "-C",
        str(p),
        "-o",
        str(reply),
        "-m",
        MODEL,
        "-c",
        f'model_reasoning_effort="{EFFORT}"',
    ]
    for image in rec.attachments:
        args.extend(["-i", str(p / image)])
    print(run, n, "started", flush=True)
    rec.faults = models._run(args, req, tr, out / f"{stem}.stderr.txt", models.DEFAULT_CAP, models.STALL)
    rec.end = models.now()
    a = audit(tr, deny=None, allow=str(p), request=brief, cwd=str(p))
    rec.audit = audit_fields(a)
    rec.transcript, rec.transcript_sha256 = tr.name, sha256(tr)
    if reply.is_file():
        rec.reply, rec.reply_sha256 = reply.name, sha256(reply)
    with WRITE:
        # Bind prior collisions at launch time to avoid dependency on later peer events.
        with (out / f"{stem}.execution.json").open("x") as f:
            json.dump(dict(faults=rec.faults, reused=sorted(threads & thread_ids(tr))), f)
        rec.outcome, rec.faults, result = inspect(call, tr, reply, a, rec.faults, threads)
        if rec.outcome == "audit-failed":
            with (out / f"{stem}.alarm.json").open("x", encoding="utf8") as f:
                json.dump(alarm_data(tr, rec.faults, p), f)
        models.append_record(out, rec)
    print(run, n, rec.outcome, flush=True)
    if rec.outcome == "audit-failed":
        raise Hold(f"{stem} needs two readers")
    return result


def records(out: Path) -> list[Row]:
    path = out / "calls.jsonl"
    return [json.loads(line) for line in path.read_bytes().splitlines()] if path.exists() else []


def replay(out: Path, base: Path, calls: list[Row], defer: bool = False) -> tuple[Row, list[tuple[Row, int]], set[str]]:
    """Validate all earlier attempts before launching anything. Missing entries are work, never abstentions."""
    if (out / "void.json").exists():
        raise ValueError("Confirmed access outside the packet. This test is void.")
    log = records(out)
    threads: set[str] = set()
    result: Row = {}
    todo = []
    runs = {c["run"] for c in calls}
    if len(runs) != len(calls):
        raise ValueError("duplicate run")
    for c in calls:
        folder_for(base, c)
        prior = [r for r in log if r["run_id"] == c["run"]]
        if [r["attempt"] for r in prior] not in ([], [1], [1, 2]):
            raise ValueError("missing or duplicate attempt")
        answer = None
        try:
            for r in prior:
                if answer is not None:
                    raise ValueError("retry after answer")
                answer = verify(out, base, c, r, threads)
        except Hold:
            if defer:
                continue
            raise
        for i in range(len(prior) + 1, 3):
            if any(out.glob(f"{c['run']}.{c['role']}.{i}.*")):
                raise ValueError("unlogged files")
        if answer is None:
            if len(prior) < 2:
                todo.append((c, len(prior) + 1))
                continue
            answer = {k: dict(id=k, lost=True, unclear=True, recognised=False) for k in ids(c)}
        if result.keys() & answer.keys():
            raise ValueError("reused item id")
        result.update(answer)
    if todo:
        folders = (
            [out]
            if out.parent.name != "runs"
            else [folder for folder in out.parent.iterdir() if folder.is_dir() and not folder.is_symlink()]
        )
        for other in folders:
            for tr in other.glob("*.transcript.jsonl"):
                if tr.is_symlink():
                    logging.getLogger(__name__).warning("Skipped linked thread evidence at %s", tr)
                else:
                    threads.update(thread_ids(tr))
    return result, todo, threads


def checked(out: Path, base: Path, calls: list[Row]) -> Row:
    data, todo, _ = replay(out, base, calls)
    if todo:
        raise ValueError("missing audited answers")
    return data


def run(out: Path, base: Path, calls: list[Row]) -> None:
    out.mkdir(parents=True, exist_ok=True)
    _, todo, threads = replay(out, base, calls, defer=True)

    def one(job: tuple[Row, int]) -> None:
        c, n = job
        for i in range(n, 3):
            try:
                if attempt(out, base, c, i, threads) is not None:
                    return
            except Hold as exc:
                print(exc, flush=True)
                return

    with ThreadPoolExecutor(max_workers=4) as pool:
        for start in range(0, len(todo), 4):
            list(pool.map(one, todo[start : start + 4]))
    checked(out, base, calls)
