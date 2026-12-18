"""Calls of Astra with images, each from its own new input folder, and the record of what each call was for."""
from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from arena.models import Outcome, check_reply, codex_call, usable

MODEL, EFFORT = "gpt-6.3-astra", "ultra"
AT_ONCE = 6
# The owner's launcher. The first "codex" on the path can be an older version that does not know the model.
LAUNCHER = Path.home() / "bin/codex.cmd"


@dataclass
class Job:
    run_id: str
    role: str
    prompt: str
    schema: dict[str, Any]
    fill: Callable[[Path], list[str]]           # writes the inputs into an empty folder, returns the image names
    about: dict[str, Any] = field(default_factory=dict)     # stays outside the input folder


def run_job(job: Job, out: Path, inputs: Path) -> Outcome:
    folder = inputs / job.run_id
    folder.mkdir(parents=True)                  # an old folder is an error: each call gets a fresh one
    images = job.fill(folder)
    return codex_call(job.run_id, job.role, folder, job.prompt, job.schema, out, images=images, model=MODEL,
                      effort=EFFORT, command=[str(LAUNCHER)] if LAUNCHER.exists() else None)


def run_jobs(jobs: Sequence[Job], out: Path, inputs: Path) -> dict[str, Outcome]:
    """At most six calls at once. One line is printed at each end, so that a stall is visible."""
    def one(job: Job) -> tuple[str, Outcome]:
        o = run_job(job, out, inputs)
        print(json.dumps({"run": job.run_id, "outcome": o.record.outcome, "start": o.record.start,
                          "end": o.record.end, "faults": o.record.faults[:3]}), flush=True)
        return job.run_id, o
    with ThreadPoolExecutor(AT_ONCE) as pool:
        return dict(pool.map(one, jobs))


def stored_row(out: Path, run_id: str) -> dict[str, Any] | None:
    """The line of calls.jsonl of a finished call that may be used."""
    log = out / "calls.jsonl"
    for line in log.read_text(encoding="utf-8").splitlines() if log.exists() else []:
        row: dict[str, Any] = json.loads(line)
        if row["run_id"] == run_id and usable(row):
            return row
    return None


def stored_reply(out: Path, run_id: str) -> dict[str, Any] | None:
    """The reply of a finished call, read by the parser that accepted it."""
    if (row := stored_row(out, run_id)) is None:
        return None
    data, faults = check_reply((out / row["reply"]).read_text(encoding="utf-8"), {})
    if data is None:
        raise ValueError(f"{run_id}: the stored reply cannot be read: {faults}")
    return data
