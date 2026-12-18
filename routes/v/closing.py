"""Close Route V from stored files. No packet root, photographs, Git or model calls."""

import json
from collections.abc import Collection
from fractions import Fraction
from pathlib import Path

from arena.core.files import sha256
from arena.core.ivtff import read_pages
from routes.v import flanks, recount, session
from routes.v.build import read
from routes.v.design import ROOT, Row

PIN = "2b9c18eff8978f576fd4401bf2545d671f65e9df"
OPINION = (
    "Fable (orchestrator), 17 December 2026: I recounted the layout totals from score-1b.json and the control signs "
    "of the last start pilot from the stored replies with code of my own. They agree with this record, apart from "
    "the four real strips, where I had counted 46 of 48 against another reference and accept 44. I agree with the "
    "layout conclusion within its stated limits and with the three closures. I did not look at the photographs of "
    "the 28 differing lines, so I have no opinion on that table."
)
# External finding, kept separate from the counts recoverable from the two decks.
REVIEW_PASSES = 318
REVIEW = {
    "source": "p15r7, finding 1 of the second Codex review (report unavailable)",
    "report_sha256": "803e7d602611f15759742b39a7581e7ecb0e9ce84db8fac404447d247306e156",
    "measure": "left sign width at grey below 200 divided by printed body height",
    "joint_passes_with_measure": REVIEW_PASSES,
}


def targets(root: Path, deck: Row) -> dict[str, str]:
    """Recover the key from the *detected* edges, never from a reader's sign guesses."""
    out = root / "results/v"
    items = read(out / "reader-pilot-2.json")["controls"]
    frozen = read(out / "reader-pilot-2.lock.json")["answers"]
    key = {}
    for code, (page, i) in deck["key"].items():
        mark = frozen[page]["marks"][i]
        (item,) = [x for x in items[page] if x["kind"] == "cross" and recount.matches([mark], [x])]
        key[code] = item["before"][-6:] + item["after"][:6]
    pages = read_pages(root / "data/open/text" / recount.TEXTS["ZL"])
    donor = next(p for p in pages if p.name == "f1r")
    lines = ["".join(line.words(comma="join")) for line in donor.lines if line.kind.startswith("P")]
    for code, (n, _, _, offset) in deck["format"].items():
        key[code] = lines[n - 1][offset - 6 : offset + 6]
    if any(len(s) != 12 for s in key.values()):
        raise ValueError("incomplete reference strip")
    return key


def tally(codes: Collection[str], key: dict[str, str], rows: Row) -> Row:
    correct = unknown = 0
    for code in codes:
        row = rows[code]
        observed = row["before"].rjust(6) + row["after"].ljust(6)
        unknown += observed.count("?")
        correct += sum(a == b and a != "?" for a, b in zip(observed, key[code], strict=True))
    total = len(codes) * 12
    return dict(correct=correct, unknown=unknown, wrong=total - correct - unknown, total=total)


def strip_reply(folder: Path, call: Row, entry: Row) -> tuple[Row, bool]:
    name = f"{call['run']}.flank.{entry['attempt']}.reply.txt"
    if entry["reply"] != name or not entry["audit"]["passed"]:
        raise ValueError("unexpected pilot evidence")
    raw = (folder / name).read_text(encoding="utf-8")
    try:
        return session.parse(call, raw), True
    except ValueError as exc:
        if str(exc) != "unclear flank requires question marks" or entry["faults"] != [str(exc)]:
            raise
    # Check the rest of the format on a copy. The original answer stays invalid.
    data = json.loads(raw)
    for row in data["rows"]:
        row["unclear"] = False
    return session.parse(call, json.dumps(data)), False


def recount_attempt(folder: Path, deck: Row, records: list[Row], key: dict[str, str], n: int) -> tuple[Row, Row]:
    """Count signs in every reply for diagnosis. Keep accepted answers separate by call."""
    rows: Row = {}
    accepted: Row = {}
    for call in deck["calls"]:
        run = call["run"]
        (entry,) = [r for r in records if r["run_id"] == run and r["attempt"] == n]
        answer, ok = strip_reply(folder, call, entry)
        if (entry["outcome"] == "ok") != ok or rows.keys() & answer.keys():
            raise ValueError("pilot log or strip identity mismatch")
        if ok:
            accepted[run] = answer
        rows.update(answer)
    if rows.keys() != key.keys():
        raise ValueError("incomplete pilot")
    real = sorted(deck["format"], key=lambda k: deck["format"][k][0])
    controls = tally(deck["key"], key, rows)
    counts = dict(
        attempt=n,
        controls=controls,
        control_percent=round(100 * controls["correct"] / controls["total"], 1),
        f1r=tally(real, key, rows),
        f1r_correct_by_line=[tally([k], key, rows)["correct"] for k in real],
    )
    return counts, accepted


