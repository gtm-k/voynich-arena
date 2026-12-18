"""Generate the second look from the recorded replies, line counts and informed judgments."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from arena.core.files import write_text
from arena.judge import records

Line = tuple[str, int]
Counts = dict[Line, tuple[int, int, str]]
Totals = dict[str, dict[str, int]]
LABELS = {"A": "Astra", "Z": "ZL", "N": "neither", "split": "observers differ"}
SHARED_ERRORS = "Two sessions of one model can share errors and may know the pages."

# These records arrived after closure. Hash the UTF-8 text with LF endings as Git stores it.
INSTRUCTIONS = {
    "brief.txt": "6110359fce0edff15aca08322817415e59314e9a2cd7e12e187e1f9debd9c575",
    "pages.json": "2984b277f2e3e4940ab569842e71ca8815dd31a00dab84086a7689cd17e8855a",
    "tasks.txt": "12db4ef7163fa5ab6b6d531c8e35e53f060eea8c0c424874612c017d23e4a746",
    "README.md": "d896c3f3bab487f32e7bfbb26d2b40445a34fd71b37d341a5c4a2824db741e79",
}


def _instructions(folder: Path, data: dict[str, Any]) -> None:
    for name, digest in INSTRUCTIONS.items():
        path = folder / name
        if path.is_symlink() or hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != digest:
            raise ValueError(f"second-look/{name} differs from the supplied record")
    tasks = (folder / "tasks.txt").read_text(encoding="utf-8").splitlines()
    if tasks != [t["task"] for t in data["tasks"]] or records.read(folder / "pages.json") != data["pages"]:
        raise ValueError("second-look.json disagrees with the supplied task order or page map")


def differences(path: Path) -> Counts:
    """Keep the page and line number, both counts and the informed judgment."""
    counts: Counts = {}
    for row in path.read_text(encoding="utf-8").splitlines():
        if not row.startswith("|") or row.startswith(("| Page |", "|---")):
            continue
        page, line, astra, zl, reason, vote = (s.strip() for s in row.strip("|").split("|"))
        at = page, int(line)
        if at in counts or not reason or vote not in ("Astra", "ZL", "open"):
            raise ValueError(f"invalid differences.md row for {at}")
        counts[at] = int(astra), int(zl), vote
    return counts


def _answers(folder: Path) -> dict[Line, int]:
    """Astra's count on each comparable original line, including lines with no marks."""
    pages = records.read(folder / "reader.json")["pages"]
    answers = records.read(folder / "reader.lock.json")["answers"]
    out = {}
    for key, page in pages.items():
        if page["copy"] or answers[key]["unclear"]:
            continue
        marks = Counter(x["line"] for x in answers[key]["marks"])
        for i in range(1, page["lines"] + 1):
            if i not in answers[key]["skip"]:
                out[page["page"], i] = marks[i]
    return out


@dataclass(frozen=True)
class Reply:
    count: int
    sure: bool

    def __str__(self) -> str:
        return str(self.count) + ("" if self.sure else " ?")


@dataclass(frozen=True)
class Reading:
    at: Line
    astra: int
    zl: int
    vote: str
    first: Reply
    second: Reply

    def matches(self, reply: Reply) -> str:
        return "A" if reply.count == self.astra else "Z" if reply.count == self.zl else "N"

    @property
    def joint(self) -> str:
        return self.matches(self.first) if self.first.count == self.second.count else "split"

    def row(self) -> str:
        page, line = self.at
        if self.astra == self.zl:
            return f"| {page} | {line} | {self.astra} | {self.first} | {self.second} |"
        return (f"| {page} | {line} | {self.astra} | {self.zl} | {self.first} | {self.second} | "
                f"{LABELS[self.joint]} | {self.vote} |")


