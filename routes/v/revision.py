"""Last chance for starts and context. Historical layouts are inputs, never new jobs."""

import hashlib
import subprocess
from collections.abc import Callable
from pathlib import Path

from arena.core.files import sha256
from routes.v import decks, flanks, grading, pages, pilot, pipeline, prospects, reader, scoring, session
from routes.v.build import OUT, base, read, save
from routes.v.design import ROOT, Row

ARCHIVE = ("reader-pilot", "reader-pilot-2", "pilot", "pilot-2")
OLD_PIN = "e08229e99fdf814f8f9f033b5af0917a04fc7b71"
ANCHOR = "2b28df9c5de381156f5ef3d10c43ce07ba9c98882fe2556be34e7a1cdf9d8f4c"
STARTS = (
    "starts-operating.json",
    "flank-pilot.json",
    "reader-pilot-2.lock.json",
    "reader-pilot-2-score.json",
    "reader-pilot-2-score-start.json",
)
GAPS = ("gap-operating.json", "gap-pilot.json", "gap-locations.json")
STAGES = ("flank-pilot", "flanks", "gap-pilot", "gap-locations", "gap-grades")
COMMANDS = ["cut-flanks", "cut-gap-grades"] + [
    f"{verb}-{stage}"
    for stage in STAGES
    for verb in ("run", "freeze", "score")
    if (verb, stage) != ("score", "gap-locations")
]


def old_score(stage: str, answers: Row) -> None:
    plan = read(OUT / f"{stage}.json")
    bound = sha256(OUT / f"{stage}.lock.json")
    if stage.startswith("reader"):
        checks = reader.pilot_check(plan, answers)
        result = dict(controls=checks, sentence=reader.JOIN_FAIL, lock=bound)
        if checks["address_pass"] or not checks["pass"]:
            raise ValueError("unexpected original reader decision")
    else:
        result = dict(pilot.evaluate(plan, answers), lock=bound)
        if result["by_test"]["3"]["pass"]:
            raise ValueError("unexpected original gap decision")
    if result != read(OUT / f"{stage}-score.json") or not read(OUT / f"{stage}-score-start.json").get("started"):
        raise ValueError("archived score differs from audited replies")


def historical(stage: str) -> tuple[Row, Row]:
    """Bind the old module and preparation digests to the actual reviewed pilot lock.
    Recompute all mutable evidence from the run, including the full audited replies.
    """
    anchor = OUT / "reader-pilot-2.lock.json"
    if sha256(anchor) != ANCHOR:
        raise ValueError("changed historical anchor")
    old = read(anchor)["evidence"]
    if old["reviewed"] != OLD_PIN or stage not in (*ARCHIVE, "reader"):
        raise ValueError("unknown layout source")
    for name, digest in old["inputs"].items():
        if name in {"changes.md", "contract.md", "f90.md"}:
            # These notes carry later corrections or omit private references in the release.
            original = subprocess.check_output(["git", "show", f"{OLD_PIN}:results/v/{name}"], cwd=ROOT)
            actual = hashlib.sha256(original).hexdigest()
        else:
            actual = sha256(OUT / name)
        if actual != digest:
            raise ValueError("changed historical input")
    plan = read(OUT / f"{stage}.json")
    key = {"pilot": 0, "reader": 1}.get(stage, stage)
    calls = plan["calls"]
    data = session.checked(pipeline.jobs(key), base(), calls)
    proof = pipeline.evidence(key, OLD_PIN, [], calls)
    for k in ("inputs", "modules"):
        proof[k] = old[k]
    answers = pipeline.verify(OUT / f"{stage}.lock.json", proof, data)
    if stage != "reader":
        old_score(stage, answers)
    return plan, answers


def replay() -> None:
    pipeline.check_photo(read(OUT / "design.json"), "004_1r.jpg")
    for stage in ARCHIVE:
        historical(stage)
        print(stage, "replayed")


def store(name: str, record: Row) -> None:
    """A new packet root can reproduce a reviewed manifest, never replace it."""
    path = OUT / name
    if path.exists():
        if path.is_symlink() or read(path) != record:
            raise ValueError(f"changed prepared manifest {name}")
    else:
        save(path, record)


def prepare(starts_only: bool = False) -> None:
    """Offline only. Rebuild the archived attachments for verification in a fresh external root."""
    folder = base()
    if folder.exists():
        raise ValueError("fresh revision destination required")
    manifest = read(OUT / "design.json")
    for test in ("1b",) if starts_only else ("1b", "3"):
        pipeline.check_photos(manifest, test)
    folder.mkdir(parents=True)
    for stage in (*ARCHIVE, "reader"):
        if starts_only and not stage.startswith("reader"):
            continue
        attempt = 2 if stage.endswith("-2") else 1
        old = (
            pages.prepare(folder, stage != "reader", attempt)
            if stage.startswith("reader")
            else pilot.prepare(folder, attempt)
        )
        if old != read(OUT / f"{stage}.json"):
            raise ValueError("historical packet mismatch")
    if starts_only:
        historical("reader-pilot")
    else:
        replay()
    plan, answers = historical(flanks.PILOT)
    store("flank-pilot.json", flanks.prepare(folder, plan, flanks.geometry(plan, answers), True))
    store("starts-operating.json", prospects.simulate(1, plan, read(OUT / "reader.json")))
    if starts_only:
        return
    small = decks.gap_pilot(folder)
    store("gap-pilot.json", small)
    main = decks.locations(folder)
    store("gap-locations.json", main)
    store("gap-operating.json", prospects.simulate(3, small, main))


