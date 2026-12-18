"""Which crops phase 7 may use. Every rule is here, and every input is an argument: no file is read.

steps.py applies the rules to the files of the route. The report (arena/report/pictures.py) applies them again to the
stored records. So there is one version of them.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from routes.d.inventory import calibrate, crops, identity, maskcheck, twice

HIDDEN = 0.6                      # a crop that the masks hide by more than this is not for phase 7
NOT_COMPARED = "not compared with the photos near it"
REPEATED = "the same drawing is on another photo"
PRACTICE = "recognisable part of a calibration drawing"
NEIGHBOUR = "second subject visible"
Rows = dict[int, dict[str, identity.Row]]           # by round of the mask check, then by id
Usable = dict[str, dict[str, str]]


def crop_file(ident: str, number: int) -> str:
    return f"{ident}.png" if number == 1 else f"{ident}-{number}.png"


def objects(plan: Mapping[str, Any]) -> set[str]:
    """Ids of all drawings that a calibration set shows, as a query or as a candidate."""
    return {i for t in plan["trials"] for i in [t["query"], *t["candidates"]]}


def exposed_writing(rows: Sequence[identity.Row], repainted: set[str], found: Mapping[str, Any],
                    added: Mapping[str, Any], size: Callable[[str], tuple[int, int]]) -> set[str]:
    """Crops exposing any unpainted pixel of a known writing box, including boxes found in another crop.

    "found": boxes.json. "added": boxes-2.json. "size": width and height of a photo.
    """
    by_photo: dict[str, list[identity.Row]] = defaultdict(list)
    for r in rows:
        by_photo[r["photo"]].append(r)
    exposed = set()
    for name, group in by_photo.items():
        first = [d["box"] for d in found[name]["writing"]]
        all_boxes = first + [b for r in group for b in added.get(r["id"], [])]
        width, height = size(name)
        for r in group:
            painted = all_boxes if r["id"] in repainted else first
            if identity.exposed(r["pixels"], painted, all_boxes, width, height):
                exposed.add(r["id"])
    return exposed


def eligible(rows: Rows, got: Mapping[int, Mapping[str, Any]], places: Mapping[int, Sequence[Mapping[str, Any]]],
             trial: set[str], exposed: set[str], near: Mapping[str, Any]) -> tuple[
        Usable, dict[str, list[str]], dict[str, str]]:
    """Apply the mask, geometry, identity and repeat checks before consulting the visual review.

    "got": the verdict of each round. "places": what each round showed. "trial": ids shown in the calibration.
    "near": the crops of twice.json.
    """
    checked = {n: {p["id"]: p["crop_sha256"] for p in places[n] if not p["planted"]} for n in got}
    later = later_rows(rows)
    same_object = identity.object_ids(later)  # composite crops have no object ID
    trial_rows = [rows[1][i] for i in sorted(trial)]
    trial_objects = {same_object.get(i) for i in trial} - {None}
    usable: dict[str, dict[str, str]] = {}
    dropped: dict[str, list[str]] = {}
    for first in later:
        ident = first["id"]
        n = 2 if ident in rows[2] else 1        # the last round that the crop was in decides
        r, v = rows[n][ident], got[n]
        # Decided before any reply of round 2: a second answer about the same picture is no repair.
        same = n == 2 and r["sha256"] == first["sha256"]
        checks = {"flagged in round 1 and not changed since": same,
                  "writing seen": ident in v["dropped_writing"], "no answer": ident in v["dropped_no_answer"],
                  "the checker found too few planted glyphs": not v["checker_trusted"],
                  "the crop is not the one that was checked": checked[n].get(ident) != r["sha256"],
                  "a writing box of the photo shows in it": ident in exposed,
                  "shown in the calibration": ident in trial,
                  "shares half or more with a drawing of the calibration": ident not in trial and (
                      same_object.get(ident) in trial_objects or any(identity.alike(first, t) for t in trial_rows)),
                  "holds several drawings": ident not in same_object,
                  "hidden by more than 60%": r["masked_share"] > HIDDEN}
        if why := [k for k, bad in checks.items() if bad]:
            dropped[ident] = why
        elif ident in v["usable"]:
            usable[ident] = {"kind": r["kind"], "file": crop_file(ident, n), "sha256": r["sha256"]}
    by_object: dict[str, list[str]] = defaultdict(list)
    for i in usable:
        by_object[same_object[i]].append(i)
    for name in sorted(by_object):
        crops_of_it = by_object[name]
        stays = identity.best([rows[1][i] for i in crops_of_it])
        for i in crops_of_it:
            if i != stays:
                del usable[i]
                dropped[i] = ["another crop of the same object was selected before visual review"]
        if stays not in near or twice.shown_twice(near[stays]):
            del usable[stays]
            dropped[stays] = [REPEATED if stays in near else NOT_COMPARED]
    return usable, dropped, same_object


def later_rows(rows: Rows) -> list[identity.Row]:
    return [r for r in rows[1].values() if r["kind"] in crops.LATER]


def seen_by_eye(row: Mapping[str, Any]) -> list[str]:
    """Why the visual review leaves a crop out."""
    flags = ((PRACTICE, row.get("practice")), (NEIGHBOUR, row.get("second_subject")))
    return [reason for reason, flag in flags if flag]


def apply_review(usable: Usable, dropped: dict[str, list[str]], review: Mapping[str, Any],
                 hashes: Mapping[str, str]) -> None:
    """Only remove crops. A changed card or a new render needs a fresh decision before it can be used.

    "hashes": SHA-256 of each calibration plan by its file name.
    """
    if not usable:
        return
    if review["cell_pixels"] != calibrate.CELL or review["calibration_plan_sha256"] != hashes:
        raise ValueError("The visual review is for different calibration cards or a different cell size")
    for i in list(usable):
        row = review["crops"].get(i, {})
        reasons = seen_by_eye(row)
        if (row.get("sha256") != usable[i]["sha256"] or not row.get("reason", "").strip()
                or not isinstance(row.get("practice"), dict) or not isinstance(row.get("second_subject"), bool)
                or row.get("decision") != ("exclude" if reasons else "keep")):
            raise ValueError(f"Missing, stale or inconsistent visual review for {i}")
        if reasons:
            dropped[i] = reasons
            del usable[i]


def record(models: set[str], got: Mapping[int, Mapping[str, Any]], usable: Usable,
           dropped: Mapping[str, list[str]]) -> dict[str, Any]:
    """usable_crops.json. "models": who checked the masks. "got": the verdict of each round."""
    return {"checker": sorted(models), "planted": maskcheck.PLANTED,
            "rounds": {n: {"planted_found": v["planted_found"], "checker_trusted": v["checker_trusted"]}
                       for n, v in got.items()},
            "opinion_of_the_other_model": "not yet checked",
            "note": "Phase 7 uses only the crops under usable. Fit each picture into a calibration cell of "
                    "matcher_cell_pixels per side. most_pixels_checked gives the mask-check ceilings only.",
            "matcher_cell_pixels": calibrate.CELL,
            "never_cleared": ["root", "leaf", "flower", "jar"], "most_pixels_checked": maskcheck.CELL,
            "usable_by_kind": dict(Counter(u["kind"] for u in usable.values())),
            "dropped_by_reason": dict(Counter(w for why in dropped.values() for w in why)),
            "usable": usable, "dropped": dropped}
