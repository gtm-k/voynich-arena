"""Step A only. Count addresses, simulate and materialise image-only locator jobs."""

from __future__ import annotations

import json
import math
import os
from collections import Counter
from pathlib import Path

from arena.core.files import sha256
from routes.v import design, operating, packets, pages, pictures, pilot, reader, sensitivity, stats
from routes.v.design import PHOTOS, ROOT, SEED, Row

OUT = ROOT / "results/v"


def base() -> Path:
    folder = Path(os.environ["VOYNICH_PACKETS"]).resolve()
    if folder.is_relative_to(ROOT) or ROOT.is_relative_to(folder):
        raise ValueError("keep the packets separate")
    return folder


def save(path: Path, record: Row) -> None:
    """Never repair a prior attempt by overwriting it."""
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(record, f, indent=1, allow_nan=False)
        f.write("\n")


def read(path: Path) -> Row:
    record: Row = json.loads(path.read_bytes())
    return record


def budget(t: int, n: int) -> int:
    """At most 18 grade images per job, with planted controls and ten percent re-shows."""
    return packets.loads(t, n)[1]


def dry_run(plan: Row) -> Row:
    """Run the full reader evaluator twice on fixtures. Discard every estimate and verdict."""
    rows: Row = {}
    for k, truth in plan["controls"].items():
        rows[k] = dict(
            unclear=False,
            recognised=False,
            skip=[],
            marks=[
                dict(line=x["line"], left=x["left"], right=x["right"], before=x["before"][-6:], after=x["after"][:6])
                for x in truth
                if x["kind"] == "cross"
            ],
        )
    data = {s: reader.corpus(s) for s in ("ZL", "IT")}
    counts: Row = {}
    for label in ("empty", "constructed"):
        for k, page in plan["pages"].items():
            marks = []
            if label == "constructed":
                for n, line in enumerate(data["ZL"][page["page"]], 1):
                    for j in line["marks"]:
                        start = round(900 * j / len(line["text"]))
                        marks.append(
                            dict(
                                line=n,
                                left=start,
                                right=start + 5,
                                before=line["text"][:j][-6:] or "?",
                                after=line["text"][j : j + 6] or "?",
                            )
                        )
            rows[k] = dict(unclear=False, recognised=False, skip=[], marks=marks)
        result = reader.evaluate(plan, rows, data)
        counts[label] = result["agreement"]["ZL"]["total"]["reader"]
        if result["agreement"]["IT"]["total"]["compared"] <= 0 or "share" not in result["starts"]:
            raise ValueError("reader rehearsal incomplete")
    return counts


def summary(groups: dict[int, design.Groups], counts: Row, frame: Row) -> Row:
    known = design.photos()
    sources = {known[x.page] for v in groups.values() for g in v for x in g} | {"004_1r.jpg", "005_1v.jpg"}
    sources.update(known[k] for k in frame)
    report: Row = {
        "seed": SEED,
        "counts": counts,
        "photos": {k: sha256(PHOTOS / k) for k in sorted(sources)},
        "mask": pictures.challenge(),
        "1": {"planning_proxy": stats.power(1, tuple(sorted(counts["proxy"].values())))},
    }
    if report["mask"]["pass"]:
        raise ValueError("the stopped mask changed")
    report["1"].update(stats.verdict(1, "control failed"))
    print(report["1"]["sentence"], flush=True)
    proxy = reader.capacity(frame)
    sizes = tuple(sorted(proxy.values()))
    curve = stats.restart_curve(sizes)
    herbs = stats.restart_curve(tuple(sorted(counts["room_proxy"].values())))
    report["1b"] = dict(
        curve["9"],
        curve=curve,
        herbal=herbs,
        by_sheet=proxy,
        thinning=stats.thinning(1, sizes),
        sources=sorted(sources),
    )
    if not curve["9"]["pass"]:
        raise ValueError("reader design below planned power")
    if any(x.page == design.PILOT for sample in groups.values() for g in sample for x in g):
        raise ValueError("pilot page shared")
    return report


