"""Step 3: two sets of 60 trials with a known answer, made by code.

A trial shows a query drawing A and four numbered candidates. 20 trials hold a second, different cut of the query's
object among similar objects of its kind; in 20 all candidates are other objects of its kind (near misses); in 20
they are of another kind. Queries and candidates all go through the same kind of change in size, colour and turn.

Set a is an easy screen: both cuts of a match show the same patches of paint over the writing, so the patches alone can
give the answer. Set b decides who qualifies: every cut gets extra patches in the same colour at places of its own,
and near misses come from the same photo, or from photos with the nearest paint colour.
"""
from __future__ import annotations

import json
import random
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

from routes.d.inventory.mask import Pixels

KINDS = ("plant_part", "plant", "figure")
TRUTHS = ("same", "near", "none")
EACH, PER_CALL, CANDIDATES = 20, 10, 4
PAPER = (205, 190, 165)
CELL = 480
DECOY = (0.15, 0.30)              # share of a cut that the extra patches of set b cover
MOST_HIDDEN = 0.5                 # a query of set b is hidden by its masks at most so far
APART = 0.05                      # share of the smaller box that two objects of one photo may have in common
Entry = dict[str, Any]

PROMPT = """You get {count} images, attached in order: image 1 to image {count}. Each image shows one drawing \
marked A on the left and four candidate drawings marked 1 to 4 on the right. All are cut from photos of an old \
manuscript. Cuts differ in size, colour, turn, and in how much of the object they show; flat patches of one colour are \
painted over and mean nothing.

For each image: does one of the candidates show the same drawn object as A, that is the very same drawing on the same \
page, perhaps cut differently? Answer with its number, or with 0 if none of them does. A drawing that only looks \
similar is not the same object. 0 is a normal answer. A wrong number is worse than a 0.

Work only from the images. {work} Use no web search, start no other agent.

Answer with one JSON object and nothing else:
{{"trials": [{{"image": 1, "match": 0}}], "complete": true}}
"trials" has one entry for each image, in order. "complete": true is the last field.
"""


def schema(count: int) -> dict[str, Any]:
    return {"type": "object", "additionalProperties": False, "required": ["trials", "complete"], "properties": {
        "trials": {"type": "array", "minItems": count, "maxItems": count, "items": {
            "type": "object", "additionalProperties": False, "required": ["image", "match"], "properties": {
                "image": {"type": "integer", "minimum": 1, "maximum": count},
                "match": {"type": "integer", "minimum": 0, "maximum": CANDIDATES}}}},
        "complete": {"const": True}}}


def look(crop: Image.Image) -> np.ndarray[Any, np.dtype[np.float64]]:
    """A rough description: small colour picture and shape. Only used to pick near misses that look alike."""
    small = np.asarray(crop.convert("RGB").resize((8, 8)), dtype=np.float64).ravel() / 255
    return np.append(small, 2 * np.log(crop.width / crop.height))


def alter(im: Image.Image, rng: random.Random) -> Image.Image:
    """Change colour, size and turn a little. The drawing stays recognisable."""
    gains = [rng.uniform(0.85, 1.15) for _ in range(3)]
    im = Image.merge("RGB", [band.point([min(255, round(v * g)) for v in range(256)])
                             for band, g in zip(im.convert("RGB").split(), gains, strict=True)])
    im = ImageEnhance.Color(im).enhance(rng.uniform(0.6, 1.3))
    im = ImageEnhance.Brightness(im).enhance(rng.uniform(0.85, 1.12))
    im = im.rotate(rng.uniform(-14, 14), expand=True, fillcolor=PAPER, resample=Image.Resampling.BICUBIC)
    scale = rng.uniform(0.6, 0.97) * CELL / max(im.size)
    return im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.Resampling.LANCZOS)


