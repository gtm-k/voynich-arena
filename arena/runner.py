"""Run the cells of the scoring contract.

tune   controls and negatives on seeds 1 to 999. It has no way to take a manuscript text.
final  needs committed code. It draws a salt, derives every seed from it, and runs the 102 inputs of a cell in one
       shuffled queue. The solver runs store keys and no score, and their printed text is thrown away, so nothing
       about the manuscript is known before the last run has ended.

Each run is a process of its own. It leaves its result in a pending place. The runner alone accepts it, after the
process has ended by itself, in time and without an error, and the code is still the committed code.
One whose solver passes the time limit is stopped and counts as missing for good.
One that fails outside the solver (a crash at the start, no memory) is made again when the final run goes on.
The solver is not in a sandbox. See the README for what is hidden from it and what is not.
"""
from __future__ import annotations

import importlib
import importlib.util
import json
import multiprocessing
import os
import secrets
import shutil
import subprocess
import time
import traceback
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import Any, cast

from arena.core.files import write_text
from arena.judge import records
from arena.judge.cell import Cell, Job, cell_from, check_pair, load_cell
from arena.judge.disguise import disguise, restore
from arena.judge.status import CONTROL, MANUSCRIPT
from arena.types import Control, LangModel, Negative, TextUnit

SOURCES = "arena.runner"     # the module that gives load, manuscript_unit, make_control and make_negative
KNOWN_SOURCES: tuple[str, ...] = (SOURCES, "routes.b.sources")   # all that a run folder may name
SOURCE_PLACES = ("arena", "routes")                   # where they have to lie in this repository
POLL_S = 0.02
PENDING = "pending"
OUTSIDE_LIMIT_S = 900        # for the start of a run: process, input, language models
EXIT_LIMIT_S = 60            # for the end of a run, after its solver has returned
NOT_RESULTS = ("--", ".", ":(exclude)results")


# --- Where the inputs come from. The tests put a module of made-up texts in this place. ---

def load(name: str) -> LangModel:
    return cast(LangModel, importlib.import_module("arena.lang").load(name))


def manuscript_unit(layout: str) -> TextUnit:
    return cast(TextUnit, importlib.import_module("arena.core.units").manuscript_unit(layout))


def make_control(family: str, language: str, layout: str, error: float, seed: int) -> Control:
    return cast(Control, importlib.import_module("arena.controls").make_control(family, language, layout, error, seed))


def make_negative(family: str, cell_family: str, language: str, layout: str, error: float, seed: int) -> Negative:
    made = importlib.import_module("arena.controls").make_negative(family, cell_family, language, layout, error, seed)
    return cast(Negative, made)


def _sources(name: Any) -> Any:
    """The module that a run folder names. The folder can come from a stranger, and an import runs code. So the name has
    to be a known one, and its file has to lie in this repository, before the module is imported. Looking for the file
    can already import the packages above it, so the import path of this checkout has to be trusted. Only this name is
    checked: the commit and the path strings of run.json go to git and to the file system as they are."""
    if name not in KNOWN_SOURCES:
        raise RuntimeError(f"the run names the sources {name!r}, and only {KNOWN_SOURCES} are accepted")
    try:
        spec = importlib.util.find_spec(name)
    except ModuleNotFoundError:
        spec = None
    places = [Path(__file__).resolve().parents[1] / x for x in SOURCE_PLACES]
    if spec is None or not spec.origin or not any(Path(spec.origin).resolve().is_relative_to(p) for p in places):
        raise RuntimeError(f"the sources {name!r} do not lie in {SOURCE_PLACES} of this repository")
    return importlib.import_module(name)


# --- One run, in its own process ---

def _make_input(job: Job, cell: Cell, sources: Any, mode: str) -> tuple[TextUnit, dict[str, Any]]:
    """The text of a run, and what the judge needs to know about it."""
    if job.group == MANUSCRIPT:
        if mode != "final":
            raise PermissionError("a manuscript text is for final runs only")
        return sources.manuscript_unit(job.layout), {}
    if job.group == CONTROL:
        c = sources.make_control(cell.family, cell.language, job.layout, cell.error, job.seed)
        return c.unit, {"key": c.key, "plain": list(c.plain_judged)}
    return sources.make_negative(job.group, cell.family, cell.language, job.layout, cell.error, job.seed).unit, {}


