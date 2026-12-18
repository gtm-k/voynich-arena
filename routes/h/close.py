"""After the open attempts have ended: python -m routes.h COMMAND [--results FOLDER]

freeze MODEL TRANSCRIPT REQUEST ...   copy what MODEL handed in, with hashes, and audit every session: its transcript
                                      and the file with the request that it got; "-" when that is not known
stopped MODEL REASON                  the attempt was ended from outside: hash its folder as it stands, score nothing
score                                 once, when both are frozen: each key on the judged parts of A and B, single-key D

A key with D true is a "proposal only".

An open attempt has no second try, so a false alarm of the audit must not throw it away. This was ruled before any key
was seen. "freeze" lists every flagged place in flagged-MODEL.json. One reader writes there for each place whether it
is a real read outside the folder ("real_read") and why, and a second reader answers alone ("second_real_read"). "score"
waits for both. When one of them says yes, it counts as a real read, and the keys are not scored. Without
one they are scored and the result carries "audit failed": it can never become a candidate or a lead without a new clean
run. Keys are not scored either when the lists of opened files cannot be relied on (gone, switched off, or another
lister; a start of Python with -S or -I, in the transcript or in the lists).

No reader can clear a transcript that is cut, that cannot be read, or that has no request. "freeze" then stops and
freezes nothing: give it the whole transcript, or record the attempt with "stopped", which is never scored.

"freeze" builds in a new folder of its own, MODEL.building-*, beside the results and clears only that one, when it
breaks. When it is killed, that folder stays, and it is safe to delete once no freeze runs. No command here deletes or
writes over a file that was there before. A folder results/h/MODEL without frozen.json is not its own: it stops and
names it. A session file of Codex itself is converted (session.py) and only that form is stored in the project. The
whole file is copied to the place that the record names, with its hash.

The checks find slips of an agent that works with us. They are no barrier. Command strings are judged by simple
patterns: a relative path inside a quoted string, an unusual option of the interpreter, and a row broken by an odd line
separator can pass. Rows that cannot be read are listed, not judged.
"""
from __future__ import annotations

import ast
import json
import os
import re
import shutil
import tempfile
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from arena import lang
from arena.audit import audit, read_transcript
from arena.core.files import sha256, write_text
from arena.core.units import LAYOUTS, manuscript_unit
from arena.judge import rule
from arena.judge.keys import faults
from arena.models import now
from arena.types import Line
from routes.h import session
from routes.h.build import by_name, hashes
from routes.h.kit.keyjson import read_key

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results" / "h"
PARKED = Path.home() / ".workflow-state" / "voynich-arena-parked"       # whole session files, outside the project
MODELS = ("astra", "fable")
MOST_KEYS = 5
AUDIT_FAILED = "audit failed, proposal only: never a candidate or a lead without a new clean run"
NO_VERDICT = "no verdict: not passed"          # closing.json of an attempt whose freeze stopped
WANTED = [f"key-{n}.json" for n in range(1, MOST_KEYS + 1)]
KEY = re.compile(r"submission/key-[^/]*\.json")
ANSWERS = ("real_read", "second_real_read")
KEPT = ("submission", "logs/log.md", "logs/files-opened")
LISTER = ".venv/Lib/site-packages/sitecustomize.py"
PYTHON = re.compile(r"\bpython[\d.]*(?:\.exe)?\b(?!-)")
# Python with -S or -I, alone or joined with other letters, before -c, -m or the script. -X and -W take a value.
UNLISTED = re.compile(r"\bpython[\d.]*(?:\.exe)?[\"']?\s+(?:-[XW]\s+\S+\s+|-(?![cmXW])\S+\s+)*-(?![cmXW])[A-Za-z]*[SI]")
PATH = re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/][^\s\"']*|^(?:/|\.\.(?=[\\/]|$))[^\s\"']*")


def _store(path: Path, value: Any) -> None:
    write_text(path, json.dumps(value, ensure_ascii=False, indent=1) + "\n")


def _store_new(path: Path, value: Any) -> None:
    """For a fixed name outside the new folder of a freeze: it never writes over a file, also not over a NAME.tmp."""
    text = json.dumps(value, ensure_ascii=False, indent=1) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8", newline="\n") as f:
            f.write(text)
    except FileExistsError:
        raise RuntimeError(f"{path} is there already. Nothing is written over it: look at it and move it") from None