def window(box: Sequence[int], kind: str, rng: random.Random, limit: tuple[int, int]) -> tuple[int, int, int, int]:
    """Another cut of the same object: one side loses a part, the other sides move a little."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    move = [rng.uniform(-0.06, 0.06) for _ in range(4)]
    # A plant loses its upper or lower part, as when a root is compared with a whole plant.
    side = rng.choice((1, 3)) if kind == "plant" else rng.randrange(4)
    move[side] = rng.uniform(0.3, 0.5) if kind == "plant" else rng.uniform(0.15, 0.3)
    return (max(0, round(x0 + move[0] * w)), max(0, round(y0 + move[1] * h)),
            min(limit[0], round(x1 - move[2] * w)), min(limit[1], round(y1 - move[3] * h)))


def draw(query: Image.Image, candidates: Sequence[Image.Image]) -> Image.Image:
    sheet = Image.new("RGB", (3 * CELL + 80, 2 * CELL + 60), PAPER)
    pen, font = ImageDraw.Draw(sheet), ImageFont.load_default(40)
    for n, (mark, im) in enumerate(zip("A1234", [query, *candidates], strict=True)):
        x, y = (20, 30 + CELL // 2) if n == 0 else (60 + CELL * (1 + (n - 1) % 2), 20 + (CELL + 20) * ((n - 1) // 2))
        sheet.paste(im, (x + (CELL - im.width) // 2, y + (CELL - im.height) // 2))
        pen.rectangle((x - 4, y - 4, x + CELL + 4, y + CELL + 4), outline=(0, 0, 0), width=2)
        pen.text((x + 8, y + 2), mark, fill=(0, 0, 0), font=font)
    return sheet


def plan(crops: Sequence[Entry], pages: dict[str, tuple[str, ...]], looks: dict[str, Any],
         seed: int) -> list[Entry]:
    """Choose query and candidates. Candidates never come from a photo that may show the query's page."""
    rng = random.Random(seed)
    by_kind = {k: [c for c in crops if c["kind"] == k] for k in KINDS}
    used: set[str] = set()
    out: list[Entry] = []
    for n in range(EACH * len(TRUTHS)):
        truth, kind = TRUTHS[n % 3], KINDS[(n // 3) % 3]
        query = rng.choice([c for c in by_kind[kind] if c["id"] not in used])
        used.add(query["id"])
        near = set(pages[query["photo"]])
        pool_kind = kind if truth != "none" else rng.choice([k for k in KINDS if k != kind])
        pool = [c for c in by_kind[pool_kind] if not near & set(pages[c["photo"]])]
        pool.sort(key=lambda c: float(np.linalg.norm(looks[c["id"]] - looks[query["id"]])))
        wrong = rng.sample(pool[:8], CANDIDATES - (truth == "same"))
        chosen = [*wrong, query] if truth == "same" else wrong
        rng.shuffle(chosen)
        out.append({"truth": truth, "kind": kind, "query": query["id"], "candidates": [c["id"] for c in chosen],
                    "match": [c["id"] for c in chosen].index(query["id"]) + 1 if truth == "same" else 0})
    rng.shuffle(out)
    return out


def apart(a: Sequence[int], b: Sequence[int]) -> bool:
    """Do two crops of one photo show different objects? Both boxes are widened as far as a cut can move."""
    (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = ((x0 - 0.06 * (x1 - x0), y0 - 0.06 * (y1 - y0),
                                                   x1 + 0.06 * (x1 - x0), y1 + 0.06 * (y1 - y0))
                                                  for x0, y0, x1, y1 in (a, b))
    shared = max(0.0, min(ax1, bx1) - max(ax0, bx0)) * max(0.0, min(ay1, by1) - max(ay0, by0))
    return shared <= APART * min((ax1 - ax0) * (ay1 - ay0), (bx1 - bx0) * (by1 - by0))


def plan_hard(crops: Sequence[Entry], pages: dict[str, tuple[str, ...]], paint: dict[str, Any],
              seed: int) -> list[Entry]:
    """Set b. "paint" is the mean colour of the patches of each photo.

    Wrong candidates come from the query's photo if it has others of the kind that lie apart from the query. The rest
    comes from the photos with the nearest paint colour that cannot show the query's page.
    """
    rng = random.Random(seed)
    used: set[str] = set()
    out: list[Entry] = []
    for n in range(EACH * len(TRUTHS)):
        truth, kind = TRUTHS[n % 3], KINDS[(n // 3) % 3]
        query = rng.choice([c for c in crops if c["kind"] == kind and c["id"] not in used
                            and c["masked_share"] <= MOST_HIDDEN])
        used.add(query["id"])
        own, need = set(pages[query["photo"]]), CANDIDATES - (truth == "same")
        wanted = [c for c in crops if (c["kind"] == kind) == (truth != "none") and c["id"] != query["id"]]
        here = [c for c in wanted if c["photo"] == query["photo"] and apart(c["pixels"], query["pixels"])]
        wrong = rng.sample(here, min(need, len(here)))
        there = [c for c in wanted if not own & set(pages[c["photo"]])]
        rng.shuffle(there)                      # so that objects of one photo do not stand in a fixed order
        there.sort(key=lambda c: float(np.linalg.norm(paint[c["photo"]] - paint[query["photo"]])))
        wrong += there[:need - len(wrong)]
        chosen = [*wrong, query] if truth == "same" else wrong
        rng.shuffle(chosen)
        out.append({"truth": truth, "kind": kind, "query": query["id"], "candidates": [c["id"] for c in chosen],
                    "match": [c["id"] for c in chosen].index(query["id"]) + 1 if truth == "same" else 0,
                    "wrong_from_same_photo": min(need, len(here))})
    rng.shuffle(out)
    return out


def decoys(cut: Pixels, colours: Sequence[Pixels], rng: random.Random) -> tuple[Pixels, float]:
    """The cut with extra patches over 15 to 30% of it, and the share that they cover."""
    h, w = cut.shape[:2]
    out, cover = cut.copy(), np.zeros((h, w), dtype=bool)
    target = rng.uniform(DECOY[0], DECOY[1] - 0.03)
    for _ in range(10_000):
        if cover.mean() >= target:
            break
        dw, dh = max(1, round(rng.uniform(0.12, 0.4) * w)), max(1, round(rng.uniform(0.06, 0.25) * h))
        x, y = rng.randint(0, w - dw), rng.randint(0, h - dh)
        more = cover.copy()
        more[y:y + dh, x:x + dw] = True
        if more.mean() <= DECOY[1]:
            cover = more
            out[y:y + dh, x:x + dw] = rng.choice(list(colours))
    return out, float(cover.mean())


def build(trials: Sequence[Entry], crops: Sequence[Entry], masked: dict[str, Pixels], target: Path, seed: int,
          name: str = "calibration", paints: dict[str, list[Pixels]] | None = None) -> None:
    """Write the trial images, in call folders of ten. Names hold only the place in the call.

    "paints" holds the patch colours for each crop. With it, every cut gets extra patches (set b).
    """
    entry = {c["id"]: c for c in crops}

    def picture(ident: str, rng: random.Random) -> Image.Image:
        c = entry[ident]
        photo = masked[c["photo"]]
        x0, y0, x1, y1 = window(c["pixels"], c["kind"], rng, (photo.shape[1], photo.shape[0]))
        cut = photo[y0:y1, x0:x1]
        if paints is not None:
            cut, _ = decoys(cut, paints[ident], rng)
        return alter(Image.fromarray(cut), rng)

    for n, t in enumerate(trials):
        rng = random.Random(f"{seed}:{n}")
        folder = target / f"{name}-{n // PER_CALL + 1}"
        folder.mkdir(parents=True, exist_ok=True)
        sheet = draw(picture(t["query"], rng), [picture(c, rng) for c in t["candidates"]])
        sheet.save(folder / f"image_{n % PER_CALL + 1:02d}.png")


def score(trials: Sequence[Entry], answers: Sequence[int | None]) -> Entry:
    """Precision: right numbers among all numbers given. Recall: right numbers among the trials with a match.

    None is a trial without an answer. With one of them the model does not qualify.
    """
    if len(trials) != len(answers):
        raise ValueError(f"{len(answers)} answers for {len(trials)} trials")
    given = [(t, a) for t, a in zip(trials, answers, strict=True) if a]
    right = sum(t["match"] == a for t, a in given)
    matches = sum(t["match"] > 0 for t in trials)
    precision = right / len(given) if given else None
    silent = sum(a is None for a in answers)
    return {"trials": len(trials), "no_answer": silent, "matches": matches, "answers_with_a_number": len(given),
            "right": right, "precision": precision, "recall": right / matches if matches else None,
            "false_by_truth": {k: sum(t["truth"] == k and t["match"] != a for t, a in given) for k in TRUTHS},
            "qualified": precision is not None and precision >= 0.70 and not silent}


def save_plan(path: Path, seed: int, trials: Sequence[Entry], pictures: dict[str, str]) -> None:
    """"pictures": SHA-256 of each trial image, so that an answer counts only for the image that was judged."""
    data = {"seed": seed, "pictures": pictures, "trials": list(trials)}
    path.write_text(json.dumps(data, indent=0) + "\n", encoding="utf-8", newline="\n")
