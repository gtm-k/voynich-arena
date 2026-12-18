"""The credited cut-outs of Route D1, derived again from its stored records.

The rules are the ones of the route: the functions that made the stored files are called here too. First everything that
rests on a call without a passed audit and a whole reply to the question of the route is taken away. Then the steps of
the route run on the rest: boxes, places of the crops, boxes painted again, both rounds of the mask check, the rules for
usable crops, and the visual review. A credited crop has to come out of that with the same kind, file and hash. A lost
call that no credited crop needs is allowed. Then only the crops that need it, and others of the same drawings, are not
compared.

The photos, the crops and the transcripts of the checker are not in git, so a part of the records is taken as stored.
The list is in results/README.md, "What is taken as stored".
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

from arena.core.files import sha256 as hash_of
from arena.core.images import image_name, read_labels
from arena.judge import records
from arena.report.calls import Calls, Row, digest
from routes.d.inventory import boxes, crops, detect, eligible, identity, maskcheck, photos, repaint, steps, twice
from routes.d.inventory.calls import MODEL

MAPS = {1: "crop_map.json", 2: "crop_map-2.json"}
BOXES, AGAIN, READS = "plan-all.json", "repaint-plan.json", "fable-reads.json"
REVIEW, USED = "visual_exclusions.json", "usable_crops.json"


@dataclass(frozen=True)
class Crops:
    """Counted from the record of each cut-out."""

    looked_at: int
    left_out: int
    kinds: dict[str, int]  # of the ones that can be used
    rejected: tuple[str, ...] = ()  # recorded passes whose replies failed replay


@cache
def _sizes() -> dict[str, tuple[int, int]]:
    """Width and height of each photo, from the list of the library. The photos themselves are not in git."""
    at = detect.ROOT / "data/yale-manifest.json"
    items = json.loads(at.read_text(encoding="utf-8"))["items"]
    return {
        image_name(n, label): (x["width"], x["height"])
        for n, (label, x) in enumerate(zip(read_labels(at), items, strict=True), 2)
    }


def size_of(photo: str) -> tuple[int, int]:
    return _sizes()[photo]


def _found(folder: Path, log: Calls, faults: list[str]) -> tuple[Row, dict[str, set[str]]]:
    """The boxes of every photo whose calls are all good, and for each other photo the calls that it lacks."""
    plan, replies, lacks = records.read(folder / BOXES), {}, defaultdict[str, set[str]](set)
    seen = defaultdict[str, list[list[float]]](list)
    for run, x in plan.items():
        n = len(x["panels"])
        data = log.reply(run, "boxes", digest(boxes.PROMPT.format(count=n)), boxes.schema(n), by=MODEL)
        if data and boxes.order_faults(data):
            data = None
            log.lost.add(run)
        replies[run] = data
        for photo, left, right in x["panels"]:
            seen[photo].append([left, right])
            if data is None:
                lacks[photo].add(run)
    found, _ = detect.collect(plan, replies)
    for photo, parts in seen.items():
        if sorted(parts) != [[round(p.left, 5), round(p.right, 5)] for p in photos.panels(photo, *size_of(photo))]:
            faults.append(f"{BOXES} does not show the whole photo {photo}")
    if closed := sorted(set(found) - {p.name for p in photos.select(detect.ROOT)}):
        faults.append(f"{BOXES} names photos that are not open: {closed}")
    stored = records.read(folder / "boxes.json")
    # A photo that no call names is told by its crops, which then lack a call.
    if odd := sorted(p for p, x in found.items() if stored.get(p) != x):
        faults.append(f"boxes.json is not what the replies give, {odd[0]} for example")
    return found, lacks


def _share(row: Row, painted: list[Any]) -> float:
    return round(float(identity.covered(row["pixels"], painted, *size_of(row["photo"]), True).mean()), 4)


def _same_rows(name: str, stored: dict[str, Row], made: dict[str, Row], faults: list[str]) -> dict[str, Row]:
    """The stored lines of a crop map that the boxes give again. Only the hash of the picture is taken as it stands."""
    if odd := sorted(i for i, x in made.items() if {**stored.get(i, {}), "sha256": ""} != {**x, "sha256": ""}):
        faults.append(f"{name} is not what the boxes give, {odd[0]} for example")
    return {i: x for i, x in stored.items() if i in made and i not in odd}


def _first(folder: Path, found: Row, faults: list[str]) -> dict[str, Row]:
    data = records.read(folder / MAPS[1])
    made = {}
    for photo, x in found.items():
        for d in x["drawings"]:
            row = crops.place(d, photo, *size_of(photo), data["seed"])
            made[row["id"]] = {**row, "masked_share": _share(row, [w["box"] for w in x["writing"]])}
    stored = {x["id"]: x for x in data["crops"]}
    if more := sorted(i for i, x in stored.items() if i not in made and x["photo"] in found):
        faults.append(f"{MAPS[1]} has crops that no box gives, {more[0]} for example")
    return _same_rows(MAPS[1], stored, made, faults)


def _second(
    folder: Path, log: Calls, found: Row, first: dict[str, Row], faults: list[str]
) -> tuple[dict[str, Row], Row, dict[str, set[str]]]:
    """The crops that were painted again, all boxes that were added, and the lost calls whose paint is in each crop.

    Every box that was added on a photo is painted in every crop of round 2 of that photo, also a box that came from the
    call about another crop.
    """
    groups, replies = records.read(folder / AGAIN), {}
    entry = {x["id"]: x for x in records.read(folder / MAPS[1])["crops"]}
    for run, ids in groups.items():
        brief = digest(repaint.PROMPT.format(count=len(ids), images=2 * len(ids)))
        replies[run] = log.reply(run, "repaint", brief, repaint.schema(len(ids)), by=MODEL)
    made, missing = repaint.added(groups, replies, entry, size_of)
    stored = records.read(folder / "boxes-2.json")
    lacks = defaultdict[str, set[str]](set)
    for i in {*stored, *missing}:
        if i in missing or i not in made:
            named = {run for run, ids in groups.items() if i in ids and run in log.lost}
            lacks[i] = named or {
                next((r for r, ids in groups.items() if i in ids), f"a call that {AGAIN} does not name")
            }
    if odd := sorted(i for i in made if i not in lacks and stored.get(i) != made[i]):
        faults.append(f"boxes-2.json is not what the replies give, {odd[0]} for example")
    # What a lost call painted is known from the stored file only. It is used to see which crops it changed.
    added = {i: made[i] if i in made and i not in lacks else stored.get(i, []) for i in {*stored, *made}}
    again = {i: x for i, x in entry.items() if i in added and x["photo"] in found}
    rows, behind = {}, defaultdict[str, set[str]](set)
    for i, x in again.items():
        here = [j for j in again if again[j]["photo"] == x["photo"]]
        painted = [w["box"] for w in found[x["photo"]]["writing"]] + [b for j in here for b in added[j]]
        rows[i] = {**x, "masked_share": _share(x, painted)}
        for j in here:
            if j in lacks and (j == i or identity.covered(x["pixels"], added[j], *size_of(x["photo"]), True).any()):
                behind[i] |= lacks[j]
    kept = _same_rows(MAPS[2], {x["id"]: x for x in records.read(folder / MAPS[2])["crops"]}, rows, faults)
    return {i: x for i, x in kept.items() if i in first and i not in behind}, added, behind


@dataclass(frozen=True)
class Round:
    """One round of the mask check, scored again."""

    verdict: Row
    places: list[Row]
    lost: dict[str, set[str]]  # the crops whose answer rests on calls that give none, with these calls


def _checked(folder: Path, number: int, log: Calls, faults: list[str]) -> Round:
    plan, opened = records.read(folder / steps.MASK_PLAN[number]), records.read(folder / READS)
    tasks, places = records.read(folder / "fable-tasks.json"), plan["places"]
    seen: dict[tuple[str, int, int], bool] = {}
    lost = set[str]()
    for name, count in plan["sheets"].items():
        run = f"fable-{name}"
        brief = tasks.get(run, {}).get("prompt_sha256", "")
        if (reply := log.reply(run, "mask-check", brief, maskcheck.schema(count), not_by=MODEL)) is None:
            lost.add(run)
            continue
        row = log.good[run]
        # The calls opened files with the same names. So the record has to name this call, and the hashes have to fit.
        read = opened.get(row["transcript_sha256"], {})
        if read.get("run_id") != run:
            faults.append(f"{READS} has no record of the pictures that {run} opened")
            continue
        files = {f for f, h in row["input_sha256"].items() if plan["pictures"].get(f"{name}/{f}") == h}
        seen |= maskcheck.answers(places, name, reply, files & set(read["files"]))
    verdict = maskcheck.verdict(places, seen)
    # With too few planted glyphs no answer of the round counts, so every crop needs each lost call.
    needs = {p["id"]: lost if not verdict["checker_trusted"] else lost & {f"fable-{p['folder']}"} for p in places}
    return Round(verdict, places, {i: runs for i, runs in needs.items() if runs})


def _placed(folder: Path, number: int, places: list[Row], clean: set[str] | None) -> str:
    """What is wrong with the places of a round. They follow from the crops, the planted glyphs and a fixed seed.

    "clean": the crops that round 1 found clean. Glyphs on another crop show nothing about the checker in round 2.
    """
    data, name = records.read(folder / MAPS[1]), steps.MASK_PLAN[number]
    every = {x["id"]: x for x in data["crops"] if x["kind"] in crops.LATER}
    rows = every.values() if number == 1 else records.read(folder / MAPS[2])["crops"]
    items = [{"id": r["id"], "kind": r["kind"], "planted": False, "crop_sha256": r["sha256"]} for r in rows]
    planted = {
        p["id"]: {k: v for k, v in p.items() if k not in ("folder", "sheet", "cell")} for p in places if p["planted"]
    }
    for n, kind in enumerate(maskcheck.PLANT_KINDS):
        item = planted.get(crops.crop_id(data["seed"], f"planted-{number}", kind, [n]), {})
        base = item.get("base")
        if base not in every or every[base]["kind"] != kind or clean is not None and base not in clean:
            return f"{name}: the planted glyphs of number {n + 1} do not stand on a crop that can show them"
        items.append(item)
    if maskcheck.layout(items, steps.SHEET_SEED[number], f"mask-{number}") != places:
        return f"{name} does not have the crops, hashes and places that {MAPS[number]} gives"
    return ""


@dataclass(frozen=True)
class Evidence:
    """What the calls give that have a passed audit and a whole reply."""

    ready: eligible.Usable  # the crops that come to the review by eye
    dropped: dict[str, list[str]]  # the others, with the reasons
    rounds: dict[int, Round]
    needs: dict[str, set[str]]  # every crop of the kinds that can be used, with the lost calls behind it
    open: set[str]  # the crops with a lost call, and the others of the same drawing: only one crop of a drawing is used


def _evidence(folder: Path, log: Calls, faults: list[str]) -> Evidence:
    """The steps of the route, again, up to the review by eye."""
    found, no_photo = _found(folder, log, faults)
    first = _first(folder, found, faults)
    second, added, no_paint = _second(folder, log, found, first, faults)
    rounds = {n: _checked(folder, n, log, faults) for n in steps.MASK_PLAN}
    for n, x in rounds.items():
        clean = {*rounds[1].verdict["usable"], *rounds[1].lost}  # nobody knows about the crops of a lost call
        if why := _placed(folder, n, x.places, clean if n == 2 else None):
            faults.append(why)
    cards = {i for p in steps.PLAN.values() for i in eligible.objects(records.read(folder / p))}
    near = records.read(folder / "twice.json")
    if (near["limit"], near["near"]) != (twice.TWICE, twice.NEAR):
        faults.append("twice.json was made with other limits than the ones of the route")
    photo, again = (
        {x["id"]: x["photo"] for x in records.read(folder / at)["crops"] if x["kind"] in crops.LATER}
        for at in MAPS.values()
    )
    if unknown := sorted(cards - set(photo)):
        faults.append(f"the calibration shows a crop that {MAPS[1]} does not have: {unknown[0]}")
    lines: eligible.Rows = {1: first, 2: second}
    exposed = eligible.exposed_writing(eligible.later_rows(lines), set(second), found, added, size_of)
    got, places = {n: x.verdict for n, x in rounds.items()}, {n: x.places for n, x in rounds.items()}
    ready, dropped, drawing = eligible.eligible(lines, got, places, cards & set(first), exposed, near["crops"])
    needs = {}
    for i, at in photo.items():
        if at not in found:
            needs[i] = no_photo.get(at) or {f"a call that {BOXES} does not name"}
        else:
            needs[i] = no_paint.get(i) or rounds[2 if i in again else 1].lost.get(i, set())
    touched = {i for i, runs in needs.items() if runs}
    drawings = {drawing[i] for i in touched if i in drawing}
    return Evidence(ready, dropped, rounds, needs, touched | {i for i, x in drawing.items() if x in drawings})


def _unfit(credited: Row, now: Evidence) -> list[str]:
    """The credited crops that the records do not give, with the lost calls that they need."""
    unfit = [i for i, x in credited.items() if now.ready.get(i) != x]
    if not unfit:
        return []
    needed = {run for i in unfit for run in now.needs.get(i, ())}
    why = f". Calls without a passed audit and a whole reply: {', '.join(sorted(needed))}" if needed else ""
    planted = ", ".join(f"{x.verdict['planted_found']} in round {n}" for n, x in now.rounds.items())
    return [
        f"{len(unfit)} of {len(credited)} credited crops do not follow from the stored records, {unfit[0]} for "
        f"example. Planted glyphs found: {planted}, and {maskcheck.NEEDED} are needed{why}"
    ]


def _reviewed(folder: Path, used: Row, now: Evidence) -> tuple[eligible.Usable, Row, list[str]]:
    """What the review by eye leaves, and the crops that it drops.

    Both counts on the page come from the review. So its crops are compared with the stored list one by one, whatever
    call is lost: the kept ones with the credited ones, and the others with their stored reasons.
    """
    review, credited = records.read(folder / REVIEW), used["usable"]
    seen, eyes = review["crops"], {eligible.PRACTICE, eligible.NEIGHBOUR}
    said = {i: [] if x["decision"] == "keep" else eligible.seen_by_eye(x) for i, x in seen.items()}
    held = {i: list[str]() for i in credited} | {i: x for i, x in used["dropped"].items() if eyes & set(x)}
    if odd := sorted(i for i in {*said, *held} if said.get(i) != held.get(i)):
        return {}, {}, [f"{REVIEW} and {USED} do not keep and leave out the same crops, {odd[0]} for example"]
    if odd := sorted((set(seen) ^ set(now.ready)) - now.open):
        return {}, {}, [f"{REVIEW} does not speak of the crops that came to the review, {odd[0]} for example"]
    left, dropped = {i: x for i, x in now.ready.items() if i in seen}, dict[str, list[str]]()
    try:
        eligible.apply_review(left, dropped, review, {p: hash_of(folder / p) for p in steps.PLAN.values()})
    except ValueError as e:
        return {}, {}, [f"{REVIEW}: {e}"]
    return left, dropped, []


def _as_stored(used: Row, full: Row, now: Evidence) -> list[str]:
    """The rest of usable_crops.json. A lost call leaves open the crops that need it, and the hits of its round."""
    parts = {*full, *used} - {"usable", "dropped", "dropped_by_reason", "rounds"}
    odd = [k for k in parts if full.get(k) != used.get(k)]
    for n in {*full["rounds"], *used["rounds"]} - {str(n) for n, x in now.rounds.items() if x.lost}:
        odd += [f"round {n}"] if full["rounds"].get(n) != used["rounds"].get(n) else []
    for name in ("usable", "dropped"):
        here, then = full[name], used[name]
        odd += [f"{name} {i}" for i in {*here, *then} - now.open if here.get(i) != then.get(i)]
    odd += [f"crop {i}" for i in set(now.needs) ^ {*used["usable"], *used["dropped"]}]
    if dict(Counter(why for x in used["dropped"].values() for why in x)) != used["dropped_by_reason"]:
        odd.append("dropped_by_reason")
    return [f"{USED} is not what the stored records give: {', '.join(sorted(odd)[:5])}"] if odd else []


def _credited(folder: Path, rows: list[Row]) -> tuple[Crops, list[str]]:
    used, faults, log = records.read(folder / USED), list[str](), Calls(folder, rows)
    now = _evidence(folder, log, faults)
    faults += _unfit(used["usable"], now)
    left, by_eye, bad = _reviewed(folder, used, now)
    faults += bad
    kinds = dict(Counter(x["kind"] for x in used["usable"].values()))
    if kinds != used["usable_by_kind"]:
        faults.append(f"usable_by_kind has {used['usable_by_kind']}, and the records of the crops give {kinds}")
    if not faults:  # one fault stops the build, and each would give more differences here
        models = {x["model"] for x in log.good.values() if x["role"] == "mask-check"}
        got = {n: x.verdict for n, x in now.rounds.items()}
        full = json.loads(json.dumps(eligible.record(models, got, left, now.dropped | by_eye)))
        faults += _as_stored(used, full, now)
    looked_at = len(records.read(folder / REVIEW)["crops"])
    rejected = tuple(sorted(log.lost & log.good.keys()))
    return Crops(looked_at, looked_at - len(used["usable"]), kinds, rejected), faults


def credited(folder: Path, rows: list[Row]) -> tuple[Crops | None, list[str]]:
    """The cut-outs that can be used, and what is wrong with them. "rows": the records of the calls of the route."""
    try:
        crops, faults = _credited(folder, rows)
    except Exception as e:  # whatever is wrong with the files, the build names the route and fails
        return None, [f"the credited crops cannot be checked: {type(e).__name__}: {e}"]
    return (None if faults else crops), faults
