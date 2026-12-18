"""Every stored final cell, judged again by arena.runner.recheck and compared with its stored status.

This module holds no part of the rule: where it works out a status, it calls arena.judge.status. A cell is found by the
log of final runs of its route, and a run folder that the log does not name is a fault. What was checked is what is
returned: no file is read again for the page. When the log lines and the folder of a run are both gone, nothing here can
see it. A lost "complete" line of a run that has its other lines is not seen either.
"""

from __future__ import annotations

import importlib
import json
import re
from collections import Counter
from collections.abc import Callable, Container, Iterable, Iterator
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import partial
from hashlib import sha256
from multiprocessing import get_context
from pathlib import Path
from typing import Any

from arena import runner
from arena.judge import records, status
from arena.report import ink, photographs, pictures
from arena.report.routes import LIMITS, PARTS, SETS, ReplySet

# The inputs of these four cells hold Arabic texts under CC BY-NC-SA, so they are not in git. Route, run folder and the
# SHA-256 of the whole status.json, because nothing else can show a change in it. Every other cell whose inputs are gone
# is a mismatch. The list has names and no pattern, so that no cell can slip into it.
STORED_ONLY = {
    ("c", "20261217T084747Z-simple-arabic-5-1d4e"): "66fb31f7993e43503f84a3599420ddb84d70062e0784090bd87e4abaec6eb084",
    (
        "c",
        "20261217T090051Z-nomenclator-arabic-5-070e",
    ): "9051ac142204b51e1afd5019fb457fc83334dce10243b169219f15e8d6d779ac",
    (
        "c",
        "20261217T091250Z-nomenclator-arabic-37-29a6",
    ): "2d10dfc3e388cebaa217be0f4bdf4e11ec30b51e7bce87d593dd92df9aae38aa",
    (
        "c",
        "20261217T094358Z-nomenclator-arabic-56-e439",
    ): "97cc372a61666871dcf5bb93431a6a8a0dd4106e2334604d81457faff09f9bb9",
}
RUN_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*")
NOT_RECOMPUTED = "stored status, not recomputed here (licence)"

NO_NOTE = "no limit note for this cell"

Judged = tuple[dict[str, Any], list[str]]  # the report that was checked, and what is wrong with it
Check = Callable[[Path], Judged]
Replayer = Callable[[ReplySet, Path], Judged]
Map = Callable[[Check, Iterable[Path]], Iterable[Judged]]


@dataclass(frozen=True)
class CellResult:
    """A cell with its stored report. "recomputed" is False for the cells of STORED_ONLY alone."""

    route: str
    run: str
    report: dict[str, Any]
    recomputed: bool
    beside: str = ""  # print_beside_status of the limits.json of the route, or NO_NOTE where that is by design
    job_ids: dict[str, str] = field(default_factory=dict)  # group, layout and number to the job in runs/

    @property
    def name(self) -> str:
        return str(self.report["rules"][0]["cell"]["name"])


@dataclass(frozen=True)
class Collected:
    cells: tuple[CellResult, ...]
    stopped: tuple[str, ...]  # final runs that started and have no status
    faults: tuple[str, ...]  # each one names its cell; one is enough to fail the build
    calls: tuple[tuple[str, dict[str, Any]], ...] = ()  # route and line of every stored record of a model call
    replays: tuple[tuple[ReplySet, dict[str, Any]], ...] = ()  # sets of model replies, scored again in this build
    crops: pictures.Crops | None = None  # the cut-outs of Route D1, when its folder is there
    photos: tuple[photographs.Detail, ...] = ()


def recheck(folder: Path) -> Judged:
    """The report as "python -m arena recheck" works it out, with the differences that it prints. An error is one too.
    The folder has to fit the log first. The runner refuses strange sources, before it imports anything."""
    try:
        if found := against_log(folder, records.read(folder / "status.json")):
            return {}, found
        report, found = runner.recheck(folder)
        return json.loads(json.dumps(report)), found
    except Exception as e:  # whatever is wrong with one folder, the build names the cell and fails
        return {}, [f"cannot be judged again: {type(e).__name__}: {e}"]