def fixed(stage: str) -> tuple[str, ...]:
    return ("contract-2.md",) + (STARTS if stage.startswith("flank") else GAPS)


def root_checks(pin: str, stage: str) -> None:
    pipeline.committed([], pin, prepared=fixed(stage))
    starts = stage.startswith("flank")
    result = read(OUT / ("starts-operating.json" if starts else "gap-operating.json"))
    if not prospects.admit(result) or result["pass"] is not True:
        raise ValueError("stopped at design")
    manifest = read(OUT / "design.json")
    pipeline.check_photo(manifest, "004_1r.jpg")
    if not stage.endswith("-pilot"):
        pipeline.check_photos(manifest, "1b" if starts else "3")


def derived(stage: str, pin: str, cut: bool, make: Callable[[Path | None], Row]) -> Row:
    path = OUT / f"{stage}.json"
    if cut:
        if path.exists():
            raise ValueError("deck already cut")
        plan = make(base())
        save(path, plan)
    else:
        pipeline.committed([path.name], pin)
        plan = read(path)
        if make(None) != plan:
            raise ValueError("deck differs from frozen inputs")
    return plan


def audit(stage: str, pin: str, plan: Row, names: list[str], create: bool = False) -> Row:
    lock = OUT / f"{stage}.lock.json"
    pipeline.committed(names + ([] if create else [lock.name]), pin)
    calls = plan["calls"]
    rows = session.checked(pipeline.jobs(stage), base(), calls)
    proof = pipeline.evidence(stage, pin, [*fixed(stage), *names], calls)
    if create:
        pipeline.freeze(lock, proof, rows)
    return pipeline.verify(lock, proof, rows)


def layout(small: bool, pin: str) -> tuple[Row, Row]:
    source = flanks.PILOT if small else "reader"
    if not small:
        pipeline.committed(["reader.lock.json"], pin)
    plan, answers = historical(source)
    rows = flanks.geometry(plan, answers)
    # Layout alone determines whether strips may be cut. Never use the first readings.
    unknown = {k: dict(unclear=True, recognised=False) for k in range(sum(len(r["marks"]) for r in rows.values()))}
    key = dict(enumerate((k, i) for k, r in rows.items() for i in range(len(r["marks"]))))
    if not reader.control(plan["controls"], flanks.merge(rows, key, unknown))["pass"]:
        raise ValueError("layout control failed")
    return plan, rows


def score(stage: str, plan: Row, rows: Row, pin: str) -> Row:
    if stage.startswith("flank"):
        small = stage == "flank-pilot"
        return flanks.evaluate(*layout(small, pin), plan, rows, small)
    if stage == "gap-pilot":
        return pilot.evaluate(plan, rows)["by_test"]["3"]
    return scoring.evaluate(plan, rows)


def require_pass(stage: str, pin: str) -> list[str]:
    lock = f"{stage}.lock.json"
    paths = [lock, f"{stage}-score-start.json", f"{stage}-score.json"]
    pipeline.committed(paths, pin)
    plan = read(OUT / f"{stage}.json")
    rows = audit(stage, pin, plan, [])
    expected = dict(score(stage, plan, rows, pin), lock=sha256(OUT / lock))
    if not read(OUT / paths[1]).get("started") or read(OUT / paths[2]) != expected:
        raise ValueError("pilot summary differs from audited replies")
    if expected["pass"] is not True:
        raise ValueError("last pilot missed. This question is closed.")
    return paths


def step(action: str, pin: str) -> None:
    pipeline.require_open(OUT)
    if action not in COMMANDS:
        raise ValueError("unknown revision stage")
    verb, stage = action.split("-", 1)
    root_checks(pin, stage)
    lock = OUT / f"{stage}.lock.json"
    claim = OUT / f"{stage}-score-start.json"
    if claim.exists() or (OUT / f"{stage}-score.json").exists():
        raise ValueError("score already claimed")
    if verb in ("cut", "run", "freeze") and lock.exists():
        raise ValueError("replies frozen")
    names = []
    if not stage.endswith("-pilot"):
        names = require_pass("flank-pilot" if stage == "flanks" else "gap-pilot", pin)
    if stage == "flanks":
        source, marks = layout(False, pin)
        plan = derived(stage, pin, verb == "cut", lambda folder: flanks.prepare(folder, source, marks, False))
        names += ["reader.lock.json", "flanks.json"]
    elif stage == "gap-grades":
        loc = read(OUT / "gap-locations.json")
        answers = audit("gap-locations", pin, loc, names)
        plan = derived(stage, pin, verb == "cut", lambda folder: grading.plan(folder, loc, answers))
        names += ["gap-locations.lock.json", "gap-grades.json"]
        if "status" in plan or not plan["screen"]["pass"]:
            if verb == "cut":
                print(plan["sentence"])
                return
            raise ValueError("stopped before grading")
    else:
        plan = read(OUT / f"{stage}.json")
        if stage == "flank-pilot":
            source, marks = layout(True, pin)
            if flanks.prepare(None, source, marks, True) != plan:
                raise ValueError("pilot strips differ from frozen layout")
    if verb == "cut":
        print(len(plan["calls"]), "calls")
    elif verb == "run":
        session.run(pipeline.jobs(stage), base(), plan["calls"])
    elif verb == "freeze":
        audit(stage, pin, plan, names, True)
    else:
        rows = audit(stage, pin, plan, names)
        pipeline.claim(OUT, stage + "-")
        report = dict(score(stage, plan, rows, pin), lock=sha256(lock))
        save(OUT / f"{stage}-score.json", report)
        print(report["sentence"])
