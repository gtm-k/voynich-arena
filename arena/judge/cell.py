"""A cell file, the runs that a cell needs, and their seeds (section 4 of the scoring contract)."""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

from arena.judge.status import CONTROL, LAYOUTS, MANUSCRIPT, NEGATIVES, PER_LAYOUT

LAST_TUNING_SEED = 999
SEEDS = 2**32                # final seeds lie from 1000 up to this, so that no generator has to refuse one
NAME = re.compile(r"[a-z0-9][a-z0-9-]*")


@dataclass(frozen=True)
class Cell:
    """Cipher family, language and error, with the frozen solver. The JSON file has exactly these fields."""
    name: str
    route: str                         # results go to results/<route>/<run id>
    family: str
    language: str
    error: float
    languages: tuple[str, ...]         # searched, in this order; a tie goes to the first
    solver: str                        # a module with a function solve(lines, model, seed, settings)
    settings: dict[str, Any]
    threads: int                       # runs at the same time, each in its own process
    time_limit_s: float                # for the solver calls of one run, all its languages together
    uses_model: bool                   # the solver calls a model or an agent, so its runs need an audit

    def as_dict(self) -> dict[str, Any]:
        return {**asdict(self), "languages": list(self.languages)}


def cell_from(raw: Any) -> Cell:
    """A checked cell. Raises ValueError with the reason."""
    fields = set(Cell.__dataclass_fields__)
    if not isinstance(raw, dict) or set(raw) != fields:
        raise ValueError(f"a cell has exactly the fields {sorted(fields)}")
    texts = [raw[x] for x in ("name", "route", "family", "language", "solver")]
    if not isinstance(raw["languages"], list) or not all(isinstance(x, str) and x for x in texts + raw["languages"]):
        raise ValueError("name, route, family, language and solver are texts, and languages is a list of texts")
    if not isinstance(raw["uses_model"], bool):
        raise ValueError("uses_model is true or false")
    numbers = [raw["error"], raw["time_limit_s"], raw["threads"]]
    if any(isinstance(x, bool) or not isinstance(x, int | float) for x in numbers) or \
            not isinstance(raw["threads"], int) or not all(-1e9 < x < 1e9 and math.isfinite(x) for x in numbers):
        raise ValueError("error, time_limit_s and threads are finite numbers, and threads is a whole one")
    error = float(raw["error"]) + 0.0                  # -0.0 becomes 0.0: the generators would seed them differently
    cell = Cell(**{**raw, "languages": tuple(raw["languages"]), "error": error})
    if not all(NAME.fullmatch(x) for x in (cell.name, cell.route)):
        raise ValueError("name and route hold small letters, digits and hyphens only")
    if len(cell.languages) < 2 or len(set(cell.languages)) != len(cell.languages):
        raise ValueError("a cell searches at least two different languages")
    if cell.language not in cell.languages:
        raise ValueError("the language of the controls must be one of the languages searched")
    if not 0 <= cell.error <= 1 or not 1 <= cell.threads <= 24 or not cell.time_limit_s > 0:
        raise ValueError("error is 0 to 1, threads 1 to 24, and time_limit_s more than 0")
    if not isinstance(cell.settings, dict):
        raise ValueError("settings is a JSON object")
    return cell


def load_cell(path: Path) -> Cell:
    return cell_from(json.loads(path.read_text(encoding="utf-8")))


def check_pair(a: Cell, b: Cell) -> None:
    """Two cells may share their inputs when they differ in the solver and its settings alone."""
    same = {x: getattr(b, x) for x in ("name", "solver", "settings", "uses_model")}
    if a.name == b.name or replace(a, **same) != b:
        raise ValueError("the two cells of a pair have different names, and differ only in solver and settings")


@dataclass(frozen=True)
class Job:
    """One solver run. group is control, manuscript, or a negative family."""
    group: str
    layout: str
    number: int
    seed: int                          # for the input
    solver_seed: int
    id: str = ""                       # the place in the queue; it says nothing about the group

    @property
    def label(self) -> str:
        return f"{self.group}-{self.layout}-{self.number:03d}"


def _queue(jobs: list[Job], salt: str) -> list[Job]:
    """The jobs in a shuffled order that follows from the salt, with their neutral names."""
    order = sorted(jobs, key=lambda j: hashlib.sha256(f"{salt}:order:{j.label}".encode()).digest())
    return [replace(j, id=f"r{i:03d}") for i, j in enumerate(order)]


def derive(salt: str, role: str, family: str, number: int) -> int:
    """A seed of a final run: SHA-256 of salt, role, family and number. Never a tuning seed."""
    digest = hashlib.sha256(f"{salt}:{role}:{family}:{number}".encode()).digest()
    return LAST_TUNING_SEED + 1 + int.from_bytes(digest[:8], "big") % (SEEDS - LAST_TUNING_SEED - 1)


def final_jobs(cell: Cell, salt: str) -> list[Job]:
    """The 102 runs of a cell in one shuffled order that follows from the salt."""
    out = []
    for group in (CONTROL, *NEGATIVES, MANUSCRIPT):
        role = group if group in (CONTROL, MANUSCRIPT) else "negative"
        family = {CONTROL: cell.family, MANUSCRIPT: "-"}.get(group, group)
        per_layout = 1 if group == MANUSCRIPT else PER_LAYOUT
        for i in range(per_layout * len(LAYOUTS)):
            out.append(Job(group, LAYOUTS[i // per_layout], i, derive(salt, role, family, i),
                           derive(salt, f"solver-{role}", family, i)))
    return _queue(out, salt)


def tuning_jobs(controls: int, negatives: int, first_seed: int) -> list[Job]:
    """Controls, and negatives of each family, on tuning seeds. There is no way to ask for a manuscript text."""
    last = first_seed + max(controls, negatives) - 1
    if min(controls, negatives) < 0 or controls + negatives == 0 or first_seed < 1 or last > LAST_TUNING_SEED:
        raise ValueError(f"tuning uses seeds 1 to {LAST_TUNING_SEED} only, and at least one run")
    counts = {CONTROL: controls, **dict.fromkeys(NEGATIVES, negatives)}
    jobs = [Job(g, LAYOUTS[i % 2], i, first_seed + i, first_seed + i) for g, n in counts.items() for i in range(n)]
    return _queue(jobs, f"tuning:{first_seed}")