def against_log(folder: Path, report: dict[str, Any]) -> list[str]:
    """A status and run.json against the log of final runs. This needs no inputs."""
    try:
        run = records.read(folder / "run.json")
        return runner._against_log(folder, run) + runner._against_finish(folder, report, True)
    except Exception as e:
        return [f"cannot be compared with the log: {type(e).__name__}: {e}"]


def against_counts(report: dict[str, Any]) -> list[str]:
    """Status and intervals worked out again from the stored counts, with the functions of the judge."""
    out = []
    for part in report["rules"]:
        groups = part["groups"]
        hits = {g: x["hits"] for g, x in groups.items() if g != status.MANUSCRIPT}
        for g, n in hits.items():
            low_high = None if n is None else [round(x, 4) for x in status.interval(n, status.DRAWS)]
            out += records.differences(groups[g]["interval"], low_high, f"rule {part['rule']}/{g}/interval")
        now = status.decide(
            all(x["valid"] == x["required"] for x in groups.values()),
            {g: hits[g] or 0 for g in status.NEGATIVES},
            hits[status.CONTROL] or 0,
            hits[status.TRUE_KEY] or 0,
            any(m["d"] for m in part["manuscript"].values()),
        )
        out += records.differences(part["status"], now, f"rule {part['rule']}/status")
    version = report.get("status_rule", "2.1")
    by_rule = records.by_version(report)
    if not isinstance(version, str) or version not in by_rule:
        return [*out, f"unknown status_rule: {version!r}"]
    return out + records.differences(report["status"], by_rule[version]["status"], "status")


def _stored_only(folder: Path) -> Judged:
    """All that can be checked of a cell of STORED_ONLY. The bytes are read once."""
    try:
        data = (folder / "status.json").read_bytes()
        if sha256(data).hexdigest() != STORED_ONLY[_key(folder)]:
            return {}, ["status.json does not have the SHA-256 that arena/report/collect.py holds for it"]
        report = json.loads(data)
        return report, against_log(folder, report) + against_counts(report)
    except Exception as e:
        return {}, [f"cannot be checked: {type(e).__name__}: {e}"]


def _key(folder: Path) -> tuple[str, str]:
    return folder.parent.name, folder.name


def _rows(at: Path, results: Path) -> tuple[list[dict[str, Any]], list[str]]:
    """The lines of a JSON-lines file, and a fault for each line that is no JSON object."""
    if not at.is_file():
        return [], [f"results/{at.relative_to(results).as_posix()} must be a file"]
    rows, faults = [], []
    for n, line in enumerate(at.read_text(encoding="utf-8").splitlines(), 1):
        try:
            row = json.loads(line)
        except ValueError:
            row = None
        if isinstance(row, dict):
            rows.append(row)
        else:
            faults.append(f"{at.relative_to(results).as_posix()}, line {n}: not a JSON object")
    return rows, faults


def _runs(log: Path, results: Path) -> tuple[dict[str, set[str]], list[str]]:
    """Each run that the log of a route names, with its events. Each of them has to be started once in this log."""
    rows, faults = _rows(log, results)
    events: dict[str, list[str]] = {}
    for x in rows:
        name = x.get("run")
        if isinstance(name, str) and RUN_NAME.fullmatch(name):
            events.setdefault(name, []).append(str(x.get("event")))
        else:
            faults.append(f"{log.parent.name}: {name!r} in final_runs.jsonl is not a name of a run folder")
    for name, seen in events.items():
        if seen.count("started") != 1:
            faults.append(
                f"{log.parent.name}/{name}: final_runs.jsonl has {seen.count('started')} started lines for it"
            )
    return {name: set(seen) for name, seen in events.items()}, faults


def _unlogged(results: Path, logged: Container[tuple[str, str]]) -> list[str]:
    """Run folders that no log knows, and that are not a tuning run by their own run.json."""
    out = []
    for folder in sorted(p for p in results.glob("*/*") if p.is_dir() and _key(p) not in logged):
        if not any((folder / x).exists() for x in ("run.json", "status.json", "runs")):
            continue
        mode = records.record_of(folder / "run.json").get("mode")
        if mode == "final":
            out.append(f"{'/'.join(_key(folder))}: run.json has a final run that is not in final_runs.jsonl")
        elif mode != "tune":
            out.append(f"{'/'.join(_key(folder))}: run.json is gone or damaged, and no log names this run")
    return out