def _store(path: Path, value: Any) -> None:
    write_text(path, json.dumps(value, ensure_ascii=False, indent=0) + "\n")


class _Clock:
    """The time inside solver calls, shared between a run and the runner.

    The first cell is the moment at which the last call was over. Then each call has two cells, its start and its end.
    A cell is written once, so the runner may read at any moment and never counts a call twice. There is no lock: a
    run that is killed could hold it for ever. All processes of a computer share the monotonic clock.
    """

    def __init__(self, cells: Any) -> None:
        self.cells = cells

    @staticmethod
    def size(calls: int) -> int:
        return 1 + 2 * calls

    def call(self, solve: Callable[[], Any]) -> Any:
        at = next(i for i in range(1, len(self.cells), 2) if not self.cells[i])
        self.cells[at] = time.monotonic()
        try:
            return solve()
        finally:
            self.cells[at + 1] = time.monotonic()

    def all_over(self) -> None:
        self.cells[0] = time.monotonic()

    def waits_to_end(self) -> float | None:
        """Seconds since the last solver call was over; None before that."""
        over = self.cells[0]
        return float(time.monotonic() - over) if over else None

    def spent(self) -> float:
        """Seconds of all calls up to now. The time is read first, so a pause of the reader adds nothing."""
        now, total = time.monotonic(), 0.0
        for at in range(1, len(self.cells), 2):
            if begin := self.cells[at]:
                total += max(0.0, (self.cells[at + 1] or now) - begin)
        return total


def _work(job: Job, raw_cell: dict[str, Any], folder: str, sources_name: str, mode: str, cells: Any) -> None:
    """Make the input, let the solver work on its disguised solving part, and leave input and keys as pending.

    Nothing about the input is written before the solver has returned.
    """
    if mode == "final":
        quiet = os.open(os.devnull, os.O_WRONLY)
        os.dup2(quiet, 1)
        os.dup2(quiet, 2)
    cell, clock, given = cell_from(raw_cell), _Clock(cells), None
    record: dict[str, Any] = {"outcome": records.OUTSIDE, "why": "", "solver_seed": job.solver_seed}
    try:
        sources = importlib.import_module(sources_name)
        unit, known = _make_input(job, cell, sources, mode)
        given = records.input_of(job, unit.judged, known)
        record |= {"input_sha256": records.digest(given), "solving_sha256": records.digest(records.pack(unit.solving))}
        models = {name: sources.load(name) for name in cell.languages}
        solver, keys, seconds = importlib.import_module(cell.solver), {}, {}
        seen, back = disguise(unit.solving, job.seed)
        try:
            for name, model in models.items():
                before = clock.spent()
                keys[name] = clock.call(partial(solver.solve, seen, model, job.solver_seed, cell.settings))
                seconds[name] = clock.spent() - before
            keys = {name: restore(key, back) for name, key in json.loads(json.dumps(keys)).items()}
            record |= {"outcome": "done", "keys": keys, "signs": back, "output_sha256": records.digest(keys),
                       "seconds_by_language": seconds}
        except MemoryError:
            raise
        except Exception:                              # a solver may fail in any way; the run is then missing
            record |= {"outcome": "failed", "why": traceback.format_exc(limit=-3)}
        clock.all_over()
    except Exception:                                  # not the solver's fault: this run may be made again
        record |= {"outcome": records.OUTSIDE, "why": traceback.format_exc(limit=-3)}
    if record["outcome"] == records.OUTSIDE:
        given = None                                   # the run is made again, so its input stays off the disk
    _store(Path(folder) / PENDING / f"{job.id}.json", {"input": given, "run": record})


# --- The queue ---

