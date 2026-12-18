"""Build ten calibration cards per call. Only the manifest maps random names to crops."""
from __future__ import annotations

import random
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

from PIL import Image, ImageOps

from arena.core.files import sha256, write_text
from arena.models import hash_inputs
from routes.d.inventory import calibrate, crops, steps
from routes.d.match.common import SEEDS, Offers, Pair, Row, Rows

SLOTS = "A1234"
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ"


def pairs(m: Row, call: Row) -> list[Pair]:
    return [pair(m, call, x, y) for x, choices in call["allowed"].items() for y in choices]


def pair(m: Row, call: Row, x: str, y: str) -> Pair:
    a, b = m["aliases"][x], m["aliases"][y]
    return (b, a) if call["measure"] == "M1" and b < a else (a, b)


def prompt(call: Row) -> str:
    figure = call["measure"] == "M1"
    pictures = "\n".join(f"{i}. {name}  {' '.join(slots)}"
                         for i, (name, slots) in enumerate(call["images"].items(), 1))
    groups = "\n".join(f"X{i}  {' '.join(group)}" for i, group in enumerate(call["groups"], 1))
    criterion = (
        "Name a match only if you are confident it is the same drawing or the figures share specific drawn features.\n"
        "Look at pose, garment, headgear, tub and what is held. Just being a figure with a star is not enough."
        if figure else
        "Name a match only if you are confident the same drawing or the same plant type is meant."
    )
    rule = ("Compare each X with every Y and with every code in later X rows. These later codes also count as Y.\n"
            "Never use a Y from the X code's own row or an earlier row."
            if figure else "Compare each X (part) with every Y (whole plant).")
    return f"""Use only the ten attached images in order. {steps.WORK_ASTRA} Use no tools or other agents.
Do not interpret or transcribe writing. Do not guess any page or text. Ignore solid patches, size and colour shifts.
{criterion}
Require specific shared drawing details. General resemblance is too weak. A wrong match is worse than no match.
A crop can have several matches or none.

Each image has five positions in this order. A is at left. 1 and 2 are above 3 and 4 at right.
Use these random codes in order A 1 2 3 4. A dash is blank. A position has no other meaning.
{pictures}

{rule}
{groups}
Y  {" ".join(call["y"])}

Return one JSON object. No code fence or notes.
If you cannot see every cell that holds a drawing or did not finish every comparison, return only {{"complete":false}}.
Otherwise use exactly these fields. Replace the example codes.
{{"rows":[{{"x":"ABC","matches":["DEF"]}},{{"x":"GHJ","matches":[]}}],"complete":true}}
Give one entry per X code in the given order. List all its matches. Never list the same Y twice in one entry.
[] means "compared, and no confident match". End a finished reply with "complete":true.
"""


def plan(who: str, rows: Rows, offered: Offers) -> Row:
    rng = random.Random(SEEDS[who])
    names = rng.sample(["".join(t) for t in product(ALPHABET, repeat=3)], len(rows))
    codes = dict(zip(sorted(rows), names, strict=True))
    aliases = {v: k for k, v in codes.items()}
    calls: list[Row] = []

    def add(measure: str, groups: list[list[str]], targets: list[str]) -> None:
        for g in [*groups, targets]:
            rng.shuffle(g)
        allowed = {x: [*targets, *(t for later in groups[i + 1:] for t in later)]
                   for i, g in enumerate(groups) for x in g}
        shown = [*allowed, *targets]
        rng.shuffle(shown)
        if len(shown) > calibrate.PER_CALL * len(SLOTS):
            raise ValueError("more crops than calibration cells")
        # Deal across the cards, then pad only the spare cells.
        prefix = "".join(rng.choices(ALPHABET, k=6))
        images = {}
        for n in range(calibrate.PER_CALL):
            slots = shown[n::calibrate.PER_CALL]
            images[f"{prefix}-{n + 1:02}.png"] = slots + ["-"] * (len(SLOTS) - len(slots))
        calls.append({"run": f"d2-{who}-{len(calls) + 1:02}", "prompt": f"prompt-{len(calls) + 1:02}.txt",
                      "measure": measure, "images": images, "groups": groups, "y": targets, "allowed": allowed})

    def kind(name: str) -> list[str]:
        return [code for k, code in codes.items() if rows[k]["kind"] == name]

    by_sign: dict[str, list[str]] = defaultdict(list)
    for code in kind("figure"):
        by_sign[rows[aliases[code]]["sign"]].append(code)
    bundles: list[list[list[str]]] = [[], [], []]
    signs = list(by_sign.values())
    rng.shuffle(signs)
    for group in sorted(signs, key=len, reverse=True):
        min(bundles, key=lambda bundle: sum(map(len, bundle))).append(group)
    rng.shuffle(bundles)
    for i, bundle in enumerate(bundles):
        rng.shuffle(bundle)
        add("M1", bundle, [c for g in bundles[(i + 1) % 3] for c in g])
    add("M2", [kind("plant_part")], kind("plant"))
    manifest = {"who": who, "seed": SEEDS[who], "aliases": aliases, "calls": calls}
    specified = Counter((x, y) for group in offered.values() for x, y in group)
    if Counter(p for c in calls for p in pairs(manifest, c)) != specified or set(specified.values()) != {1}:
        raise ValueError("calls must cover every offered pair once")
    return manifest


def picture(path: Path, source: Row) -> Image.Image:
    if path.name != source["file"] or path.is_symlink() or sha256(path) != source["sha256"]:
        raise ValueError("crop does not match D1")
    with Image.open(path) as im:
        rgb = im.convert("RGB")
        rgb.info.clear()
        if max(rgb.size) < calibrate.CELL:
            return ImageOps.contain(rgb, (calibrate.CELL, calibrate.CELL), Image.Resampling.LANCZOS)
        return crops.shrink(rgb, calibrate.CELL)


def prepare(who: str, folder: Path, rows: Rows, offered: Offers, source: Path, usable: Rows) -> Row:
    if rows.keys() != usable.keys() or any(v["kind"] != usable[k]["kind"] for k, v in rows.items()):
        raise ValueError("not the cleared crops")
    m = plan(who, rows, offered)
    folder.mkdir(parents=True)
    blank = Image.new("RGB", (calibrate.CELL, calibrate.CELL), calibrate.PAPER)
    for call in m["calls"]:
        for name, slots in call["images"].items():
            cuts = []
            for code in slots:
                if code == "-":
                    cuts.append(blank)
                else:
                    entry = usable[m["aliases"][code]]
                    cuts.append(picture(source / entry["file"], entry))
            calibrate.draw(cuts[0], cuts[1:]).save(folder / name)
        write_text(folder / call["prompt"], prompt(call))
    m["sha256"] = hash_inputs(folder)
    verify(folder, m)
    return m


def verify_files(folder: Path, hashes: dict[str, str]) -> None:
    if (folder.is_symlink() or any(p.is_symlink() or not p.is_file() for p in folder.iterdir())
            or hash_inputs(folder) != hashes):
        raise ValueError("packet differs from the allow-list")


def verify(folder: Path, m: Row) -> None:
    expected = {s for c in m["calls"] for s in (c["prompt"], *c["images"])}
    if set(m["sha256"]) != expected:
        raise ValueError("unexpected names in manifest")
    verify_files(folder, m["sha256"])
    for call in m["calls"]:
        if sha256(folder / call["prompt"]) != steps.digest(prompt(call)):
            raise ValueError("prompt changed")
