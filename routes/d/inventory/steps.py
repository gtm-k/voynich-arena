"""The steps after the boxes: what is asked of Astra, what is prepared for Fable, and what is made of the answers."""
from __future__ import annotations

import hashlib
import json
import random
import shutil
from collections import Counter
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from arena.audit import audit
from arena.core.files import sha256
from arena.core.ivtff import Page, read_pages
from arena.models import CallRecord, Outcome, finish, hash_inputs, now
from arena.models import usable as may_use
from routes.d.inventory import (
    calibrate,
    counts,
    crops,
    detect,
    eligible,
    identity,
    maskcheck,
    reads,
    repaint,
    spaces,
    twice,
)
from routes.d.inventory.calls import Job, stored_reply, stored_row
from routes.d.inventory.eligible import HIDDEN, NEIGHBOUR, NOT_COMPARED, PRACTICE, REPEATED, crop_file
from routes.d.inventory.mask import RING, Pixels, background, margin_of, mask_writing, pixel_box
from routes.d.inventory.photos import select, sheets

ROOT, OUT = detect.ROOT, detect.OUT
CROPS = OUT / "crops"             # ignored by git, like the next one
FABLE = OUT / "fable"
FABLE_B = OUT / "fable-b"         # calibration set b
MASKS = OUT / "fable-masks"       # the sheets of the mask check
# By round. mask-check-plan.json is the plan of an earlier round 1, which was cancelled: its calls failed the audit.
MASK_PLAN = {1: "mask-1-plan.json", 2: "mask-2-plan.json"}
CALIBRATION_SEED, SEED_B, SHEET_SEED = 61, 63, {1: 64, 2: 65}
PLAN = {"a": "calibration-plan.json", "b": "calibration-b-plan.json"}
NAME = {"a": "calibration", "b": "calibration-b"}
TRIES = 500
WORK_ASTRA = "Run no command and open no file."
# The audit judges the code of a REPL call too, and takes the words of a loop for paths. So no loop and no variable.
WORK_FABLE = """Your images are the files listed here. Open each of them with the Read tool: one Read call for each \
file, with its full path written out exactly as it stands here. Use no loop, no variable, no function and no \
other code. If your Read tool is called from a script, the script holds only lines such as \
await Read({{file_path: "FULL PATH"}}); and at most five of them. \
Open no other file. Do not list or search any folder, and run no other command.
{paths}
"""


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def load(name: str) -> Any:
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def save(name: str, data: Any) -> None:
    (OUT / name).write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")


def text_pages() -> list[Page]:
    return read_pages(ROOT / "data/open/text/ZL3b-n.txt")


def collect() -> dict[str, Any]:
    plan = load("plan-all.json")
    found, missing = detect.collect(plan, {run: stored_reply(OUT, run) for run in plan})
    save("boxes.json", found)
    return {"photos": len(found), "missing": missing}


def masked_photo(name: str, photos: Path, found: dict[str, Any]) -> Pixels:
    photo = crops.read_photo(photos / f"{name}.jpg")
    return mask_writing(photo, [d["box"] for d in found[name]["writing"]])[0]


# Step 3: calibration

def build_calibration(photos: Path) -> dict[str, Any]:
    """Write the images of the 60 trials of set a. The plan is drawn once; later runs draw the same trials again."""
    found, rows = load("boxes.json"), load("crop_map.json")["crops"]
    if (OUT / PLAN["a"]).exists():
        trials = load(PLAN["a"])["trials"]
    else:
        looks = {}
        for r in rows:
            with Image.open(CROPS / f"{r['id']}.png") as im:
                looks[r["id"]] = calibrate.look(im)
        trials = calibrate.plan(rows, {p.name: p.pages for p in select(ROOT)}, looks, CALIBRATION_SEED)
    entry = {r["id"]: r["photo"] for r in rows}
    names = {entry[i] for t in trials for i in [t["query"], *t["candidates"]]}
    calibrate.build(trials, rows, {n: masked_photo(n, photos, found) for n in sorted(names)}, FABLE, CALIBRATION_SEED)
    keep_plan("a", CALIBRATION_SEED, trials, FABLE)
    return {"trials": len(trials), "by_truth": dict(Counter(t["truth"] for t in trials))}


