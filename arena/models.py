"""Model calls: the Codex call, the check of a reply, and the record of each call.

A reply is used only when it is whole, fits its schema, and its transcript passed the audit.
A reply that is cut off or breaks the schema is "failed". It is never counted as an abstention.
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import time
import tomllib
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from hashlib import sha256 as _sha
from importlib import resources
from pathlib import Path
from typing import Any

from arena.audit import DenyList, Result, audit
from arena.core.files import sha256

DEFAULT_CAP = 45 * 60.0
STALL = 15 * 60.0                               # a transcript that does not grow for this long
SAFE_NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]{0,78}[A-Za-z0-9])?")
RULES = {"type", "required", "properties", "additionalProperties", "enum", "const", "minimum", "maximum", "minLength",
         "maxLength", "pattern", "items", "minItems", "maxItems"}
REMARKS = {"title", "description", "$schema", "$id"}
TYPES: dict[str, tuple[type, ...]] = {"object": (dict,), "array": (list,), "string": (str,), "integer": (int,),
                                      "number": (int, float), "boolean": (bool,), "null": (type(None),)}


# Schema check: the small part of JSON Schema that this project uses. An unknown rule is an error.

def schema_faults(x: Any, schema: dict[str, Any], at: str = "reply") -> list[str]:
    if unknown := set(schema) - RULES - REMARKS:
        raise ValueError(f"the schema uses rules that this check does not know: {sorted(unknown)}")
    if "const" in schema and (x != schema["const"] or type(x) is not type(schema["const"])):
        return [f"{at}: is not {schema['const']!r}"]
    if "enum" in schema and not any(x == e and type(x) is type(e) for e in schema["enum"]):
        return [f"{at}: is none of {schema['enum']}"]
    if kind := schema.get("type"):
        if not isinstance(x, TYPES[kind]) or (isinstance(x, bool) and kind in ("integer", "number")):
            return [f"{at}: is not of type {kind}"]
    out: list[str] = []
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        if x < schema.get("minimum", -math.inf) or x > schema.get("maximum", math.inf):
            out.append(f"{at}: is out of range")
    if isinstance(x, str):
        if not schema.get("minLength", 0) <= len(x) <= schema.get("maxLength", math.inf):
            out.append(f"{at}: has a wrong length")
        if "pattern" in schema and not re.search(schema["pattern"], x):
            out.append(f"{at}: does not match its pattern")
    if isinstance(x, list):
        if not schema.get("minItems", 0) <= len(x) <= schema.get("maxItems", math.inf):
            out.append(f"{at}: has a wrong number of items")
        for n, v in enumerate(x):
            out += schema_faults(v, schema.get("items", {}), f"{at}[{n}]")
    if isinstance(x, dict):
        out += [f"{at}: {k} is missing" for k in schema.get("required", []) if k not in x]
        rest = schema.get("additionalProperties", True)
        for k, v in x.items():
            if k in schema.get("properties", {}):
                out += schema_faults(v, schema["properties"][k], f"{at}.{k}")
            elif rest is False:
                out.append(f"{at}: {k} is not expected")
            elif isinstance(rest, dict):
                out += schema_faults(v, rest, f"{at}.{k}")
    return out


def load_schema(name: str) -> dict[str, Any]:
    text = resources.files("arena.schemas").joinpath(f"{name}.json").read_text(encoding="utf-8")
    schema: dict[str, Any] = json.loads(text)
    return schema


def _no_constant(name: str) -> None:
    raise ValueError(f"{name} is not a JSON number")


def _finite(text: str) -> float:
    x = float(text)
    if not math.isfinite(x):
        raise ValueError(f"{text} is too large for a number")
    return x


def _no_repeat(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("a field appears twice")
    return out


def check_reply(text: str, schema: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
    """The reply as data, or None with its faults."""
    body = text.strip()
    if m := re.fullmatch(r"```(?:json)?\s*\n(.*)\n```", body, re.S):
        body = m.group(1)
    try:
        data = json.loads(body, parse_constant=_no_constant, parse_float=_finite, object_pairs_hook=_no_repeat)
        json.dumps([body, data], ensure_ascii=False).encode()       # half of a surrogate pair cannot be stored
    except (ValueError, RecursionError) as e:
        return None, [f"the reply is not whole JSON: {e}"]
    if not isinstance(data, dict):
        return None, ["the reply is not a JSON object"]
    faults = schema_faults(data, schema)
    if data.get("complete") is not True or list(data)[-1] != "complete":
        faults.append('the reply does not close with "complete": true')
    return (None, faults) if faults else (data, [])


# The record

@dataclass
class CallRecord:
    run_id: str
    attempt: int
    role: str
    model: str
    brief_sha256: str
    input_sha256: dict[str, str]
    start: str
    end: str
    outcome: str = "failed"                     # ok, failed or audit-failed
    attachments: list[str] = field(default_factory=list)     # in the order in which the model got them
    faults: list[str] = field(default_factory=list)
    transcript: str = ""
    transcript_sha256: str = ""
    reply: str = ""                             # file that holds the reply, if there is one
    reply_sha256: str = ""
    audit: dict[str, Any] = field(default_factory=dict)


@dataclass
class Outcome:
    record: CallRecord
    data: dict[str, Any] | None                 # only set when the reply may be used

    @property
    def usable(self) -> bool:
        return self.data is not None


def usable(row: dict[str, Any]) -> bool:
    """May the reply of this line of calls.jsonl be used?"""
    return row.get("outcome") == "ok" and row.get("audit", {}).get("passed") is True and not row.get("faults")


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def hash_inputs(folder: Path) -> dict[str, str]:
    return {p.relative_to(folder).as_posix(): sha256(p) for p in sorted(folder.rglob("*")) if p.is_file()}


def append_record(out_dir: Path, record: CallRecord) -> None:
    row = asdict(record)
    if faults := schema_faults(row, load_schema("call_record"), "record"):
        raise ValueError("; ".join(faults))
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "calls.jsonl").open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def finish(record: CallRecord, out_dir: Path, transcript: Path, reply: str | None, schema: dict[str, Any], *,
           allow: Path | None = None, deny: DenyList | None = None, request: str | None = None,
           cwd: str = "?", default_model: str = "unknown") -> Outcome:
    """Audit the transcript, check the reply that it holds, write the record. Also for calls of a Claude agent.

    "reply" is a separate copy of the reply, if there is one. It must be the same as in the transcript, but for
    white space around it.
    """
    folder = str(allow.resolve()) if allow else None
    judged: Result = audit(transcript, deny=deny, allow=folder, request=request, cwd=cwd)
    data, faults = check_reply(judged.reply, schema)
    if reply is not None:
        faults += [f"the given copy: {x}" for x in check_reply(reply, schema)[1]]
        if reply.strip() != judged.reply.strip():
            faults.append("the given reply is not the one in the transcript")
    record.faults += judged.cut + faults
    record.outcome = "failed" if record.faults else "ok"
    if judged.access:
        record.outcome = "audit-failed"
        record.faults.insert(0, next(r for r in judged.reasons if r not in judged.cut))
    record.model = record.model or judged.model or default_model
    record.reply_sha256 = _sha((judged.reply if reply is None else reply).encode(errors="backslashreplace")).hexdigest()
    record.transcript, record.transcript_sha256 = transcript.name, judged.sha256
    record.audit = {k: getattr(judged, k) for k in ("passed", "mode", "reasons", "harness", "notes")}
    append_record(out_dir, record)
    return Outcome(record, data if record.outcome == "ok" else None)


# The Codex call

def _stop(p: subprocess.Popen[bytes]) -> None:
    """End the process with its children: on Windows the launcher starts another program."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, check=False)
    p.kill()
    p.wait()


