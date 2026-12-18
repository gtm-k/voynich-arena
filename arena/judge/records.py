"""Stored runs, and everything that is worked out from them.

A run folder holds run.json (cell, commit, salt), runs/<run>.json (the keys that the solver gave, hashes and
times) and inputs/<run>.json (the role, the judged part, and for a control its key and plaintext). The name of a
run is its place in the queue. An input is written after its solver has returned. The solver runs store no score.
D and the status are computed here, after the last run, from these files and the language models alone.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from statistics import median
from typing import Any

from arena.judge import rule, status
from arena.judge.cell import Cell, Job, cell_from, final_jobs, tuning_jobs
from arena.judge.status import CONTROL, MANUSCRIPT, NEGATIVES, TRUE_KEY, Result
from arena.models import usable
from arena.types import LangModel, Line

Load = Callable[[str], LangModel]
OUTSIDE = "outside"          # the outcome of a run that failed for a reason outside the solver
TUNING = "tuning, no status"
CALLS = "calls.jsonl"
TOLERANCE = 1e-6             # two computers may differ in the last digits of a sum


def digest(value: Any) -> str:
    """SHA-256 of a JSON value in one fixed form."""
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()


def pack(lines: Sequence[Line]) -> list[list[str]]:
    return [[x.sheet, x.page, " ".join(x.words)] for x in lines]


def unpack(rows: Sequence[Sequence[str]]) -> list[Line]:
    return [Line(sheet, page, tuple(words.split())) for sheet, page, words in rows]


def read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def log_at(folder: Path) -> Path:
    """The log of final runs of the route, beside the run folders."""
    return folder.resolve().parent / "final_runs.jsonl"


def _log_of_route(folder: Path) -> list[dict[str, Any]]:
    at = log_at(folder)
    return [json.loads(x) for x in at.read_text(encoding="utf-8").splitlines()] if at.is_file() else []


def events(folder: Path, kind: str) -> list[dict[str, Any]]:
    """The lines of one kind in the log that belong to this run folder."""
    return [x for x in _log_of_route(folder) if x["run"] == folder.resolve().name and x["event"] == kind]


def start_number(folder: Path) -> int:
    """The place of this run among the starts in the log of its route. Only the log knows it."""
    starts = [x["run"] for x in _log_of_route(folder) if x["event"] == "started"]
    return starts.index(folder.resolve().name) + 1 if folder.resolve().name in starts else 0


def complete(folder: Path) -> bool:
    """The runner wrote that every run was accepted, and that the code was still the committed code."""
    return bool(events(folder, "complete"))


def jobs_of(run: Mapping[str, Any]) -> list[Job]:
    """The runs that a folder has to hold, worked out again from its salt or its tuning numbers."""
    if run["mode"] == "final":
        return final_jobs(cell_from(run["cell"]), run["salt"])
    return tuning_jobs(run["controls"], run["negatives"], run["first_seed"])


def input_of(job: Job, judged: Sequence[Line], known: Mapping[str, Any]) -> dict[str, Any]:
    """What is stored of an input: its role, its judged part, and for a control the true key and the plaintext."""
    return {"group": job.group, "layout": job.layout, "number": job.number, "seed": job.seed,
            "judged": pack(judged), **known}


def _fault(job: Job, given: Mapping[str, Any], got: Mapping[str, Any]) -> str:
    """Why the stored files of a run cannot be trusted; empty when they can."""
    if given["seed"] != job.seed or got["solver_seed"] != job.solver_seed or \
            (given["group"], given["layout"], given["number"]) != (job.group, job.layout, job.number):
        return "the seed or the role does not follow from the salt"
    if digest(given) != got.get("input_sha256"):
        return "the stored input does not match its hash"
    if got["outcome"] == "done" and digest(got["keys"]) != got.get("output_sha256"):
        return "the keys do not match their hash"
    if got["outcome"] == "done" and not got.get("solving_sha256"):
        return "the hash of the solving part is gone"
    return ""


def _audited(folder: Path, job: Job) -> bool:
    """The model calls of a run are joined as lines of calls.jsonl in the run folder, with the run id
    "<folder name>.<run>". There must be one at least, and for each role the last attempt must have passed."""
    at, last = folder / CALLS, {}
    for row in at.read_text(encoding="utf-8").splitlines() if at.is_file() else []:
        call = json.loads(row)
        if call["run_id"] == f"{folder.name}.{job.id}":
            last[call["role"]] = call
    return bool(last) and all(usable(x) for x in last.values())


def _or_invalid(job: Job, by: rule.Rule,
                call: Callable[[], tuple[rule.Verdict, bool | None]]) -> tuple[rule.Verdict, bool | None]:
    """One key must not stop the report of a whole folder: an unexpected error makes this run invalid."""
    try:
        return call()
    except Exception as e:
        cause = e.__cause__ or (None if e.__suppress_context__ else e.__context__)
        why = f"{job.id}, rule {by.name}, error while judging: {type(e).__name__}: {e}"
        if cause is not None:
            why += f" (caused by {type(cause).__name__}: {cause})"
        return rule.Verdict(False, None, rule.NONE, None, None, (), (why,)), None


def _judge(job: Job, cell: Cell, folder: Path, load: Load, by: rule.Rule) -> list[Result]:
    """The result of one run; for a control also the result of its true key. Damaged files make it unaudited."""
    try:
        return _judge_files(job, cell, folder, load, by)
    except (ValueError, LookupError, TypeError, AttributeError) as e:
        why = f"damaged record: {type(e).__name__}: {e}"[:300]
        both = (job.group, TRUE_KEY) if job.group == CONTROL else (job.group,)
        return [Result(g, job.layout, job.number, "unaudited", why=why) for g in both]


def _judge_files(job: Job, cell: Cell, folder: Path, load: Load, by: rule.Rule) -> list[Result]:
    both = (job.group, TRUE_KEY) if job.group == CONTROL else (job.group,)
    given_at, got_at = folder / "inputs" / f"{job.id}.json", folder / "runs" / f"{job.id}.json"
    got = read(got_at) if got_at.is_file() else None
    if got_at.is_file() and not isinstance(got, dict):
        raise TypeError("the record is not a JSON object")
    if got is None or not given_at.is_file():
        why = "not run" if got is None else got["why"] or "its stored input is gone"
        return [Result(g, job.layout, job.number, "missing", why=why) for g in both]
    given, out = read(given_at), []
    if why := _fault(job, given, got):
        return [Result(g, job.layout, job.number, "unaudited", why=why) for g in both]
    lines = unpack(given["judged"])
    if job.group == CONTROL:
        true, _ = _or_invalid(job, by, lambda: (rule.single(given["key"], lines, load(cell.language), by), None))
        out.append(_result(TRUE_KEY, job, true, None))
    if got["outcome"] != "done":                       # the runner decided this, also about time
        return [*out, Result(job.group, job.layout, job.number, "missing", why=got["why"])]
    if cell.uses_model and not _audited(folder, job):
        why = "no call record with a passed audit"
        return [*out, Result(job.group, job.layout, job.number, "unaudited", why=why)]

    def judged() -> tuple[rule.Verdict, bool | None]:
        verdict = rule.ranked(got["keys"], lines, [load(x) for x in cell.languages], by)
        if job.group != CONTROL or not verdict.valid:
            return verdict, None
        return verdict, rule.is_read(verdict, got["keys"], lines, load(cell.language), "".join(given["plain"]))
    return [*out, _result(job.group, job, *_or_invalid(job, by, judged))]


def _result(group: str, job: Job, v: rule.Verdict, was_read: bool | None) -> Result:
    return Result(group, job.layout, job.number, "valid" if v.valid else "invalid", v.d, was_read, v.language,
                  v.over, v.margin, "; ".join(v.faults[:3]))


def ended(folder: Path, job: Job) -> bool:
    """The run has its file and need not run again. A failure outside the solver may run again; a time-out may not."""
    at = folder / "runs" / f"{job.id}.json"
    return at.is_file() and record_of(at).get("outcome") != OUTSIDE


def record_of(path: Path) -> dict[str, Any]:
    """A stored record; empty when the file is absent or damaged."""
    try:
        value = read(path)
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def finished(folder: Path, run: Mapping[str, Any]) -> bool:
    return all(ended(folder, j) for j in jobs_of(run))


def judge_folder(folder: Path, run: Mapping[str, Any], load: Load,
                 rules: Sequence[rule.Rule] = rule.RULES) -> dict[str, Any]:
    """The report of a run folder: one part for each rule, the official one first.

    run is the content of run.json. The caller has read it, and for a status has verified it; it is not read here.
    The manuscript texts of a final run are judged only after the runner has logged it as complete. Before that they
    count as missing.
    """
    cell, jobs = cell_from(run["cell"]), sorted(jobs_of(run), key=lambda j: (j.group, j.number))
    if run["mode"] == "final" and not complete(folder):
        jobs = [j for j in jobs if j.group != MANUSCRIPT]
    parts = []
    for by in rules:
        results = [r for j in jobs for r in _judge(j, cell, folder, load, by)]
        if run["mode"] == "final":
            part = status.report(results, run["cell"], start_number(folder))
        else:
            part = {"status": TUNING, "cell": run["cell"], "groups": _tuning_counts(results),
                    "runs": [vars(r) for r in results]}
        parts.append({"rule": by.name, "standing": by.standing, "note": by.note, **part})
    return {"status": parts[0]["status"], "status_rule": parts[0]["rule"],
            "solver_seconds": _times(folder), "rules": parts}


def by_version(report: Mapping[str, Any]) -> dict[str, Any]:
    """Index both results by version. A repeated version must never hide a result."""
    parts = report["rules"]
    indexed = {p["rule"]: p for p in parts}
    if len(indexed) != len(parts) or set(indexed) != {r.name for r in rule.RULES}:
        raise ValueError("expected one result for each rule, 2.2 and 2.1")
    return indexed


def report_differences(stored: dict[str, Any], computed: dict[str, Any]) -> list[str]:
    """Check the complete report in the format in which it was written, regardless of list order."""
    try:
        old, new = by_version(stored), by_version(computed)
    except (KeyError, TypeError, ValueError) as e:
        return [f"/rules: {e}"]
    expected = dict(computed)
    if "status_rule" not in stored:
        # The first format also froze the old labels. Check its prose as well as its counts.
        expected.pop("status_rule")
        expected["status"] = new["2.1"]["status"]
        new["2.1"] = new["2.1"] | {"standing": "official"}
        new["2.2"] = new["2.2"] | {"standing": "proposed, the owner has not decided"}
    return differences(stored | {"rules": old}, expected | {"rules": new})


def _times(folder: Path) -> dict[str, Any]:
    """Median and longest solver time of the runs in which the solver was called."""
    every = [record_of(p) for p in sorted((folder / "runs").glob("*.json"))]
    seconds = [x["seconds"] for x in every
               if x.get("outcome") not in (None, OUTSIDE) and isinstance(x.get("seconds"), int | float)]
    return {"runs": len(seconds), "median": median(seconds) if seconds else None,
            "longest": max(seconds, default=None)}


def _tuning_counts(results: Sequence[Result]) -> dict[str, Any]:
    out = {}
    for group in (CONTROL, TRUE_KEY, *NEGATIVES):
        here = [r for r in results if r.group == group]
        valid = sum(r.outcome == "valid" for r in here)
        hits = sum(bool(r.read if group == CONTROL else r.d) for r in here)
        count = {x: sum(r.outcome == x for r in here) for x in status.OUTCOMES}
        out[group] = {"required": len(here), **count, "hits": hits if here and valid == len(here) else None}
    return out


def render(rep: Mapping[str, Any]) -> str:
    """The whole report as text: each rule under its name, the official one first."""
    out = []
    labels = {r.name: r.standing for r in rule.RULES}
    for part in sorted(rep["rules"], key=lambda p: p["rule"] != rule.OFFICIAL.name):
        standing = labels.get(part["rule"], part["standing"])
        out += [f"=== Rule {part['rule']} ({standing}) ===", *([part["note"]] if part["note"] else []),
                render_tuning(part) if "runs" in part else status.render(part), ""]
    t = rep["solver_seconds"]
    times = f"median {t['median']:.1f} s, longest {t['longest']:.1f} s" if t["runs"] else "none"
    return "\n".join([*out, f"Solver time of {t['runs']} runs: {times}"])


def render_tuning(rep: Mapping[str, Any]) -> str:
    out = [TUNING]
    for group, c in rep["groups"].items():
        if not c["required"]:
            out.append(f"  {group:12} not requested")
            continue
        hits = "no count, not all runs are valid" if c["hits"] is None else f"{c['hits']} of {c['required']}"
        out.append(f"  {group:12} {hits}; " + ", ".join(f"{x} {c[x]}" for x in status.OUTCOMES))
    for r in rep["runs"]:
        over = "none" if r["over"] is None else f"{r['over']:+.3f}"
        out.append(f"    {r['group']:10} {r['layout']} {r['number']:3}  {r['outcome']:8} D {r['d']}  read {r['read']}  "
                   f"L* {r['language']}  F - T {over}  {r['why']}".rstrip())
    return "\n".join(out)


def differences(old: Any, new: Any, where: str = "") -> list[str]:
    """Every place in which two reports differ."""
    if isinstance(old, dict) and isinstance(new, dict):
        return [x for k in sorted(set(old) | set(new))
                for x in differences(old.get(k, "absent"), new.get(k, "absent"), f"{where}/{k}")]
    if isinstance(old, list) and isinstance(new, list) and len(old) == len(new):
        return [x for i, (a, b) in enumerate(zip(old, new, strict=True)) for x in differences(a, b, f"{where}/{i}")]
    if isinstance(old, float) and isinstance(new, float) and abs(old - new) <= TOLERANCE:
        return []
    return [] if old == new and type(old) is type(new) else [f"{where}: stored {old!r}, computed {new!r}"]