def _totals(disputed: list[Reading], other: list[Reading]) -> Totals:
    def tally(values: list[str], groups: tuple[str, ...]) -> dict[str, int]:
        counts = Counter(values)
        return {k: counts[k] for k in groups}

    groups = ("A", "Z", "N")
    return {
        "differ": tally([r.joint for r in disputed], (*groups, "split")),
        "observer1": tally([r.matches(r.first) for r in disputed], groups),
        "observer2": tally([r.matches(r.second) for r in disputed], groups),
        "agree": {
            "n": len(other),
            "o1": sum(r.first.count == r.astra for r in other),
            "o2": sum(r.second.count == r.astra for r in other),
            "both": sum(r.first.count == r.second.count == r.astra for r in other),
        },
    }


@dataclass(frozen=True)
class Inspection:
    disputed: list[Reading]
    other: list[Reading]
    totals: Totals
    made: date

    def brief(self) -> str:
        pages = len({r.at[0] for r in self.disputed})
        return (
            f"Two Claude Fable 5.2 sessions received {pages} photographs under neutral names, with the same "
            f"numbered guides as Astra, and a shuffled list of {len(self.disputed) + len(self.other)} lines. "
            "The brief asked them to count drawings that cross the band of small signs with writing on both sides. "
            "It told them to ignore holes. The brief gave no counts, transcription, manuscript name or purpose. "
            "Their calls are outside the call log and the access audit of Route V. The orchestrator copied the "
            "counts and certainty flags by hand. The record omits the positions and notes from their replies."
        )

    def result(self) -> str:
        both, agree = self.totals["differ"], self.totals["agree"]
        unsure = Counter(r.joint for r in self.disputed if not (r.first.sure and r.second.sure))
        sentences = []
        if self.disputed:
            sentences.append(
                f"Under the same counting rule, both observers gave Astra's count on {both['A']} of the "
                f"{_lines(len(self.disputed))}. Both gave the ZL count on {_lines(both['Z'])} and another "
                f"count on {_lines(both['N'])}. They differed on {_lines(both['split'])}."
            )
        labels = {"A": "Astra's count", "Z": "the ZL count", "N": "another shared count"}
        rates = [f"{unsure[k]} of {both[k]} for {label}" for k, label in labels.items() if both[k]]
        if rates:
            sentences.append(f"The number of lines with at least one unsure reply was {_list(rates)}.")
        if agree["n"]:
            sentences.append(
                f"Where Astra and ZL agreed, observer 1 matched their count on {agree['o1']} of {agree['n']} "
                f"lines and observer 2 on {agree['o2']} of {agree['n']}."
            )
        return " ".join(sentences)

    def disagreements(self) -> str:
        joint, one, neither = [], [], []
        for r in self.disputed:
            if r.vote == "open" or LABELS[r.joint] == r.vote:
                continue
            where = f"{r.at[0]} line {r.at[1]}"
            if r.joint != "split":
                joint.append(where)
            else:
                count = r.astra if r.vote == "Astra" else r.zl
                if count in (r.first.count, r.second.count):
                    one.append(where)
                else:
                    neither.append(where)
        sentences = []
        if joint:
            sentences.append(
                f"Both observers agreed with each other and differed from Astra's informed judgment on {_list(joint)}."
            )
        if one:
            sentences.append(f"Where the observers split, one matched Astra's informed judgment on {_list(one)}.")
        if neither:
            sentences.append(f"The observers split and neither matched Astra's informed judgment on {_list(neither)}.")
        return " ".join(sentences)

    def alignment(self) -> str:
        rows = [r for r in self.disputed if r.at[0] == "f42v"]
        if not rows:
            return ""
        opened = sum(r.vote == "open" for r in rows)
        return (
            "On f42v the guides and ZL may refer to different rows. "
            f"Astra left {opened} of {len(rows)} disputed lines open."
        )


def _lines(n: int) -> str:
    return f"{n} line" if n == 1 else f"{n} lines"


def _list(items: list[str]) -> str:
    return ", ".join(items[:-1]) + " and " + items[-1] if len(items) > 1 else "".join(items)


def _unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"repeated field {key!r} in second-look.json")
        fields[key] = value
    return fields