def decks(folder: Path, report: Row, groups: dict[int, design.Groups]) -> Row:
    known = design.photos()
    data: Row = {}
    for attempt, suffix in [(1, ""), (2, "-2")]:
        data[f"pilot{suffix}.json"] = pilot.prepare(folder, attempt)
        data[f"reader-pilot{suffix}.json"] = pages.prepare(folder, True, attempt)
    pilots = sum(len(part["calls"]) for part in data.values())
    if pilots > 8:
        raise ValueError("pilot budget exceeded")
    main = data["reader.json"] = pages.prepare(folder)
    report["1b"]["frame"] = pages.profile(main)
    report["1b"]["rehearsal"] = dry_run(main)
    report["1b"]["operating"] = operating.simulate(1, data["reader-pilot.json"], data["reader-pilot-2.json"], main)
    report["1b"]["addresses_checked"] = {s: sensitivity.challenge(main, s) for s in ("ZL", "IT")}
    total = pilots + len(main["calls"])
    print("1b", report["1b"]["operating"], report["1b"]["rehearsal"], flush=True)
    for t, sample in groups.items():
        by_sheet = Counter(g[0].sheet for g in sample)
        sim = stats.power(t, tuple(sorted(by_sheet.values())))
        report[str(t)] = dict(
            sim,
            by_sheet=dict(sorted(by_sheet.items())),
            thinning=stats.thinning(t, tuple(sorted(by_sheet.values()))),
            description=design.descriptions(sample),
            sources=sorted({known[x.page] for g in sample for x in g} | {"004_1r.jpg"}),
        )
        if not sim["pass"]:
            report[str(t)].update(stats.verdict(t, "too few"))
            continue
        # Keep the stopped triples and cue directions for offline simulations.
        m = packets.prepare(folder if t == 3 else None, t, sample)
        if t == 2:
            m["calls"] = []
        counts_per_call = Counter(len(c["images"]) for c in m["calls"])
        calls = len(m["calls"])
        grade = budget(t, len(sample)) if t == 3 else 0
        if calls + grade > 60:
            raise ValueError(f"budget exceeded {calls} + {grade}")
        report[str(t)].update(
            location_calls=calls,
            images_per_call=dict(counts_per_call),
            grade_calls_at_most=grade,
            addresses=len(m["sites"]),
            operating=operating.simulate(t, data["pilot.json"], data["pilot-2.json"], m),
            addresses_checked={"ZL": sensitivity.challenge(m)},
        )
        if t == 2:
            part = report["2"]
            part.update(stats.verdict(t, "too few"))
            part["ideal_pass"] = part["pass"]
            part["pass"] = False
        total += calls + grade
        data[f"locations-{t}.json"] = m
        print(t, calls, grade, report[str(t)]["operating"], flush=True)
    report["calls"] = {"pilots": pilots, "initial": total, "maximum": 2 * total}
    data["design.json"] = report
    return data


def prepare(folder: Path) -> None:
    names = {
        "bands.json",
        "design.json",
        "locations-2.json",
        "locations-3.json",
        "pilot.json",
        "pilot-2.json",
        "reader.json",
        "reader-pilot.json",
        "reader-pilot-2.json",
    }
    if folder.exists() or any(p.name not in names for p in OUT.glob("*.json*")) or (OUT / "runs").exists():
        raise ValueError("new Step A destination required")
    groups, counts = design.select()
    frame = pages.frame()
    reader_calls = math.ceil((len(frame) + math.ceil(len(frame) / 10) + 5) / pages.LOAD)
    if 8 + reader_calls + sum(packets.loads(3, len(groups[3]))) >= 200:
        raise ValueError("whole run budget")
    data = decks(folder, summary(groups, counts, frame), groups)
    # Only these regenerated Step A manifests can replace the previous design.
    for name, obj in data.items():
        dest = OUT / name
        if dest.is_symlink():
            raise ValueError("invalid destination")
        dest.write_text(json.dumps(obj, indent=1, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