def _beside(folder: Path, name: str) -> tuple[str, list[str]]:
    """The note that has to stand beside each status of this cell. A lost note is a fault."""
    route, run = _key(folder)
    if route not in LIMITS:
        return "", []
    try:
        entries = dict[str, Any](records.read(folder.parent / "limits.json"))
    except (OSError, ValueError, TypeError) as e:
        return "", [f"limits.json of the route is gone or damaged: {type(e).__name__}"]
    if not entries:
        return "", ["limits.json of the route is empty"]
    if run not in entries and name in LIMITS[route]:
        return NO_NOTE, []
    entry = entries.get(run)
    note = entry.get("print_beside_status") if isinstance(entry, dict) else None
    if not isinstance(entry, dict) or not isinstance(note, str) or not note:
        return "", ["limits.json of the route has no print_beside_status for this cell"]
    if entry.get("cell") != name:
        return "", [f"the entry in limits.json is for the cell {entry.get('cell')!r}"]
    return note, []


def _calls(results: Path) -> tuple[list[tuple[str, dict[str, Any]]], list[str]]:
    """Every stored record of a model call, once. A route can keep a copy of a record in a second file, and it has to be
    equal."""
    found: dict[tuple[str, ...], dict[str, Any]] = {}
    faults = []
    for at in sorted(results.rglob("calls.jsonl")):
        route = at.relative_to(results).parts[0]
        rows, bad = _rows(at, results)
        faults += bad
        keys = [(route, *(str(x.get(k)) for k in ("run_id", "role", "attempt"))) for x in rows]
        often = Counter(keys)
        for key, row in zip(keys, rows, strict=True):
            if found.setdefault(key, row) != row or often[key] > 1:
                faults.append(f"{route}: the call {key[1]}, role {key[2]}, attempt {key[3]} has more than one record")
    return [(key[0], row) for key, row in sorted(found.items(), key=lambda x: x[0])], faults


def replay(one: ReplySet, folder: Path) -> Judged:
    """The stored replies of a model, scored again by the program of their route. A reply counts only with its audit."""
    try:
        report, found = importlib.import_module(one.module).replay(folder)
        return json.loads(json.dumps(report)), found
    except Exception as e:
        return {}, [f"cannot be scored again: {type(e).__name__}: {e}"]


def _replays(results: Path, again: Replayer) -> tuple[list[tuple[ReplySet, dict[str, Any]]], list[str]]:
    out, faults = [], []
    for one in SETS:
        if (results / one.folder).is_dir():
            report, found = again(one, results / one.folder)
            faults += [f"{one.route}, {one.name}: {x}" for x in found]
            if not found:
                out.append((one, report))
    known = {results / one.folder for one in SETS}
    for at in sorted(x for one in SETS for x in results.glob(f"{one.route}/*/report.json")):
        if at.parent not in known:
            faults.append(f"{at.parent.relative_to(results).as_posix()}: a set of replies that SETS in routes.py lacks")
    return out, faults


def _parts(results: Path) -> list[str]:
    """A declared part that is gone while the rest of its route is there. Without it the page would say less unseen."""
    return [
        f"results/{part} is gone or has the wrong kind for results/{route}"
        for route, part, fits in PARTS
        if (results / route).exists() and not fits(results / part)
    ]


def _others(results: Path, calls: list[tuple[str, dict[str, Any]]]) -> list[str]:
    """The stored results without cells or sets of replies: the picture test of Route G and both attempts of Route H."""

    def open_attempt(folder: Path) -> list[str]:
        expected, other = ("scores.json", "closing.json") if folder.name == "h" else ("closing.json", "scores.json")
        if (folder / other).is_file():
            return [f"found {other}. Only {expected} can close this attempt"]
        if not (folder / expected).is_file():
            return [f"this attempt needs {expected}"]
        return list(importlib.import_module("routes.h.close").recheck(folder))

    checks: dict[str, Callable[[Path], list[str]]] = {
        "g/picture": lambda folder: ink.faults(folder, [row for route, row in calls if route == "g"]),
        "h": open_attempt,
        "h2": open_attempt,
    }
    out = []
    for name, check in checks.items():
        if (results / name).is_dir():
            try:
                found = check(results / name)
            except Exception as e:  # whatever is wrong with the files, the build names the route and fails
                found = [f"cannot be checked: {type(e).__name__}: {e}"]
            out += [f"{name}: {x}" for x in found]
    return out


