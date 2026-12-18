"""Phase boundaries for Step B. Require reviewed, committed inputs, then freeze before each join."""

from __future__ import annotations

import json
import re
import subprocess
from hashlib import sha256 as digest
from pathlib import Path

from arena.core.files import sha256
from arena.models import now
from routes.v import grading, pilot, reader, scoring, session, stats
from routes.v.build import OUT, base, read, save
from routes.v.design import PHOTOS, ROOT, Row, photos

SOURCES = [
    "arena",
    "routes/v",
    "routes/d/inventory",
    "routes/i",
    "routes/g",
    "data/sheets.csv",
    "data/image_pages.csv",
    "data/open/text/ZL3b-n.txt",
    "data/open/text/IT2a-n.txt",
]
PREPARED = [
    "contract.md",
    "changes.md",
    "bands.json",
    "pilot.json",
    "pilot-2.json",
    "reader-pilot-2.json",
    "reader-pilot.json",
    "reader.json",
    "design.json",
    "locations-2.json",
    "locations-3.json",
    "f90.md",
]


def committed(paths: list[str], pin: str, *, prepared: tuple[str, ...] = ()) -> None:
    """Same clean-source rule as D2, plus an explicit reviewed Step A ancestor."""

    def git(*args: str) -> bytes:
        return subprocess.check_output(["git", *args], cwd=ROOT)

    if not re.fullmatch("[0-9a-f]{40}", pin):
        raise ValueError("supply the reviewed Step A commit")
    git("merge-base", "--is-ancestor", pin, "HEAD")
    if git("status", "--porcelain", "--", *SOURCES) or git("diff", "--name-only", pin, "HEAD", "--", *SOURCES):
        raise ValueError("source changed since review")
    fixed = [*PREPARED, *prepared]
    for name in fixed + paths:
        path = OUT / name
        relative = path.relative_to(ROOT).as_posix()
        if (
            not path.is_file()
            or path.is_symlink()
            or git("show", f"{pin if name in fixed else 'HEAD'}:{relative}") != path.read_bytes()
        ):
            raise ValueError(f"commit unchanged {name}")


def freeze(path: Path, evidence: Row, data: Row) -> None:
    """Create-only snapshot. Preserve even technical failures in the log."""
    save(path, {"evidence": evidence, "answers": data})


def verify(path: Path, evidence: Row, data: Row) -> Row:
    frozen = read(path)
    if frozen != {"evidence": evidence, "answers": data}:
        raise ValueError("freeze no longer matches the audited evidence")
    answers: Row = frozen["answers"]
    return answers


def claim(out: Path, prefix: str = "") -> None:
    save(out / f"{prefix}score-start.json", {"started": now()})


def jobs(t: int | str) -> Path:
    return OUT / "runs" / str(t)


def evidence(t: int | str, pin: str, names: list[str], calls: list[Row]) -> Row:
    runs = {c["run"] for c in calls}
    rows = [r for r in session.records(jobs(t)) if r["run_id"] in runs]
    return {
        "reviewed": pin,
        "inputs": {n: sha256(OUT / n) for n in PREPARED + names},
        "review_files": {p.name: sha256(p) for p in jobs(t).glob("*.json") if p.name.split(".")[0] in runs},
        "records": digest(json.dumps(rows, sort_keys=True).encode()).hexdigest(),
        "modules": {
            p.relative_to(ROOT).as_posix(): sha256(p) for k in SOURCES for p in sorted((ROOT / k).rglob("*.py"))
        },
    }


def locked(t: int, pin: str, locations: Row, grade: Row | None, create: bool) -> Row:
    """Re-audit both sessions, then either freeze replies or check the committed freeze."""
    role = "grade" if grade else "locate"
    names = [f"locate-{t}.lock.json", f"grades-{t}.json"] if grade else []
    calls = locations["calls"] + (grade["calls"] if grade else [])
    path = OUT / f"{role}-{t}.lock.json"
    committed(names + ([] if create else [path.name]), pin)
    data = session.checked(jobs(t), base(), calls)
    proof = evidence(t, pin, names, calls)
    if create:
        freeze(path, proof, data)
    return verify(path, proof, data)


def gap_plan(pin: str, stage: str) -> Row:
    plan = read(OUT / f"{stage}.json")
    if stage == "pilot":
        return plan
    first = gap_result(pin, "pilot")
    failed = {k for k, value in first["by_test"].items() if not value["pass"]}
    if not failed:
        raise ValueError("no missed pilot")
    selected = {k: pairs for k, pairs in plan["by_test"].items() if k in failed}
    cards = {k for pairs in selected.values() for pair in pairs for k in pair[:2]}
    calls = [c for c in plan["calls"] if c["role"] == "locate" or set(c["tasks"]) <= cards]
    return dict(plan, by_test=selected, calls=calls)