def file_lists(folder: Path) -> tuple[list[str], list[str]]:
    """Rows that reach outside the folder or the computer, and rows that cannot be judged.

    A start in the new form has the program, its arguments and its folder. The first version of the list wrote the name
    of the program only. Such a row, and an "error" row of the lister itself, is "not judged", which is said in the
    record and blocks nothing.
    """
    top, outside, unjudged = os.path.normcase(os.path.realpath(folder)), set(), []

    def inside(path: str) -> bool:
        real = os.path.normcase(os.path.realpath(path))
        return real == top or real.startswith(top + os.sep)

    for path in sorted((folder / "logs" / "files-opened").glob("*.txt")):
        for row in path.read_text(encoding="utf-8", errors="replace").splitlines():
            event, *values = row.split("\t")
            if event == "error" or (event == "subprocess.Popen" and len(values) != 3):
                unjudged.append(row)
                continue
            if event == "subprocess.Popen":
                cwd = values[2].removeprefix("cwd=")
                paths = [cwd, *(os.path.join(cwd, p) for a in _arguments(values[1]) for p in PATH.findall(a))]
            else:
                paths = values
            if event == "socket.connect" or not all(map(inside, paths)):
                outside.add(row)
    return sorted(outside), unjudged


def _arguments(text: str) -> list[str]:
    """The arguments of a program start without the program itself. A start can also have them as one text."""
    try:
        found = ast.literal_eval(text)
    except (ValueError, SyntaxError):
        found = text
    return [str(x) for x in found[1:]] if isinstance(found, list) else [text]


def _unlisted(row: str) -> bool:
    """A row of the lists in which a program started Python in a way that leaves no file list."""
    event, *values = row.split("\t")
    if event != "subprocess.Popen" or len(values) != 3 or not PYTHON.search(" ".join(values[:2])):
        return False
    return bool(UNLISTED.search("python " + " ".join(_arguments(values[1]))))


def list_faults(folder: Path, transcripts: Sequence[Path], shipped: str) -> list[str]:
    """Why the lists of opened files cannot be relied on. "transcripts": the stored copies that were audited."""
    read = [read_transcript(t.read_text(encoding="utf-8"), str(folder)) for t in transcripts]
    commands = [c.text for t in read for c in t.calls if c.kind == "command"]
    out = [f"a transcript cannot be judged: {x}" for t in read for x in t.faults]
    rows = [p for p in (folder / "logs" / "files-opened").glob("*.txt") if p.stat().st_size]
    if not rows and any(PYTHON.search(x) for x in commands):
        out.append("the transcript shows runs of Python, and there is no list of opened files")
    lister = folder / LISTER
    if not lister.is_file() or sha256(lister) != shipped:
        out.append("sitecustomize.py of the folder is gone or is not the shipped one")
    starts = {x for p in rows for x in p.read_text(encoding="utf-8", errors="replace").splitlines() if _unlisted(x)}
    out += [f"Python ran with -S or -I: {x[:160]}" for x in [*filter(UNLISTED.search, commands), *sorted(starts)]]
    return out


def handed_in(folder: Path) -> dict[str, Any]:
    """Is the hand-in whole: keys that can be scored with a procedure, or the statement "no key", and a log? A missing
    hand-in is not the statement "no key". This is not part of the audit."""
    def has_text(name: str) -> bool:
        path = folder / name
        text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
        return bool(text.strip().removeprefix("# Log").strip())
    keys = sorted(x.name for x in (folder / "submission").glob("key-*.json"))
    none, procedure, log = map(has_text, ("submission/none.md", "submission/procedure.md", "logs/log.md"))
    whole = procedure and not none and any(x in WANTED for x in keys) if keys else none
    return {"keys": keys, "none.md": none, "procedure.md": procedure, "log": log, "complete": log and whole}


def freeze(model: str, folder: Path, sessions: Sequence[tuple[Path, Path | None]], results: Path,
           shipped: str, whole: Path = PARKED) -> dict[str, Any]:
    """Copy the submission, its log, and the transcript and request of each session, with hashes and audits. Once only.

    The copy is made in a new folder and gets its name at the end, so a freeze that breaks can be made again.
    "shipped" is the hash of the sitecustomize.py that the folder was made with."""
    to = results / model
    _free(model, results)
    if not sessions:
        raise ValueError("a submission needs the transcript of each session")
    source, place = folder.resolve(), to.resolve()
    if place.is_relative_to(source) or source.is_relative_to(place):
        raise ValueError(f"the folder of the attempt and the place of the freeze overlap: {folder}, {to}")
    results.mkdir(parents=True, exist_ok=True)
    building = Path(tempfile.mkdtemp(prefix=f"{model}.building-", dir=results))
    try:
        record = _build(building, model, folder, sessions, results, shipped, whole)
        building.rename(to)
    except BaseException as error:
        try:
            shutil.rmtree(building)                            # made by this call, so it is ours
        except OSError as why:
            error.add_note(f"The half freeze could not be cleared ({why}). Delete it: {building}")
        raise
    return record