def second_look(folder: Path, counts: Counts) -> Inspection:
    """Join all replies to the frozen lines and check the published summary."""
    data = json.loads((folder / "second-look.json").read_text(encoding="utf-8"), object_pairs_hook=_unique_fields)
    _instructions(folder / "second-look", data)
    pages = data["pages"]
    if Counter(pages.values()) != Counter({page for page, _ in counts}):
        raise ValueError("second-look.json has a different set of pages")
    answers = _answers(folder)
    seen: set[Line] = set()
    disputed: list[Reading] = []
    other: list[Reading] = []
    for task in data["tasks"]:
        name = re.fullmatch(r"(page[0-9]+) line ([1-9][0-9]*)", task["task"])
        if not name or name[1] not in pages:
            raise ValueError("unknown second-look.json task")
        at = pages[name[1]], int(name[2])
        if at in seen or at not in answers:
            raise ValueError(f"duplicate or unavailable second-look.json line {at}")
        seen.add(at)
        a = answers[at]
        original, z, vote = counts.get(at, (a, a, ""))
        if original != a or (at in counts and a == z):
            raise ValueError(f"differences.md has the wrong counts for {at}")
        replies = [Reply(**task[key]) for key in ("observer1", "observer2")]
        for reply in replies:
            if type(reply.count) is not int or reply.count < 0 or type(reply.sure) is not bool:
                raise ValueError(f"invalid observer reply on {at}")
        reading = Reading(at, a, z, vote, *replies)
        (disputed if at in counts else other).append(reading)
    if not counts.keys() <= seen or Counter(r.at[0] for r in other) != Counter(dict.fromkeys(pages.values(), 2)):
        raise ValueError("second-look.json needs every difference and two other lines per page")
    totals = _totals(disputed, other)
    if records.digest(totals) != records.digest(data["summary"]):
        raise ValueError("second-look.json summary differs from the observer counts")
    return Inspection(disputed, other, totals, date.fromisoformat(data["made"]))


def _disputed_table(look: Inspection) -> str:
    both = look.totals["differ"]
    first, second = look.totals["observer1"], look.totals["observer2"]
    n = len(look.disputed)
    return f"""\
| Lines | Both gave Astra's count | Both gave the ZL count | Both gave another count | The observers differ |
|---|---:|---:|---:|---:|
| The {n} lines that differ | {both['A']} | {both['Z']} | {both['N']} | {both['split']} |

Observer 1 gave Astra's count on {_lines(first['A'])}, the ZL count on {first['Z']} and another count on {first['N']}.
Observer 2 gave {second['A']}, {second['Z']} and {second['N']}, respectively.

{look.disagreements()}

A question mark means the observer was unsure. The last column gives Astra's judgment after seeing the
photographs, guides, counts and transcription together.

| Page | Line | Astra | ZL | Observer 1 | Observer 2 | Agrees with | Astra's informed look |
|---|---:|---:|---:|---:|---:|---|---|
{chr(10).join(r.row() for r in look.disputed)}"""


def markdown(look: Inspection) -> str:
    alignment = look.alignment()
    return f"""# A second look at the {_lines(len(look.disputed))} where Astra and ZL differ

**After the result, {look.made}. This changes no score.** The [record at closure](findings.md)
predates this look at [the differences](differences.md).

## What the observers got

{look.brief()}

See the [brief](second-look/brief.txt), [task list](second-look/tasks.txt), [page map](second-look/pages.json)
and [limits of the record](second-look/README.md). The observers did not receive the map.
The account of what they saw rests on the brief and the orchestrator's description.

## Result

{look.result()}

{_disputed_table(look)}

## Limits

- {SHARED_ERRORS}
- The [informed inspection](differences.md) records a hole on f99v. ZL can mark damage as a break.
{f"- {alignment}" if alignment else ""}

## The {len(look.other)} other lines

| Page | Line | Astra and ZL | Observer 1 | Observer 2 |
|---|---:|---:|---:|---:|
{chr(10).join(r.row() for r in look.other)}

Run `python -m arena.report.observers` from the repository root to rebuild this page from
[the recorded replies](second-look.json) and the line counts.
"""


if __name__ == "__main__":
    folder = Path("results/v")
    inspection = second_look(folder, differences(folder / "differences.md"))
    write_text(folder / "second-look.md", markdown(inspection))