def strict_score(out: Path, deck: Row, accepted: Row) -> Row:
    """Use the contract scorer with the same lost strips as session.replay after two failures."""
    plan = read(out / "reader-pilot-2.json")
    rows = flanks.geometry(plan, read(out / "reader-pilot-2.lock.json")["answers"])
    replies = {
        code: accepted.get(code, dict(id=code, lost=True, unclear=True, recognised=False))
        for code in (*deck["key"], *deck["format"])
    }
    score = flanks.evaluate(plan, rows, deck, replies, pilot=True)
    controls = dict(score["quality"])
    for field in ("correct_letters", "letters", "joined"):
        controls[field] = score["controls"][field]
    return {"pass": score["pass"], "controls": controls, "format": score["format"]}


def starts(root: Path) -> Row:
    out = root / "results/v"
    deck = read(out / "flank-pilot.json")
    key = targets(root, deck)
    folder = out / "runs/flank-pilot"
    records = session.records(folder)
    if len(records) != 2 * len(deck["calls"]):
        raise ValueError("incomplete pilot")
    attempts = []
    valid = {}
    accepted: Row = {}
    for n in (1, 2):
        counts, answers = recount_attempt(folder, deck, records, key, n)
        attempts.append(counts)
        for run, answer in answers.items():
            valid[run] = n
            accepted.update(answer)
    return dict(
        status="closed after the only contract 2 pilot",
        opinion_of_the_other_model="agree",
        reviewed=PIN,
        contract_1_correct=[
            read(out / f"reader-pilot{s}-score.json")["controls"]["correct_letters"] for s in ("", "-2")
        ],
        main_ran=False,
        calls=len(deck["calls"]),
        attempts=len(records),
        valid_calls=len(valid),
        failed_calls=len(deck["calls"]) - len(valid),
        valid_attempts=valid,
        valid_answer_all_unknown=bool(accepted)
        and all(r["before"] + r["after"] == "?" * 12 for r in accepted.values()),
        rejection="unclear true with named signs",
        instruction="If unsure set unclear true.",
        format_rule="unclear requires twelve question marks",
        required=0.94,
        f1r_scored=False,
        strict=strict_score(out, deck, accepted),
        ignoring_unclear=attempts,
    )