def _build(building: Path, model: str, folder: Path, sessions: Sequence[tuple[Path, Path | None]], results: Path,
           shipped: str, whole: Path) -> dict[str, Any]:
    """Fill the new folder "building" and give its record."""
    for name in KEPT:
        if (folder / name).is_dir():
            shutil.copytree(folder / name, building / name, ignore=shutil.ignore_patterns("__pycache__"))
        elif (folder / name).is_file():
            (building / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(folder / name, building / name)
    audits, broken = [], []
    for n, (path, asked) in enumerate(sessions, 1):
        copy, request = building / f"transcript-{n}.jsonl", building / f"request-{n}.txt"
        raw, origin = path.read_text(encoding="utf-8"), None
        if asked:
            shutil.copyfile(asked, request)
        if session.is_session(raw):
            write_text(copy, session.convert(raw))
            place = whole / f"route-{results.name}-{model}-session-{n}.jsonl"
            origin = {"place": place.as_posix(), "sha256": sha256(path)}
            if asked and session.request(copy.read_text(encoding="utf-8")).strip() != request.read_text(
                    encoding="utf-8").strip():
                broken.append(f"session {n}: the request is not the one that the session got")
        else:
            shutil.copyfile(path, copy)
        got = audit(copy, deny=None, allow=str(folder.resolve()), cwd=str(folder),
                    request=request.read_text(encoding="utf-8") if asked else None)
        broken += [f"session {n}: {x}" for x in got.cut]
        audits.append({"transcript": copy.name, "whole session file": origin,
                       "request": request.name if asked else "not known", "sha256": got.sha256,
                       "model": got.model, "passed": got.passed, "calls": got.calls, "reasons": got.reasons,
                       "notes": got.notes, "harness": got.harness})
    if broken:
        raise RuntimeError(f"nothing is frozen, the transcripts are not whole: {broken}")
    for (path, _), row in zip(sessions, audits, strict=True):
        if at := row["whole session file"]:
            _archive(path, Path(at["place"]), at["sha256"])
    outside, unjudged = file_lists(folder)
    flagged = [{"where": a["transcript"], "what": x} for a in audits for x in a["reasons"]]
    flagged += [{"where": "logs/files-opened", "what": x} for x in outside]
    record = {"frozen": now(), "files": _files(building), "audits": audits, "flagged": flagged,
              "hand-in": handed_in(building),
              "not judged": {"count": len(unjudged), "rows": sorted(set(unjudged))},
              "reasons": list_faults(folder, [building / a["transcript"] for a in audits], shipped)}
    if flagged:
        _store_new(_review(model, results), [{**x, **dict.fromkeys(ANSWERS), "why": ""} for x in flagged])
    _store(building / "frozen.json", record)
    return record


def _archive(source: Path, place: Path, digest: str) -> None:
    """Copy the whole session file. A copy that is there stays: the same file is used, another is an error."""
    if not place.exists():
        place.parent.mkdir(parents=True, exist_ok=True)
        with source.open("rb") as old, place.open("xb") as new:
            shutil.copyfileobj(old, new)
    if sha256(place) != digest:
        raise RuntimeError(f"{place} is another file than {source}. Nothing is written over it: look at it "
                           "and move it")


def _free(model: str, results: Path) -> None:
    if (results / model / "frozen.json").exists():
        raise RuntimeError(f"{model} is frozen already")
    if (results / model).exists():
        raise RuntimeError(f"{results / model} is there and has no frozen.json. No freeze made it: look at it "
                           "and move it")


def _review(model: str, results: Path) -> Path:
    return results / f"flagged-{model}.json"


def _files(folder: Path) -> dict[str, str]:
    """Every file of a frozen folder but the record itself."""
    return {p.relative_to(folder).as_posix(): sha256(p) for p in sorted(folder.rglob("*"))
            if p.is_file() and p != folder / "frozen.json"}


def stopped(model: str, folder: Path, reason: str, results: Path) -> dict[str, Any]:
    """Record an attempt that somebody else ended. Its files are hashed and stay in place; its keys are not used."""
    _free(model, results)
    record = {"frozen": now(), "files": {}, "folder": folder.as_posix(), "folder_sha256": hashes(folder),
              "reasons": [reason]}
    _store_new(results / model / "frozen.json", record)
    return record


def unchanged(model: str, results: Path) -> dict[str, Any]:
    """The frozen record, when the folder holds exactly the frozen files: none changed, none gone, none new."""
    record: dict[str, Any] = json.loads((results / model / "frozen.json").read_text(encoding="utf-8"))
    here = _files(results / model)
    then = {name: value["released_sha256"] if isinstance(value, dict) else value
            for name, value in record["files"].items()}
    if bad := sorted(name for name in {*here, *then} if here.get(name) != then.get(name)):
        raise RuntimeError(f"{model}: changed after the freeze: {bad}")
    return record


def real_reads(model: str, record: Mapping[str, Any], results: Path) -> list[str]:
    """The flagged places that one of the two readers found to be real reads. Every place needs both answers first."""
    flagged = record.get("flagged", [])
    if not flagged:
        return []
    rows = json.loads(_review(model, results).read_text(encoding="utf-8"))
    if [(x["where"], x["what"]) for x in rows] != [(x["where"], x["what"]) for x in flagged]:
        raise RuntimeError(f"{model}: the review does not list the flagged places")
    if open_rows := [x["what"] for x in rows if not x["why"].strip()
                 or not all(isinstance(x[a], bool) for a in ANSWERS)]:
        raise RuntimeError(f"{model}: no answer in {_review(model, results).name} for: {open_rows[:5]}")
    return [f"a real read outside the folder: {x['what']}" for x in rows if any(x[a] for a in ANSWERS)]


def judge_file(path: Path, texts: Mapping[str, Sequence[Line]]) -> dict[str, Any]:
    """One handed-in file. A key that cannot be read is its own result. Any other error is our fault: raised."""
    try:
        key = read_key(path.read_text(encoding="utf-8"))
    except ValueError as e:
        out: dict[str, Any] = {"valid": False, "faults": [str(e)[:300]]}
    else:
        out = judge_key(key, texts)
    if not out["valid"] and _passed_first_check(path):
        out["note"] = "it passed the check of the kit in its folder (the first version), and fails the strict reading"
    return out


def _passed_first_check(path: Path) -> bool:
    """The check that the two running folders had: plain JSON, where a repeated field and extra decimals get lost."""
    try:
        key = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return False
    name = key.get("language") if isinstance(key, dict) else None
    return name in lang.names() and not faults(key, lang.load(name))


def judge_key(key: Any, texts: Mapping[str, Sequence[Line]]) -> dict[str, Any]:
    """One key on the judged lines of each text, under both versions of the rule."""
    name = key.get("language") if isinstance(key, dict) else None
    if name not in lang.names():
        return {"valid": False, "faults": ["no such language"]}
    out: dict[str, Any] = {"valid": True, "language": name, "texts": {}}
    for text, lines in texts.items():
        row = {}
        for by in rule.RULES:
            v = rule.single(key, lines, lang.load(name), by)
            if not v.valid:
                return {"valid": False, "faults": list(v.faults[:5])}
            row[by.name] = {"D": v.d, "F - T": v.over, "letters": v.parts[0].letters,
                            "failed": [c for c, good in v.parts[0].conditions.items() if not good]}
        out["texts"][text] = row
    return out


def score(results: Path, texts: Mapping[str, Sequence[Line]], models: Sequence[str] = MODELS) -> dict[str, Any]:
    """The keys of every attempt of these results. Nothing is worked out before all are frozen."""
    if missing := [m for m in models if not (results / m / "frozen.json").is_file()]:
        raise RuntimeError(f"not frozen yet: {missing}")
    if (results / "scores.json").exists():
        raise RuntimeError("the keys are scored already")
    records = {m: unchanged(m, results) for m in models}
    reads = {m: real_reads(m, record, results) for m, record in records.items()}
    out = {m: _entry(record, reads[m], results / m, lambda: texts) for m, record in records.items()}
    _store_new(results / "scores.json", out)
    return out


def _entry(record: Mapping[str, Any], reads: Sequence[str], folder: Path,
           texts: Callable[[], Mapping[str, Sequence[Line]]]) -> dict[str, Any]:
    """The entry of one attempt in scores.json. "texts" is asked only when there is a key to score."""
    reasons, flagged = [*record["reasons"], *reads], record.get("flagged", [])
    found = sorted(Path(x).name for x in record["files"] if KEY.fullmatch(x))
    used = [x for x in WANTED if x in found and not reasons]
    return {"audit": "none" if "audits" not in record else "failed" if flagged else "passed",
            "standing": "not scored" if reasons else AUDIT_FAILED if flagged else "proposal only",
            "reasons": reasons, "flagged": flagged, "hand-in": record.get("hand-in"),
            "keys": {x: judge_file(folder / "submission" / x, texts()) for x in used},
            "not scored": [x for x in found if x not in used]}


def recheck(results: Path) -> list[str]:
    """What does not follow from the stored files of these attempts, for the report. Nothing is written.

    The audits of the transcripts and the checks of the working folder are not repeated: that folder is not here.
    """
    ends = [(name, check) for name, check in (("scores.json", _rescored), ("closing.json", _reclosed))
            if (results / name).is_file()]
    if not ends:
        return ["there is no scores.json and no closing.json, so nothing says how the attempts ended"]
    return [x for _, check in ends for x in check(results)]


def _rescored(results: Path) -> list[str]:
    stored = json.loads((results / "scores.json").read_text(encoding="utf-8"))
    frozen = sorted(p.parent.name for p in results.glob("*/frozen.json"))
    if sorted(stored) != frozen or not frozen:
        return [f"scores.json has the attempts {sorted(stored)}, and {frozen} are frozen"]
    out = []
    for m in frozen:
        try:
            record = unchanged(m, results)
            made = _entry(record, real_reads(m, record, results), results / m,
                          lambda: {x: manuscript_unit(x).judged for x in LAYOUTS})
        except RuntimeError as e:
            out.append(str(e))
            continue
        if "audits" in record and record.get("hand-in") != handed_in(results / m):
            out.append(f"{m}: the hand-in is not the one that frozen.json describes")
        if odd := sorted(k for k in {*made, *stored[m]} if json.loads(json.dumps(made)).get(k) != stored[m].get(k)):
            out.append(f"{m}: scores.json is not what the frozen files give: {', '.join(odd)}")
    return out


def _reclosed(results: Path) -> list[str]:
    """An attempt whose freeze stopped. closing.json has the hashes; it has no passed audit, so no key of it counts."""
    closing, folder = json.loads((results / "closing.json").read_text(encoding="utf-8")), results / "astra"
    here = _files(folder) | {f"../{p.name}": sha256(p) for p in results.iterdir() if p.is_file()}
    then = {name: x.get("released_sha256", x["copy_sha256"]) for name, x in closing["files"].items()}
    out = []
    if bad := sorted(x for x in {*here, *then} if here.get(x) != then.get(x) and (x in then or x[:3] != "../")):
        out.append(f"changed after closing.json was written: {bad}")
    if closing["audit"] != NO_VERDICT:
        out.append(f"closing.json gives the audit as {closing['audit']!r}, and nothing was frozen")
    if closing["hand-in"] != handed_in(folder) or closing["hand-in"]["keys"]:
        out.append("closing.json does not describe the hand-in, or there is a key without a passed audit")
    return out


def main(given: Sequence[str]) -> int:
    args, results = list(given), RESULTS
    if "--results" in args:
        at = args.index("--results")
        if args.count("--results") > 1 or at == len(args) - 1:
            print(__doc__)
            return 2
        results = Path(args[at + 1]).resolve()
        del args[at:at + 2]
    freezes = len(args) >= 4 and len(args) % 2 == 0 and args[0] == "freeze"
    if not (freezes or (len(args) == 3 and args[0] == "stopped") or args == ["score"]):
        print(__doc__)
        return 2
    kit = json.loads((results / "kit.json").read_text(encoding="utf-8"))
    folders = by_name([Path(x) for x in kit["folders"]])
    if args == ["score"]:
        print(json.dumps(score(results, {x: manuscript_unit(x).judged for x in LAYOUTS}, list(folders)), indent=1))
        return 0
    if args[1] not in folders:
        print(f"{results / 'kit.json'} has no attempt {args[1]}, only {list(folders)}")
        return 2
    if freezes:
        sessions = [(Path(t), None if r == "-" else Path(r)) for t, r in zip(args[2::2], args[3::2], strict=True)]
        record = freeze(args[1], folders[args[1]], sessions, results, kit["sitecustomize_sha256"])
        print(json.dumps({k: v for k, v in record.items() if k != "files"}, ensure_ascii=False, indent=1))
        return 0
    record = stopped(args[1], folders[args[1]], args[2], results)
    print(f"{len(record['folder_sha256'])} files, not scored: {record['reasons'][0]}")
    return 0
