"""Phase boundaries. The real join has one entry point and consumes a committed lock and power record."""
from __future__ import annotations

import json
import subprocess
from collections import Counter
from pathlib import Path

from arena.core.files import sha256, write_text
from arena.models import now
from routes.d.inventory import steps
from routes.d.match import cards, mapping, power, session, stats
from routes.d.match.common import MEASURES, SEEDS, Row, Rows, load, save
from routes.d.match.report import findings

MATCHERS = ("m1", "m2")
PREPARED = ["map.json", "offered.json", "README.md", "m1.json", "m2.json"]
FROZEN = [*PREPARED, "matches-m1.json", "matches-m2.json", "calls.jsonl"]


def committed(out: Path, names: list[str]) -> None:
    """Require tracked, clean inputs, including an actual HEAD copy of each result."""
    root = steps.ROOT
    paths = [(out / n).relative_to(root).as_posix() for n in names]
    for name in paths:
        got = subprocess.run(["git", "show", f"HEAD:{name}"], cwd=root, capture_output=True)
        if got.returncode or got.stdout != (root / name).read_bytes():
            raise ValueError(f"commit unchanged bytes of {name} before proceeding")
    status = subprocess.check_output(["git", "status", "--porcelain", "--", "routes/d/match", "routes/d/inventory",
                                      "arena", "data/sheets.csv", "data/image_pages.csv", "data/open/text/ZL3b-n.txt"],
                                     cwd=root)
    if status:
        raise ValueError(f"uncommitted code or sources: {status!r}")


def _released(value: str | Row) -> str:
    """An unchanged file has one digest. A release copy also records the original digest."""
    return value["released_sha256"] if isinstance(value, dict) else value


def sources(out: Path) -> Rows:
    data = load(out / "map.json")
    for path, digest in data.get("sources", {}).items():
        if sha256(steps.ROOT / path) != _released(digest):
            raise ValueError(f"changed input {path}")
    rows: Rows = data["crops"]
    if mapping.offer(rows) != load(out / "offered.json"):
        raise ValueError("offered pairs changed")
    return rows


def manifest(out: Path, who: str) -> Row:
    m = load(out / f"{who}.json")
    plan = cards.plan(who, sources(out), load(out / "offered.json"))
    if json.dumps({k: v for k, v in m.items() if k != "sha256"}) != json.dumps(plan):
        raise ValueError(f"packet plan changed for {who}")
    return m


def results(out: Path, base: Path) -> Rows:
    threads: set[str] = set()
    return {who: session.checked(out, base, manifest(out, who), threads) for who in MATCHERS}


def collect(out: Path, base: Path) -> None:
    committed(out, PREPARED)
    for who, answers in results(out, base).items():
        save(out / f"matches-{who}.json", answers)


def lock(out: Path) -> Row:
    # Include the imported scoring, rendering, parsing, and audit code as well as the D2 modules.
    root = steps.ROOT
    files = [p for folder in ("routes/d/match", "routes/d/inventory", "arena", "arena/core", "arena/judge")
             for p in sorted((root / folder).glob("*.py"))]
    code = {p.relative_to(root).as_posix(): sha256(p) for p in files}
    return {"sha256": {name: sha256(out / name) for name in FROZEN},
            "code": steps.digest(json.dumps(code, sort_keys=True)), "modules": code,
            "seeds": SEEDS, "seed_sha256": steps.digest(json.dumps(SEEDS, sort_keys=True)),
            "planting_sha256": code["routes/d/match/power.py"], "draws": stats.DRAWS, "simulations": power.RUNS}


def freeze(out: Path, base: Path) -> None:
    committed(out, PREPARED)
    if (out / "pre_join.json").exists():
        raise ValueError("pre_join.json exists")
    for who, answers in results(out, base).items():
        if load(out / f"matches-{who}.json") != answers:
            raise ValueError(f"{who} list differs from audited replies")
    save(out / "pre_join.json", lock(out))


def design(out: Path) -> tuple[Rows, stats.Design]:
    path = out / "pre_join.json"
    if not path.is_file():
        raise ValueError("missing pre_join.json")
    stored = load(path)
    stored["sha256"] = {key: _released(value) for key, value in stored["sha256"].items()}
    current = lock(out)
    for key, digest in current["sha256"].items():
        if stored["sha256"].get(key) != digest:
            raise ValueError(f"pre_join.json differs for {key}")
    if stored != current:
        raise ValueError("pre_join.json differs for code, seeds or planting")
    committed(out, [*FROZEN, "pre_join.json"])
    rows = sources(out)
    return rows, stats.select(rows, load(out / "offered.json"), load(out / "matches-m1.json")["pairs"],
                              load(out / "matches-m2.json")["pairs"])


def simulate(out: Path) -> None:
    rows, groups = design(out)
    dest = out / "power.json"
    if dest.exists():
        raise ValueError("power.json exists")
    result = power.simulate(rows, groups, mapping.catalog())
    save(dest, {"pre_join_sha256": sha256(out / "pre_join.json"), **result})


def real_inputs(rows: Rows, groups: stats.Design) -> tuple[dict[str, str], stats.Words]:
    pages = {p.name: p for p in mapping.catalog()[0]}
    labels = {}
    for m in MEASURES:
        for k in groups[m].labels(m):
            r = rows[k]
            page = pages[r["page"]]
            (line,) = [x for x in page.lines if f"{page.name}.{x.num}" == r["locus"]]
            s = mapping.label(line)
            if not s or (m == "M2" and len(s) < 4):
                raise ValueError("label eligibility changed")
            labels[k] = s
    targets = {rows[y]["page"] for _, y in groups["M2"].yes + groups["M2"].no}
    words = {p: mapping.paragraph(pages[p]) for p in sorted(targets)}
    if any(not w for w in words.values()):
        raise ValueError("paragraph eligibility changed")
    return labels, words


def join(out: Path) -> None:
    rows, groups = design(out)
    if not (out / "power.json").is_file():
        raise ValueError("missing power.json")
    committed(out, ["power.json"])
    simulations = load(out / "power.json")
    if _released(simulations["pre_join_sha256"]) != sha256(out / "pre_join.json"):
        raise ValueError("power belongs to a different lock")
    # A stopped run also leaves a record. Do not silently try another test.
    with (out / "join-start.json").open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"start": now(), "power_sha256": sha256(out / "power.json")}) + "\n")
    labels, words = real_inputs(rows, groups)
    result = stats.evaluate(rows, groups, labels, words, SEEDS["draws"])
    left, right = [load(out / f"matches-{who}.json")["pairs"] for who in MATCHERS]
    named = Counter((x, y) for group in (left, right) for x, y in group)
    votes = {}
    for m, pairs in load(out / "offered.json").items():
        counts = Counter(named[x, y] for x, y in pairs)
        votes[m] = {"both": counts[2], "one": counts[1], "neither": counts[0]}
    both = sorted(pair for pair, n in named.items() if n == 2)
    result.update(matches=both, votes=votes, tested_matches={m: groups[m].yes for m in MEASURES},
                  counts=load(out / "map.json")["counts"], seed=SEEDS["draws"],
                  opinion_of_the_other_model="not yet checked")
    save(out / "test.json", result)
    write_text(out / "findings.md", findings(result, simulations, rows))
