"""Compare starts on later bands within page, line third and preceding Route G sign."""

from __future__ import annotations

from collections import Counter, defaultdict, deque
from dataclasses import dataclass

from routes.g import restart
from routes.v import design, reader, stats
from routes.v.design import Row

FOUND = "More matched starts after reader marks had y plus a plain tall sign."
MISSED = (
    "The matched excess after reader marks missed the one-sided 1% threshold. "
    "We planned for a 9-point excess with independent cases. A smaller excess remains possible."
)
WARNING = (
    " Join rates by ZL start class differed by more than five percentage points. Selection may affect this comparison."
)
FEW = "The reader comparison lacked power. Its estimates carry no verdict."


@dataclass(frozen=True)
class Place:
    sheet: str
    page: str
    third: int
    previous: str
    word: str
    recognised: bool

    @property
    def stratum(self) -> tuple[str, int, str]:
        return self.page, self.third, self.previous

    def hit(self) -> int:
        return int(bool(restart.FEATURES[restart.PRIMARY](self.previous, self.word)))


def pair(cases: list[Place], ordinary: list[Place]) -> tuple[list[tuple[Place, Place]], Row]:
    """First unused space in band and offset order. Never relax the preceding-sign match."""
    pools: dict[tuple[str, int, str], deque[Place]] = defaultdict(deque)
    for item in ordinary:
        pools[item.stratum].append(item)
    pairs = [(a, pools[a.stratum].popleft()) for a in cases if a.previous != "?" and pools[a.stratum]]
    return pairs, dict(same_sign=len(pairs), unmatched=len(cases) - len(pairs))


def readable(line: Row, at: int, word: str) -> bool:
    """A single y is a readable negative. Never borrow the next word's first sign."""
    return "?" not in word and not set(range(at, at + len(design.expand(word)))).intersection(line["bad"])


def diagnose(counts: Counter[str], line: Row, offsets: list[int | None], signs: dict[int, tuple[str, str]]) -> None:
    """Pair in reading order before looking at join success. A failure keeps its slot."""
    counts["all"] += len(offsets)
    counts["all_joined"] += sum(j is not None for j in offsets)
    if len(offsets) != len(line["marks"]):
        return
    for at, joined in zip(line["marks"], offsets, strict=True):
        previous, word = signs[at]
        if readable(line, at, word):
            arm = "y_tall" if restart.FEATURES[restart.PRIMARY](previous, word) else "other"
            counts[arm] += 1
            counts[arm + "_joined"] += joined is not None
            counts[arm + "_same_address"] += joined == at


def rates(counts: Counter[str]) -> Row:
    result: Row = {}
    for arm in ("all", "y_tall", "other"):
        n, j = counts[arm], counts[arm + "_joined"]
        result[arm] = dict(offered=n, joined=j, share=j / n if n else None)
        if arm != "all":
            result[arm]["same_address"] = counts[arm + "_same_address"]
    a, b = counts["y_tall"], counts["other"]
    result["unclassified"] = counts["all"] - a - b
    result["warning"] = 20 * abs(counts["y_tall_joined"] * b - counts["other_joined"] * a) > a * b
    return result


def positions(line: Row, offsets: list[int | None], exclusions: Counter[str]) -> tuple[set[int], set[int]]:
    """Drop duplicate cases and withhold ordinary controls on ambiguously joined bands."""
    valid = {j for j, count in Counter(offsets).items() if j is not None and count == 1}
    missing = offsets.count(None)
    exclusions["unmapped"] += missing
    exclusions["duplicates"] += len(offsets) - missing - len(valid)
    if len(offsets) != len(line["marks"]):
        exclusions["count_mismatch_bands"] += 1
    complete = len(valid) == len(offsets) == len(line["marks"])
    refs = set(line["spaces"]) - valid if complete and not line["opens"] else set()
    return valid, refs


