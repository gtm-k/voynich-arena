"""The status table of section 4 of the scoring contract, and its report.

This module only counts. It gets one Result for each required run and true-key decode.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from scipy.stats import beta  # type: ignore[import-untyped]

LAYOUTS = ("A", "B")
PER_LAYOUT = 10
DRAWS = PER_LAYOUT * len(LAYOUTS)
NEGATIVES = ("twin", "markov", "copying", "scrambled")
CONTROL, TRUE_KEY, MANUSCRIPT = "control", "true_key", "manuscript"
OUTCOMES = ("valid", "invalid", "missing", "unaudited")
ENOUGH = 10                  # controls read, and true-key decodes accepted
MAX_FALSE_ALARMS = 1

RULE_BLIND = ("D accepted fewer than 10 of 20 true-key decodes. This result does not establish the cause or the "
              "solver's capability.")
NO_WEIGHT = "The manuscript result carries no weight."
ABSENCE = "The absence of a detection carries no weight."
CONFIRM = "It needs the confirmation protocol. It is not a reading of the manuscript."
NOTES = (
    "With 20 draws, a solver with a true false-alarm rate of 10% still passes one family with probability 0.39.",
    "False alarms say nothing about text of a kind that no negative family imitates.",
    "Intervals are conditional on the corpus. When its texts are shorter than 20 separate draws, the plaintext "
    "starts of the controls may overlap.",
)


@dataclass(frozen=True)
class Result:
    """One required run or true-key decode."""
    group: str               # control, true_key, manuscript, or a negative family
    layout: str
    number: int
    outcome: str             # valid, invalid, missing or unaudited
    d: bool | None = None
    read: bool | None = None                 # controls only
    language: str = "none"
    over: float | None = None                # F - T
    margin: float | None = None
    why: str = ""                            # the reason when the outcome is not "valid"


def interval(hits: int, draws: int) -> tuple[float, float]:
    """The 95% Clopper-Pearson interval."""
    low = 0.0 if hits == 0 else float(beta.ppf(0.025, hits, draws - hits + 1))
    high = 1.0 if hits == draws else float(beta.ppf(0.975, hits + 1, draws - hits))
    return low, high


def decide(complete: bool, false_alarms: Mapping[str, int], read: int, accepted: int, detected: bool) -> str:
    """The table, in its order; the first match wins."""
    if not complete:
        return "incomplete"
    if any(n > MAX_FALSE_ALARMS for n in false_alarms.values()):
        return "unspecific"
    if detected:
        return "candidate" if read >= ENOUGH and accepted >= ENOUGH else "lead"
    if accepted < ENOUGH:
        return "rule blind"
    return "solver blind" if read < ENOUGH else "not detected"


def _hit(r: Result) -> bool:
    return bool(r.read if r.group == CONTROL else r.d)


def _group(results: Sequence[Result], group: str) -> dict[str, Any]:
    """Counts of a group. No count of hits, no rate and no interval without all its valid results."""
    per_layout = 1 if group == MANUSCRIPT else PER_LAYOUT
    count = dict.fromkeys(OUTCOMES, 0)
    for layout in LAYOUTS:
        here = [r for r in results if r.group == group and r.layout == layout]
        if len(here) > per_layout or len({r.number for r in here}) != len(here):
            raise ValueError(f"{group}, layout {layout}: too many results, or one given twice")
        for r in here:
            count[r.outcome] += 1
        count["missing"] += per_layout - len(here)
    out: dict[str, Any] = {"required": per_layout * len(LAYOUTS), **count}
    if group != MANUSCRIPT:
        whole = count["valid"] == DRAWS
        hits = sum(_hit(r) for r in results if r.group == group) if whole else None
        out["hits"] = hits
        out["interval"] = None if hits is None else [round(x, 4) for x in interval(hits, DRAWS)]
    return out


def _text(status: str, groups: Mapping[str, Any], language: str) -> list[str]:
    read, accepted = groups[CONTROL]["hits"], groups[TRUE_KEY]["hits"]
    both = f"Controls read: {read} of {DRAWS}. True-key decodes accepted: {accepted} of {DRAWS}."
    if status == "incomplete":
        short = [f"{g}: {c['valid']} of {c['required']} valid" for g, c in groups.items() if c["valid"] < c["required"]]
        return ["incomplete. " + "; ".join(short) + ".", NO_WEIGHT]
    if status == "unspecific":
        loud = [f"{g}: {groups[g]['hits']} of {DRAWS}" for g in NEGATIVES if groups[g]["hits"] > MAX_FALSE_ALARMS]
        return ["unspecific. False alarms: " + "; ".join(loud) + ".", NO_WEIGHT]
    if status == "candidate":
        return ["candidate. D is true on a manuscript text.", both, CONFIRM]
    if status == "lead":
        low = [name for name, n in (("controls read", read), ("true-key decodes accepted", accepted)) if n < ENOUGH]
        return [f"lead. D is true on a manuscript text. Too low, under {ENOUGH} of {DRAWS}: {' and '.join(low)}.",
                both, CONFIRM]
    if status == "rule blind":
        return [f"rule blind. {RULE_BLIND}", both, ABSENCE]
    if status == "solver blind":
        return [f"solver blind. Fewer than {ENOUGH} of {DRAWS} controls were read.", both, ABSENCE]
    kind = " The language model is of unabbreviated Latin." if language == "latin" else ""
    return [f"not detected; this solver reads {read} of {DRAWS} such ciphers.{kind}", both]


def report(results: Sequence[Result], cell: Mapping[str, Any], start_number: int) -> dict[str, Any]:
    """Status, counts and sentences of one cell, as plain JSON values."""
    names = (CONTROL, TRUE_KEY, *NEGATIVES, MANUSCRIPT)
    if strange := {r.group for r in results} - set(names):
        raise ValueError(f"unknown group: {sorted(strange)}")
    groups = {g: _group(results, g) for g in names}
    complete = all(g["valid"] == g["required"] for g in groups.values())
    found = [r for r in results if r.group == MANUSCRIPT]
    status = decide(complete, {g: groups[g]["hits"] or 0 for g in NEGATIVES}, groups[CONTROL]["hits"] or 0,
                    groups[TRUE_KEY]["hits"] or 0, any(r.d for r in found))
    return {
        "status": status,
        "text": _text(status, groups, str(cell["language"])),
        "cell": dict(cell),
        "groups": groups,
        "manuscript": {r.layout: {"outcome": r.outcome, "d": r.d, "language": r.language, "over": r.over,
                                  "margin": r.margin, "why": r.why} for r in sorted(found, key=lambda r: r.layout)},
        "misses_with_d": [f"{r.layout} {r.number}: {r.language}" for r in results
                          if r.group == CONTROL and r.d and not r.read],
        "not_valid": [f"{r.group} {r.layout} {r.number}: {r.outcome}, {r.why}" for r in results
                      if r.outcome != "valid"],
        "notes": [*NOTES, f"Start number in this route's log: {start_number}."],
    }


def _number(x: float | None) -> str:
    return "none" if x is None else f"{x:+.3f}"


def render(rep: Mapping[str, Any]) -> str:
    """The report as text. It opens with the status."""
    cell = rep["cell"]
    out = [*rep["text"], "",
           f"Cell: {cell['family']}, {cell['language']}, copying error {cell['error']}, solver {cell['solver']}"]
    names = {CONTROL: "controls read", TRUE_KEY: "true key accepted", MANUSCRIPT: "manuscript texts"}
    for g, c in rep["groups"].items():
        line = f"  {names.get(g, 'false alarms, ' + g):26} valid {c['valid']}, invalid {c['invalid']}, " \
               f"missing {c['missing']}, unaudited {c['unaudited']}"
        if c.get("hits") is not None:
            line += f"; {c['hits']} of {c['required']}, 95% interval {c['interval'][0]:.2f} to {c['interval'][1]:.2f}"
        out.append(line)
    for layout, m in rep["manuscript"].items():
        d = {True: "true", False: "false", None: m["outcome"]}[m["d"]]
        out.append(f"  text {layout}: D {d}, L* {m['language']}, F - T {_number(m['over'])}, "
                   f"margin {_number(m['margin'])}")
    if rep["misses_with_d"]:
        out.append("  D true on a control that was not read: " + "; ".join(rep["misses_with_d"]))
    out += [f"  not valid: {x}" for x in rep["not_valid"]]
    return "\n".join([*out, "", *rep["notes"]])