def pilot_lock(pin: str, stage: str = "pilot", create: bool = False) -> Row:
    path = OUT / f"{stage}.lock.json"
    committed([] if create else [path.name], pin)
    # locations() reconstructs the four natural crops on both scoring and replay.
    check_photo(read(OUT / "design.json"), "004_1r.jpg")
    plan = gap_plan(pin, stage)
    key = 0 if stage == "pilot" else stage
    data = session.checked(jobs(key), base(), plan["calls"])
    proof = evidence(key, pin, [], plan["calls"])
    if create:
        freeze(path, proof, data)
    return verify(path, proof, data)


def gap_result(pin: str, stage: str) -> Row:
    path = OUT / f"{stage}-score.json"
    if not path.is_file():
        raise ValueError("pilot required")
    committed([path.name, f"{stage}-score-start.json"], pin)
    plan = gap_plan(pin, stage)
    rows = pilot_lock(pin) if stage == "pilot" else pilot_lock(pin, stage)
    expected = dict(pilot.evaluate(plan, rows), lock=sha256(OUT / f"{stage}.lock.json"))
    if read(path) != expected:
        raise ValueError("pilot summary differs from frozen answers")
    return expected


def before_main() -> None:
    if any(jobs(t).exists() for t in (1, 2, 3)):
        raise ValueError("second pilot must precede all main calls")


def b0(action: str, pin: str) -> None:
    """A missed width alone can use its preassigned second deck and shared anchors."""
    stage = "pilot-2" if action.endswith("-2") else "pilot"
    if stage == "pilot-2":
        before_main()
    plan = gap_plan(pin, stage)
    path = OUT / f"{stage}-score.json"
    lock = OUT / f"{stage}.lock.json"
    if action == stage:
        if lock.exists():
            raise ValueError("pilot frozen")
        session.run(jobs(0 if stage == "pilot" else stage), base(), plan["calls"])
    elif action == "freeze-" + stage:
        pilot_lock(pin, stage, True)
    elif action == "score-" + stage:
        data = pilot_lock(pin, stage)
        claim(OUT, stage + "-")
        report: Row = dict(pilot.evaluate(plan, data), lock=sha256(lock))
        save(path, report)
        for key, part in report["by_test"].items():
            if not part["pass"] and stage == "pilot-2":
                save(OUT / f"score-{key}.json", stats.verdict(int(key), "pilot failed"))
        print(report["sentence"])
    else:
        raise ValueError("unknown pilot step")


def require_pilot(pin: str, t: int = 2) -> None:
    for stage in ("pilot", "pilot-2"):
        report = gap_result(pin, stage)
        if report["by_test"].get(str(t), {}).get("pass") is True:
            return
    raise ValueError(stats.PILOT_FAIL)


def reader_lock(pin: str, stage: str, create: bool = False) -> Row:
    key = stage if stage.startswith("reader-pilot") else 1
    path = OUT / f"{stage}.lock.json"
    committed([] if create else [path.name], pin)
    calls = read(OUT / f"{stage}.json")["calls"]
    data = session.checked(jobs(key), base(), calls)
    proof = evidence(key, pin, [], calls)
    if create:
        freeze(path, proof, data)
    return verify(path, proof, data)


def checked_reader_pilot(pin: str, stage: str) -> Row:
    path = OUT / f"{stage}-score.json"
    if not path.is_file():
        raise ValueError("reader pilot required")
    committed([path.name, f"{stage}-score-start.json"], pin)
    data = reader_lock(pin, stage)
    check = reader.pilot_check(read(OUT / f"{stage}.json"), data)
    report = read(path)
    if report["lock"] != sha256(OUT / f"{stage}.lock.json") or report["controls"] != check:
        raise ValueError("reader pilot summary differs from frozen answers")
    return check


def require_reader(pin: str) -> Row:
    first = checked_reader_pilot(pin, "reader-pilot")
    if first["pass"] and first["address_pass"]:
        return dict(first, stage="reader-pilot")
    second = checked_reader_pilot(pin, "reader-pilot-2")
    if second["pass"]:
        return dict(second, stage="reader-pilot-2")
    if first["pass"]:
        return dict(first, stage="reader-pilot")
    raise ValueError(stats.PILOT_FAIL)


def reader_trial(action: str, pin: str, stage: str) -> None:
    previous: Row = {}
    if stage.endswith("-2"):
        before_main()
        previous = checked_reader_pilot(pin, "reader-pilot")
        if previous["pass"] and previous["address_pass"]:
            raise ValueError("reader pilot already passed")
    plan = read(OUT / f"{stage}.json")
    lock = OUT / f"{stage}.lock.json"
    if action == stage:
        if lock.exists():
            raise ValueError("reader frozen")
        session.run(jobs(stage), base(), plan["calls"])
    elif action == "freeze-" + stage:
        reader_lock(pin, stage, True)
    elif action == "score-" + stage:
        rows = reader_lock(pin, stage)
        claim(OUT, stage + "-")
        check = reader.pilot_check(plan, rows)
        selected = check if check["pass"] else previous
        if selected.get("pass"):
            sentence = "The pilot passed." if selected["address_pass"] else reader.JOIN_FAIL
        else:
            sentence = stats.PILOT_FAIL if previous else "The first layout pilot missed. Run the second pilot."
        save(OUT / f"{stage}-score.json", dict(controls=check, sentence=sentence, lock=sha256(lock)))
        if previous and not previous["pass"] and not check["pass"]:
            save(OUT / "score-1b.json", stats.verdict(1, "pilot failed"))
        print(sentence, check)
    else:
        raise ValueError("unknown reader pilot step")