def collect(pages: Row, rows: Row, data: dict[str, list[Row]]) -> tuple[list[Place], list[Place], list[Place], Row]:
    cases: list[Place] = []
    ordinary: list[Place] = []
    all_marks: list[Place] = []
    exclusions: Counter[str] = Counter()
    all_joins: Counter[str] = Counter()
    later_joins: Counter[str] = Counter()
    offered = 0
    for k, page in sorted(pages.items(), key=lambda item: item[1]["page"]):
        if page["copy"]:
            continue
        name = page["page"]
        lines = data[name]
        for n, x in enumerate(lines, 1):
            if not x["opens"]:
                offered += len(x["spaces"])
            marks = reader.by_line(rows[k], n)
            if marks is None:
                exclusions["skipped_bands"] += 1
                continue
            offsets = [reader.join(lines, n, m) for m in marks]
            signs = reader.contexts(x)
            diagnose(all_joins, x, offsets, signs)
            if not x["opens"]:
                diagnose(later_joins, x, offsets, signs)
            valid, refs = positions(x, offsets, exclusions)
            for at in sorted(valid | refs):
                if at not in signs:
                    exclusions["inside_sign_or_end"] += 1
                    continue
                previous, word = signs[at]
                if not readable(x, at, word):
                    exclusions["uncertain" if at in valid else "reference_uncertain"] += 1
                    continue
                place = Place(page["sheet"], name, 3 * at // len(x["text"]), previous, word, rows[k]["recognised"])
                if at in refs:
                    if previous != "?":
                        ordinary.append(place)
                    else:
                        exclusions["reference_unknown_previous"] += 1
                    continue
                all_marks.append(place)
                if x["opens"]:
                    exclusions["opening"] += 1
                else:
                    cases.append(place)
    audit = dict(joins=rates(all_joins), later_joins=rates(later_joins), exclusions=dict(exclusions), offered=offered)
    return all_marks, cases, ordinary, audit


def sentence(status: str, curve: Row, warning: bool) -> str:
    message = {"too few": FEW, "inconclusive": stats.INCONCLUSIVE}.get(status, FOUND)
    if status == "not found":
        a, b = curve["9"], curve["6"]
        message = (
            f"{MISSED} At 9 and 6 points, respectively, power was "
            f"{a['detections']}/1,000 and {b['detections']}/1,000 for independent cases and "
            f"{a['correlated']['detections']}/1,000 and {b['correlated']['detections']}/1,000 at correlation 0.10."
        )
    return message + (WARNING if warning else "")


def evaluate(pages: Row, rows: Row, data: dict[str, list[Row]]) -> Row:
    all_marks, cases, ordinary, audit = collect(pages, rows, data)
    pairs, matching = pair(cases, ordinary)
    sheets = [a.sheet for a, _ in pairs]
    votes = [a.hit() - b.hit() for a, b in pairs]
    result = stats.decide(1, True, sheets, votes)
    if sheets:
        result["curve"] = stats.restart_curve(tuple(sorted(Counter(sheets).values())))
    warning = audit["joins"]["warning"] or audit["later_joins"]["warning"]
    result["sentence"] = sentence(result["status"], result.get("curve", {}), warning)
    offered = audit.pop("offered")
    references = dict(
        offered=offered, eligible=len(ordinary), kept=len(pairs), share=len(pairs) / offered if offered else None
    )

    def share(places: list[Place]) -> Row:
        return stats.interval([p.sheet for p in places], [float(p.hit()) for p in places])

    return dict(
        result,
        **audit,
        references=references,
        share=share(all_marks),
        later=share(cases),
        unrecognised=share([p for p in all_marks if not p.recognised]),
        matched=share([a for a, _ in pairs]),
        ordinary=share([b for _, b in pairs]),
        bare_tall=sum(p.word[0] in restart.TALL for p in all_marks),
        excess=stats.interval(sheets, [float(v) for v in votes]),
        matching=matching,
        by_sheet=dict(Counter(sheets)),
    )