def _run_queue(jobs: Sequence[Job], cell: Cell, folder: Path, sources: str, mode: str,
               guard: Callable[[], None], say: Callable[[str], None]) -> None:
    """Run the jobs that have not ended yet, in order, cell.threads at a time. Progress is a count, nothing more.

    When the guard fails, or the runner is stopped, everything pending is thrown away. This is the only place that
    decides about time: the judge reads the outcome that is stored here.
    """
    shutil.rmtree(folder / PENDING, ignore_errors=True)
    for name in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[name] = "1"                         # one run, one thread
    context = multiprocessing.get_context("spawn")
    waiting = [j for j in jobs if not records.ended(folder, j)]
    going: list[tuple[Job, Any, _Clock, float]] = []
    done, start = len(jobs) - len(waiting), time.monotonic()
    try:
        while waiting or going:
            while waiting and len(going) < cell.threads:
                guard()
                job, cells = waiting.pop(0), context.RawArray("d", _Clock.size(len(cell.languages)))
                process = context.Process(target=_work, daemon=True,
                                          args=(job, cell.as_dict(), str(folder), sources, mode, cells))
                process.start()
                going.append((job, process, _Clock(cells), time.monotonic()))
            time.sleep(POLL_S)
            for item in list(going):
                job, process, clock, begin = item
                alive, failure = process.is_alive(), None
                spent, waits = clock.spent(), clock.waits_to_end()
                if spent > cell.time_limit_s:
                    failure = "time-out", "over the time limit"
                elif alive and waits is not None and waits > EXIT_LIMIT_S:
                    failure = "time-out", "the process did not end after its solver had returned"
                elif alive and waits is None and time.monotonic() - begin - spent > OUTSIDE_LIMIT_S:
                    failure = records.OUTSIDE, "stuck outside the solver"
                elif alive:
                    continue
                process.kill()
                process.join()
                if not failure and process.exitcode != 0:
                    failure = records.OUTSIDE, f"the process ended with code {process.exitcode}"
                guard()
                _accept(folder, job, spent, failure)
                going.remove(item)
                done += 1
                say(f"{done} of {len(jobs)} runs ended, {(time.monotonic() - start) / 60:.1f} minutes")
    finally:
        for _, process, _, _ in going:
            process.kill()
            process.join()
        shutil.rmtree(folder / PENDING, ignore_errors=True)


def _accept(folder: Path, job: Job, spent: float, failure: tuple[str, str] | None) -> None:
    """Put the result of an ended run in its place, or the reason why it has none. Only the runner does this.

    spent is the time by which the runner decided, stored in full.
    """
    pending, at = folder / PENDING / f"{job.id}.json", folder / "runs" / f"{job.id}.json"
    left = {} if failure else records.record_of(pending)
    if left:
        if left["input"] is not None:
            _store(folder / "inputs" / at.name, left["input"])
        _store(at, {**left["run"], "seconds": spent})
    else:
        outcome, why = failure or (records.OUTSIDE, "the process left no result")
        _store(at, {"outcome": outcome, "why": why, "solver_seed": job.solver_seed, "seconds": spent})
    pending.unlink(missing_ok=True)


def _print(text: str) -> None:
    print(text, flush=True)


def _now() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def tune(cell_path: Path, root: Path, controls: int, negatives: int, first_seed: int = 1,
         sources: str = SOURCES, say: Callable[[str], None] = _print) -> tuple[Path, dict[str, Any]]:
    """Controls, and negatives of each family, on tuning seeds. Returns the run folder and the counts."""
    _sources(sources)
    cell = load_cell(cell_path)
    run = {"mode": "tune", "cell": cell.as_dict(), "controls": controls, "negatives": negatives,
           "first_seed": first_seed, "sources": sources, "started": _now()}
    jobs = records.jobs_of(run)
    folder = root / "results" / cell.route / f"tune-{run['started']}-{cell.name}-{secrets.token_hex(2)}"
    _store(folder / "run.json", run)
    _run_queue(jobs, cell, folder, sources, "tune", lambda: None, say)
    report = _judged(folder, run)
    _store(folder / "status.json", report)
    return folder, report