def inverse_orders(deck: Row, width: int, count: int) -> list[float]:
    """The declared boxes corroborate the reviewer's raster check. Give ties half credit."""

    def measure(code: str) -> Fraction:
        truth = deck["sites"][code]["truth"]
        x, _, right, _ = truth["boxes"][0]
        pixels = round(right * width / 10000) - round(x * width / 10000)
        return Fraction(pixels, truth["body"])

    votes = 0
    for a, b in deck["controls"][:count]:
        if deck["sites"][a]["truth"]["gap"] >= deck["sites"][b]["truth"]["gap"]:
            raise ValueError("expected smaller gap first")
        delta = measure(a) - measure(b)
        votes += 2 if delta > 0 else int(delta == 0)
    return [votes / 2 if votes % 2 else votes // 2, count]


def gaps(root: Path) -> Row:
    out = root / "results/v"
    pilot, main = read(out / "gap-pilot.json"), read(out / "gap-locations.json")
    pages = read(root / "data/yale-manifest.json")["items"]
    (source,) = [p for p in pages if p["label"].get("none") == ["1r"]]
    width = source["width"] + 2 * 70  # The stored strip has two 70-pixel gutters.
    sim = read(out / "gap-operating.json")
    return dict(
        status="closed before contract 2 calls",
        opinion_of_the_other_model="agree",
        original_opinion_of_the_other_model=read(out / "score-3.json")["opinion_of_the_other_model"],
        reason="alternative cue veto after final repair",
        contract_1_sites_found=[read(out / f"pilot{s}-score.json")["by_test"]["3"]["found"] for s in ("", "-2")],
        contract_2_calls=0,
        veto=0.75,
        basis="declared left boxes per body, ties count half",
        note=(
            "The pair scores use the declared left box widths per printed body height, with half credit for ties. "
            "The raster measure at grey below 200 and the 318 of 20,000 joint passes come from review p15r7 "
            "and are not rebuilt here."
        ),
        inverse_orders=dict(
            pilot=inverse_orders(pilot, width, len(pilot["controls"])),
            primary=inverse_orders(main, width, 60),
            all=inverse_orders(main, width, len(main["controls"])),
        ),
        simulation_at_97_percent=dict(
            seed=sim["seed"],
            trials=sim["trials"],
            original_joint_passes=sim["97"]["joint"],
            original_percent=round(100 * sim["97"]["joint"] / sim["trials"], 1),
            review=dict(REVIEW, joint_percent=round(100 * REVIEW_PASSES / sim["trials"], 1)),
        ),
    )


def inputs(root: Path) -> dict[str, str]:
    out = root / "results/v"
    paths = [root / "data/sheets.csv", root / "data/yale-manifest.json"]
    paths.extend(root / "data/open/text" / name for name in recount.TEXTS.values())
    paths.extend(
        out / name
        for name in (
            "contract.md",
            "contract-2.md",
            "changes.md",
            "design.json",
            "reader.json",
            "reader.lock.json",
            "score-1b.json",
            "score-3.json",
            "reader-pilot-2.json",
            "reader-pilot-2.lock.json",
            "flank-pilot.json",
            "gap-pilot.json",
            "gap-locations.json",
            "gap-operating.json",
            "bands.json",
            "pilot-score.json",
            "pilot-2-score.json",
            "reader-pilot-score.json",
            "reader-pilot-2-score.json",
        )
    )
    for pattern in ("*/calls.jsonl", "*/*.reply.txt", "flank-pilot/*.request.txt", "flank-pilot/*.transcript.jsonl"):
        paths.extend((out / "runs").glob(pattern))
    # Preserve the original Windows order on case-sensitive filesystems too.
    paths.sort(key=lambda path: tuple(part.casefold() for part in path.parts))
    return {p.relative_to(root).as_posix(): sha256(p) for p in paths}


def collect(root: Path) -> Row:
    record, _ = collect_with_differences(root)
    return record


def collect_with_differences(root: Path) -> tuple[Row, list[tuple[str, int, int, int]]]:
    """Return the disputed rows from the same recount that supplies the closing totals."""
    out = root / "results/v"
    design = read(out / "design.json")
    score = read(out / "score-1b.json")
    check = recount.recount(root)
    pages = read(out / "reader.json")["pages"]
    originals = [p for p in pages.values() if not p["copy"]]
    layout = dict(
        status=score["status"],
        opinion_of_the_other_model="agree",
        original_opinion_of_the_other_model=score["opinion_of_the_other_model"],
        score="results/v/score-1b.json",
        pages=len(originals),
        sheets=len({p["sheet"] for p in originals}),
        recognised_pages=score["agreement"]["ZL"]["total"]["recognised"],
        controls=check["controls"],
        correct_control_items=sum(check["controls"][kind] for kind in ("cross", "miss", "blank")),
        offered_control_items=sum(score["controls"]["denominators"].values()),
        repeat=check["repeat"]["total"],
        repeat_pages=len(check["repeat"]["pages"]),
    )
    for name in recount.TEXTS:
        layout[name] = {k: check[name][k] for k in ("total", "sections", "incompatible")}
    power = design["2"]["operating"]["97"]
    record = dict(
        date="2026-12-17",
        route="V",
        status="closed",
        report="interim",
        opinion_of_the_other_model=OPINION,
        mask=design["1"]["status"],
        mask_opinion_of_the_other_model=design["1"]["opinion_of_the_other_model"],
        layout=layout,
        differences=dict(table="results/v/differences.md", opinion_of_the_other_model="not yet checked"),
        starts=starts(root),
        test_2=dict(
            status="stopped in design",
            opinion_of_the_other_model="agree",
            original_opinion_of_the_other_model=design["2"]["opinion_of_the_other_model"],
            reason=design["2"]["sentence"],
            powered_of_joint_passes_at_97_percent=[power["powered"], power["passed"]],
        ),
        test_3=gaps(root),
        sha256=inputs(root),
    )
    return record, [(page, i, a, z) for page, i, a, z in check["ZL"]["differences"]]


def close(check: bool = False) -> None:
    path = ROOT / "results/v/closing.json"
    result = collect(ROOT)
    data = (json.dumps(result, indent=1, allow_nan=False) + "\n").encode()
    if check or path.exists() or path.is_symlink():
        if path.is_symlink() or not path.is_file() or path.read_bytes() != data:
            raise ValueError("closing record replay failed")
        print("Route V closing record replayed.")
        return
    with path.open("xb") as f:
        f.write(data)
    print("Wrote results/v/closing.json.")