def _config_model() -> str:
    """The model that Codex uses when none is given. Its JSON lines do not name the model."""
    path = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "config.toml"
    try:
        return str(tomllib.loads(path.read_text(encoding="utf-8")).get("model") or "unknown")
    except (OSError, ValueError):
        return "unknown"


def _run(args: list[str], request: Path, transcript: Path, errors: Path, cap: float, stall: float) -> list[str]:
    """Run to the end, to the cap, or until the transcript stops growing. Returns the faults."""
    with request.open("rb") as ask, transcript.open("wb") as out, errors.open("wb") as err:
        try:
            p = subprocess.Popen(args, stdin=ask, stdout=out, stderr=err)
        except OSError as e:
            return [f"codex did not start: {e.__class__.__name__}"]
        start = grown = time.monotonic()
        size = 0
        while p.poll() is None:
            time.sleep(0.1)
            if (length := transcript.stat().st_size) != size:
                size, grown = length, time.monotonic()
            if time.monotonic() - start > cap:
                _stop(p)
                return [f"stopped at the cap of {cap:.0f} seconds"]
            if time.monotonic() - grown > stall:
                _stop(p)
                return ["stalled"]
    return [f"codex ended with code {p.returncode}"] if p.returncode else []


def codex_call(run_id: str, role: str, folder: Path, prompt: str, schema: dict[str, Any], out_dir: Path, *,
               images: Sequence[str] = (), model: str | None = None, effort: str | None = None,
               cap_seconds: float = DEFAULT_CAP, stall_seconds: float = STALL,
               command: Sequence[str] | None = None) -> Outcome:
    """Run Codex read-only on a folder that holds only its inputs. One retry after a failed reply.

    "model" is left out to use the configured default. "command" replaces the program in tests.
    """
    folder, out_dir = folder.resolve(), out_dir.resolve()
    if out_dir.is_relative_to(folder):
        raise ValueError("the results must not lie in the input folder")
    if bad := [x for x in (run_id, role) if not SAFE_NAME.fullmatch(x) or ".." in x]:
        raise ValueError(f"not a safe name for a file: {bad}")
    attached = [(folder / name).resolve() for name in images]
    if strange := [str(p) for p in attached if not (p.is_relative_to(folder) and p.is_file())]:
        raise ValueError(f"an attachment is not a file in the input folder: {strange}")
    if used := [p.name for n in (1, 2) for p in out_dir.glob(f"{run_id}.{role}.{n}.*")]:
        raise ValueError(f"this run id has files already; they are kept: {used}")
    program = list(command) if command else [shutil.which("codex") or "codex"]
    out_dir.mkdir(parents=True, exist_ok=True)
    outcome: Outcome | None = None
    for attempt in (1, 2):
        stem = f"{run_id}.{role}.{attempt}"
        transcript, reply_file = out_dir / f"{stem}.transcript.jsonl", out_dir / f"{stem}.reply.txt"
        request = out_dir / f"{stem}.request.txt"
        try:
            with request.open("xb") as f:           # of two callers with one run id, only one gets past this
                f.write(prompt.encode())
        except FileExistsError:
            raise ValueError(f"this run id has files already; they are kept: {request.name}") from None
        args = [*program, "exec", "-", "--json", "--sandbox", "read-only", "--skip-git-repo-check",
                "-C", str(folder), "-o", str(reply_file)]
        args += ["-m", model] if model else []
        args += ["-c", f'model_reasoning_effort="{effort}"'] if effort else []
        for p in attached:
            args += ["-i", str(p)]
        record = CallRecord(run_id, attempt, role, model or "", _sha(prompt.encode()).hexdigest(),
                            hash_inputs(folder), now(), "",
                            attachments=[p.relative_to(folder).as_posix() for p in attached])
        record.faults = _run(args, request, transcript, out_dir / f"{stem}.stderr.txt", cap_seconds, stall_seconds)
        record.end = now()
        reply = None
        if reply_file.exists():
            record.reply = reply_file.name
            try:
                reply = reply_file.read_bytes().decode("utf-8")
            except UnicodeDecodeError:
                record.faults.append("the reply file is not UTF-8")
            except OSError as e:
                record.faults.append(f"the reply file cannot be read: {e.__class__.__name__}")
        outcome = finish(record, out_dir, transcript, reply, schema, allow=folder, request=prompt, cwd=str(folder),
                         default_model=_config_model())
        if record.outcome != "failed":          # a second try would not undo a forbidden read
            break
    assert outcome is not None
    return outcome