# --- Final runs ---

def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8")


def _need_committed(root: Path, files: Sequence[Path]) -> str:
    """The commit, when the tree is clean outside results/ and git knows the files."""
    state = _git(root, "status", "--porcelain", "--untracked-files=all", *NOT_RESULTS)
    if state.returncode or state.stdout.strip():
        raise RuntimeError(f"a final run needs a clean git tree:\n{state.stdout}{state.stderr}")
    for path in files:
        if not path.resolve().is_relative_to(root.resolve()) or \
                _git(root, "ls-files", "--error-unmatch", "--", str(path.resolve())).returncode:
            raise RuntimeError(f"a final run needs this file committed: {path.name}")
    return _git(root, "rev-parse", "HEAD").stdout.strip()


def _solver_file(cell: Cell) -> Path:
    spec = importlib.util.find_spec(cell.solver)
    if spec is None or spec.origin is None:
        raise RuntimeError(f"there is no solver module {cell.solver}")
    return Path(spec.origin)


def _guard(root: Path, run: dict[str, Any]) -> Callable[[], None]:
    """Stops a final run when the code is no longer the code of its commit.

    It looks at everything outside results/, and at the cell file and the folder of the solver wherever they lie.
    """
    commit, solver = run["commit"], _solver_file(cell_from(run["cell"])).resolve()
    own = [str((root / run["cell_path"]).resolve()), str(solver)]
    if solver.parent != root.resolve():
        own.append(str(solver.parent))

    def check() -> None:
        changed = _git(root, "diff", "--quiet", commit, *NOT_RESULTS).returncode or \
            _git(root, "diff", "--quiet", commit, "--", *own).returncode
        new = _git(root, "ls-files", "--others", "--exclude-standard", *NOT_RESULTS).stdout.strip() or \
            _git(root, "ls-files", "--others", "--exclude-standard", "--", *own).stdout.strip()
        if changed or new:
            raise RuntimeError(f"the code is not the code of commit {commit[:12]}; restore it, then resume")
    return check


def _verified(folder: Path, root: Path) -> dict[str, Any]:
    """run.json, when its cell is the cell file of the recorded commit, the log says the same, and its sources are
    known. The log does not hold the sources."""
    run: dict[str, Any] = records.read(folder / "run.json")
    _sources(run["sources"])
    shown = _git(root, "show", f"{run['commit']}:{run['cell_path']}")
    if shown.returncode:
        raise RuntimeError(f"the cell file is not in the recorded commit: {shown.stderr}")
    committed = records.digest(cell_from(json.loads(shown.stdout)).as_dict())
    if not committed == records.digest(run["cell"]) == run["cell_sha256"]:
        raise RuntimeError("the cell in run.json is not the committed cell file")
    if found := _against_log(folder, run):
        raise RuntimeError("run.json does not fit the log of final runs: " + "; ".join(found))
    return run


def _unchanged(folder: Path, root: Path, run: dict[str, Any]) -> None:
    """The run in memory is still the verified one on the disk, and the code is still the committed code."""
    if _verified(folder, root) != run:
        raise RuntimeError("run.json has changed since this run was read")
    _guard(root, run)()


def _log(folder: Path, entry: dict[str, Any]) -> None:
    """Add a line to the log of the route."""
    path = records.log_at(folder)
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps({"run": folder.name, **entry, "at": _now()})
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")


