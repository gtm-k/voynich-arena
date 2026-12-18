"""Step 1: Astra finds the boxes. First a trial with 1, 2 and 4 photos in a call, then all photos.

python -m routes.d.inventory.detect trial|all --photos FOLDER [--per-call N] [--part FROM:TO]
"""
from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from arena.core.ivtff import read_pages
from routes.d.inventory import boxes, spaces
from routes.d.inventory.calls import Job, run_jobs, stored_reply
from routes.d.inventory.photos import Panel, Photo, panels, select, write_panel

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "results/d1"
INPUTS = OUT / "inputs"           # ignored by git
TRIAL = ("176_99r", "130_71r", "038_19r", "162_88r")


def audit_photos() -> list[str]:
    """Photos of the 40 lines of the space audit. They go first, because that step needs their text boxes."""
    return [c.photo for c in spaces.choose(read_pages(ROOT / "data/open/text/ZL3b-n.txt"), select(ROOT))]


def job(run_id: str, group: Sequence[Panel], photos: Path) -> Job:
    def fill(folder: Path) -> list[str]:
        names = [f"image_{k}.jpg" for k in range(1, len(group) + 1)]
        for panel, name in zip(group, names, strict=True):
            write_panel(photos, panel, folder / name)
        return names
    n = len(group)
    return Job(run_id, "boxes", boxes.PROMPT.format(count=n), boxes.schema(n), fill,
               {"panels": [[p.photo, round(p.left, 5), round(p.right, 5)] for p in group]})


def trial_jobs(photos: Path) -> list[Job]:
    one = [Panel(n, 0.0, 1.0) for n in TRIAL]
    groups = [[one[0]], [one[1]], [one[2]], one[:2], one[2:], one]
    return [job(f"trialb-{len(g)}-{k}", g, photos) for k, g in enumerate(groups, 1)]


def all_panels(photos: Path, chosen: Sequence[Photo]) -> list[Panel]:
    out: list[Panel] = []
    for p in chosen:
        with Image.open(photos / f"{p.name}.jpg") as im:
            out += panels(p.name, *im.size)
    return out


def all_jobs(photos: Path, per_call: int, first: Sequence[str] = ()) -> list[Job]:
    """Pharma and zodiac first, because they matter most. Photos of one kind go together.

    "first" names photos that go before the others of their kind.
    """
    chosen = sorted(select(ROOT), key=lambda p: p.name not in first)
    out: list[Job] = []
    for kind in ("pharma", "mixed", "zodiac", "herbal"):
        row = all_panels(photos, [p for p in chosen if p.kind == kind])
        for k in range(0, len(row), per_call):
            out.append(job(f"boxes-{kind}-by{per_call}-{k // per_call + 1:02d}", row[k:k + per_call], photos))
    return out


def collect(plan: dict[str, dict[str, Any]], replies: dict[str, dict[str, Any] | None]) -> tuple[dict[str, Any],
                                                                                                list[str]]:
    """Boxes by photo from the stored replies, and the photos with a panel that has no usable reply."""
    parts: dict[str, list[tuple[Panel, dict[str, Any] | None]]] = {}
    for run_id, about in plan.items():
        data = replies[run_id]
        for k, (photo, left, right) in enumerate(about["panels"]):
            part = data["images"][k] if data and not boxes.order_faults(data) else None
            parts.setdefault(photo, []).append((Panel(photo, left, right), part))
    out: dict[str, Any] = {}
    missing = sorted(p for p, row in parts.items() if any(x is None for _, x in row))
    for photo, row in sorted(parts.items()):
        if photo in missing:
            continue
        done = [(panel, x) for panel, x in row if x is not None]
        drawings = boxes.merge_drawings([(p, boxes.to_photo(p, x["drawings"])) for p, x in done])
        writing = [b for p, x in done for b in boxes.to_photo(p, x["writing"])]
        out[photo] = {"drawings": [b.as_json() for b in drawings], "writing": [b.as_json() for b in writing]}
    return out, missing


def overlay(photo: Path, found: dict[str, Any], target: Path, height: int = 1500) -> None:
    """The photo with its boxes, for a look by eye. Drawings are solid, writing is red."""
    with Image.open(photo) as im:
        small = im.convert("RGB").resize((round(im.width * height / im.height), height))
    pen = ImageDraw.Draw(small)
    for key, colour in (("drawings", (0, 90, 255)), ("writing", (230, 0, 0))):
        for d in found[key]:
            b = d["box"]
            place = (b[0] * small.width, b[1] * height, b[2] * small.width, b[3] * height)
            pen.rectangle(place, outline=colour, width=2)
    small.save(target, quality=85)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["trial", "all"])
    ap.add_argument("--photos", type=Path, required=True)
    ap.add_argument("--per-call", type=int, default=4)
    ap.add_argument("--part", default=":", help="which jobs, as FROM:TO")
    a = ap.parse_args()
    jobs = trial_jobs(a.photos) if a.step == "trial" else all_jobs(a.photos, a.per_call, audit_photos())
    plan = OUT / f"plan-{a.step}.json"
    plan.parent.mkdir(parents=True, exist_ok=True)
    plan.write_text(json.dumps({j.run_id: j.about for j in jobs}, indent=1) + "\n", encoding="utf-8", newline="\n")
    start, end = (int(x) if x else None for x in a.part.split(":"))
    run_jobs([j for j in jobs[start:end] if stored_reply(OUT, j.run_id) is None], OUT, INPUTS)


if __name__ == "__main__":
    main()
