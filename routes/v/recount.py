"""Recount frozen layout answers against paragraph lines in the two open IVTFF files."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from arena.core.ivtff import read_pages
from arena.core.sheets import read_rows

Row = dict[str, Any]
TEXTS = {"ZL": "ZL3b-n.txt", "IT": "IT2a-n.txt"}


def lines(root: Path, source: str) -> dict[str, list[str]]:
    names = {
        (r.page if source == "ZL" else r.it2a): r.page for r in read_rows(root / "data/sheets.csv") if r.use == "open"
    }
    return {
        names[p.name]: [line.raw for line in p.lines if line.kind.startswith("P") and line.words(comma="join")]
        for p in read_pages(root / "data/open/text" / TEXTS[source])
        if p.name in names
    }


def matches(first: list[Row], second: list[Row]) -> int:
    """Consume each pair of edges at most once, within 15 thousandths on the same line."""
    remaining = list(second)
    for a in first:
        for b in remaining:
            if a["line"] == b["line"] and max(abs(a[k] - b[k]) for k in ("left", "right")) <= 15:
                remaining.remove(b)
                break
    return len(second) - len(remaining)


def controls(plan: Row, answers: Row) -> Counter[str]:
    counts: Counter[str] = Counter()
    for key, items in plan["controls"].items():
        answer = answers[key]
        counts["rows"] += len({x["line"] for x in items})
        if answer["unclear"]:
            continue
        marks = answer["marks"]
        counts["returned_marks"] += len(marks)
        counts["cross"] += matches([x for x in items if x["kind"] == "cross"], marks)
        occupied = {m["line"] for m in marks} | set(answer["skip"])
        counts.update(x["kind"] for x in items if x["kind"] != "cross" and x["line"] not in occupied)
    return counts


def by_line(answer: Row) -> dict[int, list[Row]]:
    groups: dict[int, list[Row]] = defaultdict(list)
    for mark in answer["marks"]:
        groups[mark["line"]].append(mark)
    return groups


def _compare_page(
    n: int, first: Row, second: Row, text: list[str] | None
) -> tuple[Counter[str], list[tuple[int, int, int]]]:
    """Count one page against the transcription or a repeat reading."""
    counts: Counter[str] = Counter(offered=n)
    differences = []
    original = by_line(first)
    repeated = by_line(second) if text is None else {}
    skipped = set(first["skip"]) | set(second["skip"])
    for i in range(1, n + 1):
        if first["unclear"] or second["unclear"] or i in skipped:
            counts["skipped"] += 1
            continue
        marks = original.get(i, [])
        if text is None:
            other = repeated.get(i, [])
            counts["matched"] += matches(marks, other)
            b = len(other)
        else:
            # Route G counts the drawing separator only. <~> is a different mark.
            b = text[i - 1].count("<->")
        a = len(marks)
        counts.update(
            compared=1,
            same_count=int(a == b),
            reader_marks=a,
            other_marks=b,
            reader_lines=int(a > 0),
            other_lines=int(b > 0),
            both=int(min(a, b) > 0),
            either=int(max(a, b) > 0),
        )
        if a != b:
            differences.append((i, a, b))
    return counts, differences


def compare(plan: Row, answers: Row, text: dict[str, list[str]] | None) -> Row:
    totals: Counter[str] = Counter()
    sections: dict[str, Counter[str]] = defaultdict(Counter)
    repeats, incompatible, differences = {}, {}, []
    for key, item in plan["pages"].items():
        if bool(item["copy"]) != (text is None):
            continue
        page, n = item["page"], item["lines"]
        first = answers[item["copy"] or key]
        second = answers[key]
        rows = text.get(page, []) if text is not None else None
        if rows is not None and len(rows) != n:
            incompatible[page] = n
            continue
        counts, changed = _compare_page(n, first, second, rows)
        differences.extend([page, i, a, b] for i, a, b in changed)
        totals.update(counts)
        sections[item["section"]].update(counts)
        if text is None:
            repeats[page] = counts
    if text is None:
        return dict(total=totals, pages=repeats)
    return dict(total=totals, sections=dict(sections), incompatible=incompatible, differences=differences)


def recount(root: Path) -> Row:
    out = root / "results/v"
    plan = json.loads((out / "reader.json").read_bytes())
    answers = json.loads((out / "reader.lock.json").read_bytes())["answers"]
    if answers.keys() != plan["pages"].keys() | plan["controls"].keys():
        raise ValueError("incomplete layout inventory")
    return {
        "controls": controls(plan, answers),
        **{source: compare(plan, answers, lines(root, source)) for source in TEXTS},
        "repeat": compare(plan, answers, None),
    }


if __name__ == "__main__":
    print(json.dumps(recount(Path(__file__).resolve().parents[2]), indent=2))