def _job_ids(run: dict[str, Any]) -> dict[str, str]:
    """A control and its true key share a single job record."""
    ids = {}
    for job in records.jobs_of(run):
        groups = (job.group, status.TRUE_KEY) if job.group == status.CONTROL else (job.group,)
        for group in groups:
            ids[f"{group} {job.layout} {job.number}"] = job.id
    return ids


@contextmanager
def _pool(jobs: int) -> Iterator[Map]:
    with ProcessPoolExecutor(jobs, mp_context=get_context("spawn")) as pool:
        yield partial(pool.map)


def collect(root: Path, jobs: int = 1, check: Check = recheck, replay: Replayer = replay) -> Collected:
    """Judge every stored final cell again. The order is that of the routes and of their logs."""
    results = root / "results"
    stopped, faults, logged = [], list[str](), set[tuple[str, str]]()
    waiting: dict[Path, dict[str, Any]] = {}
    for log in sorted(results.glob("*/final_runs.jsonl")):
        runs, bad = _runs(log, results)
        faults += bad
        logged |= {(log.parent.name, name) for name in runs}
        for name, events in runs.items():
            folder, at = log.parent / name, f"{log.parent.name}/{name}"
            if not folder.is_dir():
                faults.append(f"{at}: the log has this final run, and its folder is gone")
            elif not (run := records.record_of(folder / "run.json")):
                faults.append(f"{at}: run.json is gone or damaged")
            elif not (folder / "status.json").is_file() and not events & {"complete", "finished"}:
                stopped.append(at)
            else:
                waiting[folder] = run
    faults += _unlogged(results, logged)
    if not waiting and not stopped:
        faults.append(f"there is no final run below {results.name}/, so there is nothing to report")
    again = [f for f in waiting if _key(f) not in STORED_ONLY]
    if jobs > 1:
        with _pool(jobs) as many:
            found = dict(zip(again, many(check, again), strict=True))
    else:
        found = {f: check(f) for f in again}
    found |= {f: _stored_only(f) for f in waiting if _key(f) in STORED_ONLY}
    cells = []
    for folder, run in waiting.items():
        report, wrong = found[folder]
        beside = ""
        if not wrong:
            about = [p["cell"] for p in report["rules"]]
            wrong = [f"the cell belongs to route {x['route']!r}" for x in about[:1] if x["route"] != folder.parent.name]
            beside, lost = _beside(folder, str(about[0]["name"]))
            wrong += lost
        faults += [f"{folder.parent.name}/{folder.name}: {x}" for x in wrong]
        if not wrong:
            ids = _job_ids(run) if any(p["not_valid"] for p in report["rules"]) else {}
            cells.append(CellResult(*_key(folder), report, _key(folder) not in STORED_ONLY, beside, ids))
    calls, bad_calls = _calls(results)
    replays, bad_sets = _replays(results, replay)
    crops, bad_crops = None, list[str]()
    if (results / "d1").is_dir():
        crops, bad_crops = pictures.credited(results / "d1", [row for route, row in calls if route == "d1"])
    faults += [*bad_calls, *bad_sets, *(f"d1: {x}" for x in bad_crops), *_parts(results), *_others(results, calls)]
    photos: tuple[photographs.Detail, ...] = ()
    if (results / "v").is_dir():
        try:
            photos = tuple(photographs.summaries(root))
        except Exception as e:
            faults.append(f"v: cannot check photograph results: {type(e).__name__}: {e}")
    return Collected(tuple(cells), tuple(stopped), tuple(faults), tuple(calls), tuple(replays), crops, photos)