def reader_step(action: str, pin: str, manifest: Row) -> None:
    if "reader-pilot" in action:
        reader_trial(action, pin, "reader-pilot-2" if action.endswith("-2") else "reader-pilot")
        return
    part = require_reader(pin)
    check_photos(manifest, "1b")
    plan = read(OUT / "reader.json")
    if (OUT / "1b-score-start.json").exists():
        raise ValueError("already started scoring")
    if action == "read":
        if (OUT / "reader.lock.json").exists():
            raise ValueError("reader frozen")
        session.run(jobs(1), base(), plan["calls"])
    elif action == "freeze-reader":
        reader_lock(pin, "reader", True)
    elif action == "score-reader":
        rows = reader_lock(pin, "reader")
        claim(OUT, "1b-")
        report = reader.evaluate(plan, rows, address_pass=part["address_pass"])
        report["pilot"] = sha256(OUT / f"{part['stage']}-score.json")
        report["lock"] = sha256(OUT / "reader.lock.json")
        save(OUT / "score-1b.json", report)
        print(report["sentence"], report.get("starts", {}).get("sentence", ""))
    else:
        raise ValueError("unknown reader step")


def check_photo(manifest: Row, name: str) -> None:
    path = PHOTOS / name
    if path.is_symlink() or not path.is_file() or sha256(path) != manifest["photos"][name]:
        raise ValueError("source photo changed or missing")


def check_photos(manifest: Row, key: str) -> None:
    if not manifest[key]["pass"] or "status" in manifest[key]:
        raise ValueError("stopped at design")
    allowed = set(photos().values())
    for name in manifest[key]["sources"]:
        if name not in allowed:
            raise ValueError("source photo changed")
        check_photo(manifest, name)


def require_open(out: Path) -> None:
    marker = out / "closing.json"
    if marker.exists() or marker.is_symlink():
        raise ValueError("Route V is closed. Use close-2 to replay the record.")


def step(action: str, t: int, pin: str) -> None:
    """Every live entry point requires the orchestrator's post-review pin."""
    require_open(OUT)
    committed([], pin)
    manifest = read(OUT / "design.json")
    if t == 0:
        b0(action, pin)
        return
    if t == 1:
        reader_step(action, pin, manifest)
        return
    require_pilot(pin, t)
    check_photos(manifest, str(t))
    loc = read(OUT / f"locations-{t}.json")
    grade_path = OUT / f"grades-{t}.json"
    if (OUT / f"{t}-score-start.json").exists():
        raise ValueError("already started scoring")
    if action == "locate":
        if (OUT / f"locate-{t}.lock.json").exists():
            raise ValueError("locations frozen")
        session.run(jobs(t), base(), loc["calls"])
        return
    if action == "freeze-locations":
        locked(t, pin, loc, None, True)
        return
    answers = locked(t, pin, loc, None, False)
    if action == "crops":
        if grade_path.exists():
            raise ValueError("crop plan exists")
        grade = grading.plan(base(), loc, answers)
        save(grade_path, grade)
        if "sentence" in grade:
            print(grade["sentence"])
        return
    finish(action, t, pin, loc, answers, grade_path)


def finish(action: str, t: int, pin: str, loc: Row, answers: Row, grade_path: Path) -> None:
    committed([grade_path.name], pin)
    grade = read(grade_path)
    if "status" in grade or not grade["screen"]["pass"]:
        raise ValueError("stopped before grading")
    if grading.plan(None, loc, answers) != grade:
        raise ValueError("grade key or images do not follow the frozen locations")
    if action == "grade":
        if (OUT / f"grade-{t}.lock.json").exists():
            raise ValueError("grades frozen")
        session.run(jobs(t), base(), grade["calls"])
    elif action == "freeze-grades":
        locked(t, pin, loc, grade, True)
    elif action == "score":
        replies = locked(t, pin, loc, grade, False)
        claim(OUT, f"{t}-")
        report = scoring.evaluate(grade, replies)
        save(OUT / f"score-{t}.json", report)
        print(report["sentence"])
        if "decisive" in report:
            print(
                report["decisive"],
                "decisive of",
                report["retained"],
                "retained,",
                report["informative"],
                "informative sheets, minimum p",
                report["minimum_p"],
            )
    else:
        raise ValueError("unknown stage")
