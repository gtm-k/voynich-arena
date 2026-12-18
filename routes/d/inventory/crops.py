"""The crops: masked photos, cut at the drawing boxes, with ids that say nothing about the page.

The ids come from a recorded random seed, so the crops can be made again, byte for byte, from boxes.json, the crop
map and the photos. The map from id to page is never put into an input folder of a model.
"""
from __future__ import annotations

import hashlib
import json
import secrets
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from arena.core.files import sha256
from routes.d.inventory.mask import Pixels, mask_writing, pixel_box, uncovered

PAD = 0.008                       # of the photo's height, around a drawing
LONGEST = {"plant": 1400}         # pixels of the longer side; other kinds have 900
LONGEST_OTHER = 900
LATER = ("plant_part", "plant", "figure")        # kinds that phase 7 may use; only these go to the mask check


class MaskError(RuntimeError):
    """A mask does not cover a writing box completely."""


def read_photo(path: Path) -> Pixels:
    with Image.open(path) as im:
        pixels: Pixels = np.asarray(im.convert("RGB"))
        return pixels


def shrink(im: Image.Image, longest: int) -> Image.Image:
    scale = longest / max(im.size)
    if scale >= 1:
        return im
    return im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.Resampling.LANCZOS)


def crop_id(seed: str, photo: str, kind: str, box: Sequence[float]) -> str:
    return hashlib.sha256(f"{seed}:{photo}:{kind}:{list(box)}".encode()).hexdigest()[:12]


def place(drawing: dict[str, Any], name: str, width: int, height: int, seed: str) -> dict[str, Any]:
    """The line of a crop in the map, without what only its picture gives."""
    kind, box = drawing["kind"], drawing["box"]
    return {"id": crop_id(seed, name, kind, box), "photo": name, "kind": kind, "box": box,
            "pixels": list(pixel_box(box, width, height, round(PAD * height)))}


def cut_photo(name: str, found: dict[str, Any], photos: Path, target: Path, seed: str) -> list[dict[str, Any]]:
    """Mask all writing of the photo first, then cut each drawing. Returns the lines of the map."""
    photo = read_photo(photos / f"{name}.jpg")
    h, w = photo.shape[:2]
    writing = [d["box"] for d in found["writing"]]
    masked, painted = mask_writing(photo, writing)
    if left := uncovered(painted, writing):
        raise MaskError(f"{name}: writing boxes not covered: {left}")
    out = []
    for d in found["drawings"]:
        row = place(d, name, w, h, seed)
        x0, y0, x1, y1 = row["pixels"]
        file = target / f"{row['id']}.png"
        shrink(Image.fromarray(masked[y0:y1, x0:x1]), LONGEST.get(d["kind"], LONGEST_OTHER)).save(file)
        out.append({**row, "masked_share": round(float(painted[y0:y1, x0:x1].mean()), 4), "sha256": sha256(file)})
    return out


def make(out: Path, photos: Path, target: Path) -> dict[str, Any]:
    """Cut the crops of all photos in boxes.json and write crop_map.json. An old map gives its seed again."""
    found = json.loads((out / "boxes.json").read_text(encoding="utf-8"))
    old = out / "crop_map.json"
    seed = json.loads(old.read_text(encoding="utf-8"))["seed"] if old.exists() else secrets.token_hex(16)
    target.mkdir(parents=True, exist_ok=True)
    for stale in target.glob("*.png"):
        if "-" not in stale.stem:               # "-2" is a crop of the second round, which this step does not make
            stale.unlink()
    rows = [row for name in sorted(found) for row in cut_photo(name, found[name], photos, target, seed)]
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("two crops have the same id")
    data = {"seed": seed, "crops": sorted(rows, key=lambda r: str(r["id"]))}
    old.write_text(json.dumps(data, indent=0) + "\n", encoding="utf-8", newline="\n")
    return data