def finals(cell_paths: Sequence[Path], root: Path, sources: str = SOURCES,
           say: Callable[[str], None] = _print) -> list[tuple[Path, dict[str, Any]]]:
    """Start the final run of one cell, or of two cells that differ only in the solver and its settings.

    A pair shares one salt, so both solvers get the same inputs. Each cell has its own run folder and its own lines
    in the log, which keeps them also when they are stopped. No cell is judged before the last run of both.
    """
    _sources(sources)
    cells = [load_cell(p) for p in cell_paths]
    if len(cells) not in (1, 2):
        raise ValueError("a final run takes one cell, or a pair")
    if len(cells) == 2:
        check_pair(*cells)
    commit = _need_committed(root, [*cell_paths, *(_solver_file(c) for c in cells)])
    salt, started = secrets.token_hex(16), _now()
    folders = [root / "results" / c.route / f"{started}-{c.name}-{salt[:4]}" for c in cells]
    for folder, cell, path in zip(folders, cells, cell_paths, strict=True):
        about = {"commit": commit, "salt": salt, "cell_sha256": records.digest(cell.as_dict()),
                 "pair": [f.name for f in folders if f != folder]}
        _log(folder, {"event": "started", "cell": cell.name, **about})
        _store(folder / "run.json", {"mode": "final", "run": folder.name, "cell": cell.as_dict(), **about,
                                     "cell_path": path.resolve().relative_to(root.resolve()).as_posix(),
                                     "sources": sources, "started": started})
    return _close({folder: _go_on(folder, root, say) for folder in folders}, root, say)


def final(cell_path: Path, root: Path, sources: str = SOURCES,
          say: Callable[[str], None] = _print) -> tuple[Path, dict[str, Any]]:
    """Start the final run of one cell."""
    return finals([cell_path], root, sources, say)[0]


def resume(folder: Path, root: Path, say: Callable[[str], None] = _print) -> list[tuple[Path, dict[str, Any]]]:
    """Go on with a stopped final run: same salt, same seeds, only the runs that have not ended.

    A run that failed outside the solver is made again. A time-out or a failed solver is not. For a cell of a pair,
    both are judged when the partner has ended too.
    """
    if records.read(folder / "run.json")["mode"] != "final":
        raise ValueError("only a final run can go on")
    if _published(folder):
        raise ValueError("this run has its status already; use recheck")
    _log(folder, {"event": "resumed"})
    return _close({folder: _go_on(folder, root, say)}, root, say)


def _go_on(folder: Path, root: Path, say: Callable[[str], None]) -> dict[str, Any]:
    """Make the runs that are not there yet, and return the verified run.json by which they were made.

    A failed guard leaves only runs that were accepted before it.
    """
    run = _verified(folder, root)
    guard = _guard(root, run)
    guard()
    _run_queue(records.jobs_of(run), cell_from(run["cell"]), folder, run["sources"], "final", guard, say)
    guard()
    return run


def _judged(folder: Path, run: dict[str, Any]) -> dict[str, Any]:
    return records.judge_folder(folder, run, _sources(run["sources"]).load)


def _published(folder: Path) -> bool:
    """The status is stored, and the log has it too."""
    return (folder / "status.json").is_file() and bool(records.events(folder, "finished"))


def _summary(report: dict[str, Any]) -> dict[str, Any]:
    """What the log says about a judged cell."""
    return {"status": report["status"], "status_rule": report["status_rule"],
            "by_rule": {name: x["status"] for name, x in records.by_version(report).items()}}


def _close(worked: dict[Path, dict[str, Any]], root: Path,
           say: Callable[[str], None]) -> list[tuple[Path, dict[str, Any]]]:
    """Log that the cells are complete, and only then judge them and store their status.

    worked holds the cells that were just worked on, each with the run.json that was verified before its first run.
    A cell of a pair is judged only when all runs of its partner have ended too. Then both are judged. Until then
    nothing about the manuscript is worked out. Each cell is judged by the run in memory, and that run is compared
    with the disk, the commit and the log before the judgment and again before the status is stored.
    """
    group: dict[Path, dict[str, Any] | None] = dict(worked)
    for folder, mine in worked.items():
        for partner in [folder.resolve().parent / name for name in mine["pair"]]:
            if partner not in [g.resolve() for g in group]:
                at = partner / "run.json"
                group[partner] = records.read(at) if at.is_file() else None
    waits = [f for f, run in group.items() if run is None or not records.finished(f, run)]
    for folder in worked:
        if folder in waits:
            _log(folder, {"event": "stopped", "why": "runs failed outside the solver"})
            say("some runs failed outside the solver; use --resume to make them again")
        elif waits:
            say(f"waiting for {', '.join(f.name for f in waits)}: use --resume with it, and both cells are judged")
    if waits:
        return [(f, _judged(f, run)) for f, run in worked.items()]
    out = []
    for folder, run in group.items():
        if run is None or _published(folder):          # a partner that was judged before the runner was stopped
            continue
        _unchanged(folder, root, run)
        if not records.complete(folder):
            _log(folder, {"event": "complete"})
        report = _judged(folder, run)
        _unchanged(folder, root, run)
        _store(folder / "status.json", report)
        if not records.events(folder, "finished"):
            _log(folder, {"event": "finished", **_summary(report)})
        out.append((folder, report))
    return out