def keep_plan(which: str, seed: int, trials: list[dict[str, Any]], place: Path) -> None:
    folders = [f"{NAME[which]}-{k + 1}" for k in range(-(-len(trials) // calibrate.PER_CALL))]
    calibrate.save_plan(OUT / PLAN[which], seed, trials, picture_hashes(place, folders))


def objects(which: str) -> set[str]:
    """Ids of all drawings that a set shows, as a query or as a candidate."""
    return eligible.objects(load(PLAN[which]))


def patch_colours(photo: Pixels, writing: Sequence[Sequence[float]], box: Sequence[int]) -> list[Pixels]:
    """Colours of the patches in a crop; if it has none, of the patch nearest to it."""
    h, w = photo.shape[:2]
    ring = max(2, round(RING * h))              # box, margin and ring as in mask_writing: the same colour
    near = []
    for b in writing:
        x0, y0, x1, y1 = p = pixel_box(b, w, h, margin_of(b, w, h))
        gap = max(0, box[0] - x1, x0 - box[2]) + max(0, box[1] - y1, y0 - box[3])
        near.append((gap, p))
    least = min(g for g, _ in near)
    return [background(photo, p, ring) for g, p in near if g == least]


def build_calibration_b(photos: Path) -> dict[str, Any]:
    """Set b, from drawings that set a has used up already, so that it takes nothing more from phase 7.

    Like set a, it is drawn once. A new calibration needs a name of its own, and so gets run ids of its own.
    """
    found, every = load("boxes.json"), load("crop_map.json")["crops"]
    rows = [r for r in every if r["id"] in objects("a")]
    masked: dict[str, Pixels] = {}
    paints: dict[str, list[Pixels]] = {}
    mean: dict[str, Any] = {}
    for name in sorted({r["photo"] for r in rows}):
        photo = crops.read_photo(photos / f"{name}.jpg")
        writing = [d["box"] for d in found[name]["writing"]]
        masked[name] = mask_writing(photo, writing)[0]
        own = {r["id"]: patch_colours(photo, writing, r["pixels"]) for r in rows if r["photo"] == name}
        paints |= own
        mean[name] = np.mean([c for colours in own.values() for c in colours], axis=0)
    trials = (load(PLAN["b"])["trials"] if (OUT / PLAN["b"]).exists() else
              calibrate.plan_hard(rows, {p.name: p.pages for p in select(ROOT)}, mean, SEED_B))
    calibrate.build(trials, rows, masked, FABLE_B, SEED_B, NAME["b"], paints)
    keep_plan("b", SEED_B, trials, FABLE_B)
    write_prompts()
    near = [t for t in trials if t["truth"] == "near"]
    return {"trials": len(trials), "near_misses_from_the_same_photo": sum(t["wrong_from_same_photo"] for t in near),
            "near_misses": len(near) * calibrate.CANDIDATES}


def calibration_calls(which: str = "a") -> list[tuple[str, int]]:
    """Folder name and number of images of each call."""
    n = len(load(PLAN[which])["trials"])
    return [(f"{NAME[which]}-{k + 1}", min(calibrate.PER_CALL, n - k * calibrate.PER_CALL))
            for k in range((n + calibrate.PER_CALL - 1) // calibrate.PER_CALL)]


def calibration_jobs(which: str = "a") -> list[Job]:
    def job(name: str, count: int) -> Job:
        def fill(folder: Path) -> list[str]:
            files = sorted(((FABLE if which == "a" else FABLE_B) / name).glob("image_*.png"))
            if len(files) != count:
                raise ValueError(f"{name}: {len(files)} images, not {count}")
            for f in files:
                shutil.copyfile(f, folder / f.name)
            return [f.name for f in files]
        return Job(name, "calibration", calibrate.PROMPT.format(count=count, work=WORK_ASTRA), calibrate.schema(count),
                   fill)
    return [job(*c) for c in calibration_calls(which)]


def judged(run: str, name: str, pictures: dict[str, str], place: Path | None) -> set[str]:
    """Files of a call whose answers count: the picture is still the one that was judged, and the model opened it.

    "place" is given for Fable, which opens the files itself. Astra gets them attached.
    """
    if (row := stored_row(OUT, run)) is None:
        return set()
    same = {f for f, h in row["input_sha256"].items() if pictures.get(f"{name}/{f}") == h}
    return same & reads.of_run(OUT, run, place / name) if place else same


def score_calibration(prefix: str = "", which: str = "a") -> dict[str, Any]:
    """Counts for one model. An image that was not judged, or has changed since, has no answer."""
    plan = load(PLAN[which])
    trials = plan["trials"]
    answers: list[int | None] = []
    missing: list[str] = []
    for name, n in calibration_calls(which):
        run = prefix + name
        data = stored_reply(OUT, run)
        if data is None or [t["image"] for t in data["trials"]] != list(range(1, n + 1)):
            missing.append(run)
            answers += [None] * n
            continue
        files = judged(run, name, plan["pictures"], (FABLE if which == "a" else FABLE_B) if prefix else None)
        answers += [t["match"] if f"image_{t['image']:02d}.png" in files else None for t in data["trials"]]
    return {**calibrate.score(trials, answers), "missing_calls": missing}


def score_both(prefix: str = "") -> dict[str, Any]:
    """Set a is the easy screen. Only set b decides whether the model qualifies."""
    b = score_calibration(prefix, "b")
    # The six calls of set a for Fable did not pass the audit and are not repeated.
    return {"easy_screen_a": "not scored" if prefix else score_calibration(), "set_b": b, "qualified": b["qualified"]}


# Step 4: mask check

def build_mask_check(photos: Path, number: int = 1) -> dict[str, int]:
    """Sheets of crops, and ten copies of other crops with planted glyphs.

    Round 1 holds all crops that phase 7 may use. Round 2 holds the ones that were painted again, and plants its glyphs
    on crops that round 1 found clean, so that a hit there is due to the planted glyphs.
    The plan of a round is drawn once. If the crops have changed since, this stops: that needs a new round.
    """
    rng = random.Random(SHEET_SEED[number])
    found, data = load("boxes.json"), load("crop_map.json")
    every = [r for r in data["crops"] if r["kind"] in crops.LATER]
    rows = every if number == 1 else load("crop_map-2.json")["crops"]
    clean = set(score_mask_check(1)["usable"]) if number == 2 else {r["id"] for r in every}
    made_here: dict[str, Image.Image] = {}

    def picture(ident: str) -> Image.Image:
        if ident in made_here:
            return made_here[ident]
        with Image.open(CROPS / crop_file(ident, number)) as im:
            return im.convert("RGB")
    labels = [(r, d["box"]) for r in sorted({r["photo"] for r in every if r["kind"] == "plant_part"})
              for d in found[r]["writing"] if d["kind"] == "label" and 0.01 < d["box"][3] - d["box"][1] < 0.04]
    items = [{"id": r["id"], "kind": r["kind"], "planted": False, "crop_sha256": r["sha256"]} for r in rows]
    for n, kind in enumerate(maskcheck.PLANT_KINDS):
        base = rng.choice([r for r in every if r["kind"] == kind and min(_size(r)) > 250 and r["id"] in clean])
        for _ in range(TRIES):                  # a label that is too faint is passed over
            if made := _planted(base, *rng.choice(labels), photos, found, rng, number > 1):
                break
        else:
            raise ValueError(f"no label with clear ink fits into {base['id']}")
        planted, at, source = made
        ident = crops.crop_id(data["seed"], f"planted-{number}", kind, [n])
        made_here[ident] = crops.shrink(planted, crops.LONGEST.get(kind, crops.LONGEST_OTHER))
        items.append({"id": ident, "kind": kind, "planted": True, "base": base["id"], "from": source, "at": at})
    places = maskcheck.layout(items, SHEET_SEED[number], f"mask-{number}")
    if (OUT / MASK_PLAN[number]).exists() and load(MASK_PLAN[number])["places"] != json.loads(json.dumps(places)):
        raise ValueError(f"the crops are not those of mask round {number}: start a new round")
    sheets = maskcheck.write_sheets(places, picture, MASKS)
    save(MASK_PLAN[number], {"sheets": sheets, "pictures": picture_hashes(MASKS, sheets), "places": places})
    return sheets


def picture_hashes(place: Path, folders: Iterable[str]) -> dict[str, str]:
    """SHA-256 of every picture, by folder and name: what a judgment is about."""
    return {f"{name}/{f.name}": sha256(f) for name in folders for f in sorted((place / name).glob("*.png"))}


def _size(row: dict[str, Any]) -> tuple[int, int]:
    x0, y0, x1, y1 = row["pixels"]
    return x1 - x0, y1 - y0


def _planted(base: dict[str, Any], source: str, box: Sequence[float], photos: Path, found: dict[str, Any],
             rng: random.Random, plain: bool) -> tuple[Image.Image, list[int], str] | None:
    """A copy of a crop at full size with real ink on a light place, the place in pixels, and the ink's photo.

    "plain" refuses ink that stands on paint. Round 1 was drawn before that rule.
    """
    x0, y0, x1, y1 = base["pixels"]
    crop = masked_photo(base["photo"], photos, found)[y0:y1, x0:x1]
    photo = crops.read_photo(photos / f"{source}.jpg")
    patch = maskcheck.ink_patch(photo, pixel_box(box, photo.shape[1], photo.shape[0]), rng.uniform(0.7, 1.0))
    patch = patch[:, :max(8, int(crop.shape[1] * 0.8))]
    if not maskcheck.visible(patch) or plain and not maskcheck.plain(patch):
        return None
    h, w = patch.shape[:2]
    best, place = -1.0, (0, 0)
    for _ in range(40):
        x, y = rng.randint(0, crop.shape[1] - w), rng.randint(0, crop.shape[0] - h)
        light = float(crop[y:y + h, x:x + w].mean())
        if light > best:
            best, place = light, (x, y)
        if light > 150:
            break
    return Image.fromarray(maskcheck.plant(crop, patch, place)), [*place, w, h], source


def score_mask_check(number: int = 1) -> dict[str, Any]:
    plan = load(MASK_PLAN[number])
    seen: dict[tuple[str, int, int], bool] = {}
    for folder in plan["sheets"]:
        run = f"fable-{folder}"
        files = judged(run, folder, plan["pictures"], MASKS)
        seen |= maskcheck.answers(plan["places"], folder, stored_reply(OUT, run), files)
    return maskcheck.verdict(plan["places"], seen)


# Second round: paint the writing that was missed, and check again

def repaint_groups() -> dict[str, list[str]]:
    """Run id -> crops. Left out are crops that phase 7 cannot use in any case."""
    if (OUT / "repaint-plan.json").exists():
        kept: dict[str, list[str]] = load("repaint-plan.json")
        return kept
    flagged, trial = set(score_mask_check(1)["dropped_writing"]), objects("a") | objects("b")
    ids = [r["id"] for r in load("crop_map.json")["crops"]
           if r["id"] in flagged - trial and r["masked_share"] <= HIDDEN]
    size = repaint.PER_CALL
    groups = {f"repaint-{k // size + 1:02d}": ids[k:k + size] for k in range(0, len(ids), size)}
    save("repaint-plan.json", groups)
    return groups


def repaint_jobs(photos: Path) -> list[Job]:
    found, entry = load("boxes.json"), {r["id"]: r for r in load("crop_map.json")["crops"]}

    def job(run: str, ids: list[str]) -> Job:
        def fill(folder: Path) -> list[str]:
            names = []
            for k, ident in enumerate(ids):
                r = entry[ident]
                x0, y0, x1, y1 = r["pixels"]
                photo = crops.read_photo(photos / f"{r['photo']}.jpg")
                masked = masked_photo(r["photo"], photos, found)[y0:y1, x0:x1]
                names += [f"image_{2 * k + 1}.png", f"image_{2 * k + 2}.png"]
                Image.fromarray(masked).save(folder / names[-2])
                repaint.surroundings(photo, r["pixels"]).save(folder / names[-1])
            return names
        prompt = repaint.PROMPT.format(count=len(ids), images=2 * len(ids))
        return Job(run, "repaint", prompt, repaint.schema(len(ids)), fill)
    return [job(*g) for g in repaint_groups().items()]


def paint_again(photos: Path) -> dict[str, Any]:
    """boxes-2.json and crop_map-2.json: the crops again, with the writing painted that Astra found in them.

    A crop keeps its id; its file gets "-2". A crop whose call has no usable reply is named and not made.
    """
    found, entry = load("boxes.json"), {r["id"]: r for r in load("crop_map.json")["crops"]}
    groups = repaint_groups()
    added, missing = repaint.added(groups, {run: stored_reply(OUT, run) for run in groups}, entry,
                                   lambda name: _photo_size(photos, name))
    rows = []
    for name in sorted({entry[i]["photo"] for i in added}):
        here = [entry[i] for i in added if entry[i]["photo"] == name]
        writing = [d["box"] for d in found[name]["writing"]] + [b for r in here for b in added[r["id"]]]
        masked, painted = mask_writing(crops.read_photo(photos / f"{name}.jpg"), writing)
        for r in here:
            x0, y0, x1, y1 = r["pixels"]
            file = CROPS / crop_file(r["id"], 2)
            longest = crops.LONGEST.get(r["kind"], crops.LONGEST_OTHER)
            crops.shrink(Image.fromarray(masked[y0:y1, x0:x1]), longest).save(file)
            rows.append({**r, "masked_share": round(float(painted[y0:y1, x0:x1].mean()), 4), "sha256": sha256(file)})
    save("boxes-2.json", added)
    save("crop_map-2.json", {"crops": sorted(rows, key=lambda r: str(r["id"]))})
    return {"crops": len(rows), "with_new_boxes": sum(bool(b) for b in added.values()),
            "new_boxes": sum(map(len, added.values())), "without_usable_reply": missing}


def _photo_size(photos: Path, name: str) -> tuple[int, int]:
    with Image.open(photos / f"{name}.jpg") as im:
        return im.size


def exposed_writing(rows: Sequence[identity.Row], repainted: set[str], photos: Path) -> set[str]:
    added = load("boxes-2.json") if (OUT / "boxes-2.json").exists() else {}
    return eligible.exposed_writing(rows, repainted, load("boxes.json"), added, lambda name: _photo_size(photos, name))


def compare_photos(photos: Path) -> int:
    """Repeat the comparison on the same pool, before the final visual exclusions."""
    got = load("usable_crops.json")
    after_boxes = {NOT_COMPARED, REPEATED, PRACTICE, NEIGHBOUR}
    ask = {*got["usable"], *(i for i, why in got["dropped"].items() if set(why) <= after_boxes)}
    rows = [r for r in load("crop_map.json")["crops"] if r["id"] in ask]
    save("twice.json", twice.search(rows, [p.name for p in select(ROOT)], photos))
    return len(rows)


def _eligible(photos: Path, rows: eligible.Rows, got: dict[int, dict[str, Any]]) -> tuple[
        eligible.Usable, dict[str, list[str]], dict[str, str]]:
    exposed = exposed_writing(eligible.later_rows(rows), set(rows[2]), photos)
    near = load("twice.json")["crops"] if (OUT / "twice.json").exists() else {}
    return eligible.eligible(rows, got, {n: load(MASK_PLAN[n])["places"] for n in got}, objects("a") | objects("b"),
                             exposed, near)


def _apply_review(usable: eligible.Usable, dropped: dict[str, list[str]]) -> None:
    if usable:
        eligible.apply_review(usable, dropped, load("visual_exclusions.json"),
                              {p: sha256(OUT / p) for p in PLAN.values()})


def write_usable(photos: Path) -> dict[str, Any]:
    """Write the cleared pictures and the separate, program-only source map."""
    log = [json.loads(x) for x in (OUT / "calls.jsonl").read_text(encoding="utf-8").splitlines()]
    got = {n: score_mask_check(n) for n, plan in MASK_PLAN.items() if (OUT / plan).exists()}
    rows = {1: {r["id"]: r for r in load("crop_map.json")["crops"]},
            2: {r["id"]: r for r in load("crop_map-2.json")["crops"]} if 2 in got else {}}
    usable, dropped, same_object = _eligible(photos, rows, got)
    _apply_review(usable, dropped)
    data = eligible.record({r["model"] for r in log if r["role"] == "mask-check" and may_use(r)}, got, usable, dropped)
    table = counts.source_map({i: {**rows[1][i], "object": same_object[i]} for i in usable}, text_pages(),
                              select(ROOT), sheets(ROOT))
    save("usable_crops.json", data)
    save("usable_map.json", table)
    if (OUT / "counts.json").exists():
        save("counts.json", {**load("counts.json"), "for_matching": table["counts"]})
    return {**{k: v for k, v in data.items() if k not in ("usable", "dropped")}, "for_matching": table["counts"]}


# The calls that the orchestrator runs with Fable

def fable_tasks() -> dict[str, dict[str, Any]]:
    """Run id -> folder, prompt and schema. The prompt is complete."""
    out: dict[str, dict[str, Any]] = {}

    def add(role: str, folder: Path, names: list[str], prompt: str, schema: dict[str, Any]) -> None:
        work = WORK_FABLE.format(paths="\n".join(f"{folder.as_posix()}/{n}" for n in names))
        out[f"fable-{folder.name}"] = {"role": role, "folder": folder.as_posix(), "schema": schema,
                                       "prompt": prompt.format(count=len(names), work=work)}
    for name, n in calibration_calls("b") if (OUT / PLAN["b"]).exists() else []:
        add("calibration", FABLE_B / name, [f"image_{k + 1:02d}.png" for k in range(n)], calibrate.PROMPT,
            calibrate.schema(n))
    for plan in MASK_PLAN.values():
        for name, n in load(plan)["sheets"].items() if (OUT / plan).exists() else []:
            add("mask-check", MASKS / name, [f"sheet_{k + 1:02d}.png" for k in range(n)], maskcheck.PROMPT,
                maskcheck.schema(n))
    return out


def write_prompts() -> list[str]:
    tasks = fable_tasks()
    for run, t in tasks.items():
        (Path(t["folder"]).parent / f"{run}.prompt.txt").write_text(t["prompt"], encoding="utf-8", newline="\n")
    save("fable-tasks.json", {k: {"role": t["role"], "folder": Path(t["folder"]).relative_to(OUT).as_posix(),
                                  "prompt_sha256": digest(t["prompt"])}
                              for k, t in tasks.items()})
    return list(tasks)


def take_in(run_id: str, transcript: Path, start: str, attempt: int) -> Outcome:
    """Audit a finished Fable transcript, check its reply, and add the line to calls.jsonl.

    The copy of the transcript is ignored by git, because it can hold the images; its hash is in the record.
    """
    task = fable_tasks()[run_id]
    folder = Path(task["folder"])
    stem = f"{run_id}.{task['role']}.{attempt}"
    copy, reply_file = OUT / f"{stem}.claude.jsonl", OUT / f"{stem}.reply.txt"
    if copy.exists() or reply_file.exists():
        raise ValueError(f"{stem} is there already")
    shutil.copyfile(transcript, copy)
    reply = audit(copy, deny=None, allow=str(folder.resolve())).reply
    reply_file.write_bytes(reply.encode(errors="backslashreplace"))
    record = CallRecord(run_id, attempt, task["role"], "", digest(task["prompt"]),
                        hash_inputs(folder), start, now(), reply=reply_file.name)
    return finish(record, OUT, copy, reply, task["schema"], allow=folder)


# Step 5: counts

def count() -> dict[str, Any]:
    pages, found = text_pages(), load("boxes.json")
    got = counts.summary(pages, {p: Counter(d["kind"] for d in x["drawings"]) for p, x in sorted(found.items())})
    shown = {p.name: p.pages for p in select(ROOT) if p.name in found}
    got["photographed"] = counts.photographed(pages, shown, {p: Counter(d["kind"] for d in x["drawings"] + x["writing"])
                                                             for p, x in found.items()})
    if (OUT / "usable_map.json").exists():
        got["for_matching"] = load("usable_map.json")["counts"]
    save("counts.json", got)
    return {k: v for k, v in got.items() if not k.endswith(("_by_page", "_by_photo"))}


# Step 6: space audit

def space_groups() -> list[list[spaces.Chosen]]:
    chosen = spaces.choose(text_pages(), select(ROOT))
    return [chosen[k:k + spaces.PER_CALL] for k in range(0, len(chosen), spaces.PER_CALL)]


def space_jobs(photos: Path) -> list[Job]:
    found = load("boxes.json")

    def job(number: int, group: list[spaces.Chosen]) -> Job:
        def fill(folder: Path) -> list[str]:
            names = [f"image_{k}.jpg" for k in range(1, len(group) + 1)]
            for c, name in zip(group, names, strict=True):
                region = spaces.text_region(found[c.photo]["writing"])
                spaces.write_region(photos / f"{c.photo}.jpg", region, folder / name)
            return names
        return Job(f"spaces-{number:02d}", "spaces", spaces.prompt(group), spaces.schema(len(group)), fill)
    return [job(n, g) for n, g in enumerate(space_groups(), 1)]


def measure_spaces(inputs: Path) -> dict[str, Any]:
    rows = []
    for n, group in enumerate(space_groups(), 1):
        data = stored_reply(OUT, f"spaces-{n:02d}")
        for k, c in enumerate(group):
            if data is None or data["lines"][k]["image"] != k + 1:
                rows.append({"page": c.page, "line": c.num, "photo": c.photo, "ok": False, "gaps": [],
                             "reason": "no usable reply"})
                continue
            with Image.open(inputs / f"spaces-{n:02d}" / f"image_{k + 1}.jpg") as im:
                row = spaces.measure(c, data["lines"][k], im.size)
                if row["ok"]:
                    picture = np.asarray(im.convert("RGB"))
                    shares = spaces.ink_shares(picture, data["lines"][k], c.junctions)
                    row["ink_in_gaps"], row["ink_between_gaps"] = (round(x, 4) for x in shares)
                rows.append(row)
    got: dict[str, Any] = {"summary": spaces.summary(rows), "lines": rows}
    good = spaces.checked(rows)
    got["summary_of_checked_lines"] = spaces.summary(good)
    got["lines_that_fail_the_check"] = [f"{r['page']}.{r['line']}" for r in rows if r["ok"] and r not in good]
    save("spaces.json", got)
    return {k: v for k, v in got.items() if k != "lines"}