def _remade(folder: Path, run: dict[str, Any], sources: Any) -> list[str]:
    """Make every text again from its seed and compare it with the hashes of its run. Nothing is decoded here."""
    cell, out = cell_from(run["cell"]), []
    for job in records.jobs_of(run):
        got = records.record_of(folder / "runs" / f"{job.id}.json")
        if got.get("outcome") not in ("done", "failed"):
            continue
        unit, known = _make_input(job, cell, sources, run["mode"])
        if records.digest(records.pack(unit.solving)) != got.get("solving_sha256"):
            out.append(f"{job.id}: the solving part made from the seed has another hash")
        if records.digest(records.input_of(job, unit.judged, known)) != got.get("input_sha256"):
            out.append(f"{job.id}: the input made from the seed has another hash")
    return out


def _against_log(folder: Path, run: dict[str, Any]) -> list[str]:
    """Salt, commit, cell and partner of a final run against its "started" line in the log of final runs."""
    lines = records.events(folder, "started")
    if len(lines) != 1:
        return [f"final_runs.jsonl has {len(lines)} started lines for this run, and not one"]
    here = {"salt": run["salt"], "commit": run["commit"], "cell_sha256": records.digest(run["cell"]),
            "pair": run["pair"]}
    return [f"{k}: {lines[0][k]!r} in final_runs.jsonl, {v!r} in the run" for k, v in here.items() if lines[0][k] != v]


def _against_finish(folder: Path, report: dict[str, Any], stored: bool) -> list[str]:
    """The status of each rule, computed again, against the "finished" line in the log of final runs."""
    lines = records.events(folder, "finished")
    if len(lines) != stored:
        return [f"final_runs.jsonl has {len(lines)} finished lines for this run, and not {int(stored)}"]
    if not lines:
        return []
    line = lines[0]
    by_rule = {name: x["status"] for name, x in records.by_version(report).items()}
    version = report.get("status_rule", "2.1")
    if not isinstance(version, str) or version not in by_rule:
        return [f"unknown status_rule: {version!r}"]
    expected = {"status_rule": version, "status": by_rule[version], "by_rule": by_rule}
    actual = {"status_rule": line.get("status_rule", "2.1"), "status": line.get("status"),
              "by_rule": line.get("by_rule")}
    return records.differences(actual, expected, "finished line in final_runs.jsonl")


def recheck(folder: Path) -> tuple[dict[str, Any], list[str]]:
    """The report computed again from the stored files, and every difference: from the stored report, from the texts
    made again from their seeds, and from both lines of the log of final runs."""
    run, at = records.read(folder / "run.json"), folder / "status.json"
    report, stored = _judged(folder, run), at.is_file()
    for_log = report
    if stored:
        saved = records.read(at)
        found = records.report_differences(saved, json.loads(json.dumps(report)))
        if isinstance(saved, dict) and "status_rule" not in saved:
            for_log = report | {"status_rule": "2.1"}
    elif run["mode"] == "final" and records.complete(folder):
        found = ["the run is complete, but its status was not stored; use --resume"]
    else:
        found = ["there is no stored status: the run is not finished, and no manuscript text is judged"]
    found += _remade(folder, run, _sources(run["sources"]))
    if run["mode"] == "final":
        found += _against_log(folder, run) + _against_finish(folder, for_log, stored)
    return report, found


def render(report: dict[str, Any]) -> str:
    return records.render(report)
