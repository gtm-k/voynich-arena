"""The solver guide and the attempt log agree with the recorded results."""

from __future__ import annotations

import hashlib
import inspect
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from types import ModuleType

from arena import lang
from arena.core.files import write_text
from arena.judge import keys, records, rule
from arena.judge.cell import cell_from
from arena.judge.status import CONTROL, RULE_BLIND, TRUE_KEY
from arena.report import collect, page, text
from arena.types import Line
from routes.b.cipher import KNOWN
from routes.f import run
from tests.report.test_report import take

ROOT = Path(__file__).resolve().parents[2]
GUIDE_MD = (ROOT / "GUIDE.md").read_text(encoding="utf-8")
DETAILS = (ROOT / "results/README.md").read_text(encoding="utf-8")
GUIDE = " ".join(GUIDE_MD.split())
PLAIN = " ".join((GUIDE_MD + "\n" + DETAILS).split())


def log_rows(readme: str) -> list[str]:
    """The table of the attempt log without its head."""
    table = readme.split("## Attempt log")[1].split("\n\n")[2]
    return table.splitlines()[2:]


def row_of(c: collect.CellResult) -> str:
    (_, now), (_, before) = page.by_rule(c)
    read = now["groups"][CONTROL]
    return (
        f"| {c.route} | {c.name} | {now['status']}; {read['hits']} of 20, 95% interval {read['interval'][0]:.2f} to "
        f"{read['interval'][1]:.2f} | {before['status']} | {'yes' if c.recomputed else 'no (licence)'} |"
    )


def test_the_attempt_log_has_one_row_for_each_run_with_its_stored_status() -> None:
    """One to one and in order, so a second run of a cell needs a second row, also with the same outcome."""
    got = take(ROOT)
    rows = log_rows(DETAILS)
    assert rows == [row_of(c) for c in got.cells]
    assert rows != [row_of(c) for c in (*got.cells, got.cells[0])]
    assert f"All {len(rows)} are complete, and none was stopped" in PLAIN and got.stopped == ()
    assert f"Across {len(rows)} completed tests" in GUIDE_MD
    now, first = zip(*(page.by_rule(c) for c in got.cells), strict=True)
    assert sum(part["status"] == "unspecific" for _, part in first) == 22
    perfect = [part["cell"] for _, part in now if part["groups"][CONTROL]["hits"] == 20]
    references = [cell["name"] for cell in perfect if cell["family"] == KNOWN]
    assert sorted(references) == ["known-italian", "known-latin"]
    assert len(perfect) - len(references) == 13
    assert sum(part["groups"][TRUE_KEY]["hits"] < 10 for _, part in now) == 6
    assert "false alarms in 22 cells" in GUIDE_MD
    assert "all 20 controls in 13 solver cells and 2 reference cells" in GUIDE
    assert ("no candidate and no lead" in PLAIN) == ("none under either rule" in page._found(got))


def test_the_attempt_log_explains_rule_blind_with_the_words_of_the_judge() -> None:
    blind = [now for c in take(ROOT).cells for _, now in page.by_rule(c)[:1] if now["status"] == "rule blind"]
    accepted = [str(p["groups"][TRUE_KEY]["hits"]) for p in blind]
    assert f'"rule blind": {RULE_BLIND}' in PLAIN
    assert f"in the order of the table, is {', '.join(accepted[:-1])} and {accepted[-1]} of 20" in PLAIN


def test_the_five_sentence_result_accounts_for_every_cell() -> None:
    cells = take(ROOT).cells
    remaining = [c for c in cells if (g := records.by_version(c.report)["2.2"]["groups"])[CONTROL]["hits"] < 20
                 and g[TRUE_KEY]["hits"] >= 10]
    assert len(remaining) == 5
    assert all(c.route == "a" and c.name.endswith("-hard") and
               records.by_version(c.report)["2.2"]["groups"][CONTROL]["hits"] == 0 for c in remaining)
    opening = GUIDE.split("## Result in five sentences")[1].split("## Paper")[0]
    assert "0 of 20 in the five hard-space cells of Route A" in opening


def test_the_results_guide_explains_the_two_keys() -> None:
    cell = next(c for c in take(ROOT).cells if c.name == "nomenclator-latin-37")
    groups = records.by_version(cell.report)["2.2"]["groups"]
    assert (groups[CONTROL]["hits"], groups[TRUE_KEY]["hits"]) == (1, 0)
    assert "A solver key can pass D when the true key does not" in " ".join(DETAILS.split())


def test_the_results_guide_dates_the_frozen_solver_api() -> None:
    path = "results/h/astra/submission/solver.py"
    assert "rule.PROPOSED" in (ROOT / path).read_text(encoding="utf-8")
    assert "arena/judge/rule.py" in records.read(ROOT / "results/h/kit.json")["files"]
    assert not hasattr(rule, "PROPOSED") and rule.OFFICIAL.name == "2.2"
    note = " ".join(DETAILS.split())
    for clue in (path, "rule.PROPOSED", "its own copy of `arena`", "fails", "rule.OFFICIAL"):
        assert clue in note


def test_the_results_guide_warns_about_machine_specific_reasons() -> None:
    assert "reason for an invalid run can include text from the machine and can differ between computers" in (
        " ".join(DETAILS.split())
    )


def test_the_guide_says_what_the_pilot_fixes() -> None:
    call = inspect.getsource(run.ask_astra)
    assert "model=" not in call and '"astra"' in call and "effort=EFFORT" in call
    assert "the call gives no model name, so Codex takes the one of its own configuration" in PLAIN


def test_the_guide_claims_no_more_than_the_report() -> None:
    assert GUIDE_MD.startswith(
        "# Voynich Arena: reference guide\n\nThis guide holds the detail behind the [front page](README.md).\n"
    )
    assert text.claims(GUIDE_MD) == []
    assert "proposed" not in GUIDE_MD and "owner has not decided" not in GUIDE_MD
    assert "status_rule" in GUIDE_MD and "after the results were known under both rules" in " ".join(GUIDE_MD.split())
    assert len(GUIDE_MD.split()) < 2500
    assert re.findall(r"^## (.*)", GUIDE_MD, re.M) == [
        "Result in five sentences", "Paper", "Install", "Check the results", "Quickstart for a new solver",
        "What is stored and what is missing", "Limits",
    ]
    opening = GUIDE_MD.split("## Result in five sentences")[1].split("## Paper")[0]
    assert len(re.findall(r"\.(?:\s|$)", opening)) == 5


def test_paper_and_report_instructions() -> None:
    paper = GUIDE.split("## Paper")[1].split("## Install")[0]
    assert len(re.findall(r"\.(?:\s|$)", paper)) == 3
    assert paper.strip().endswith(
        "Both systems state their agreement in the paper. The owner has chosen the repository address "
        "and has yet to approve the paper."
    )
    for phrase in ("(paper/paper.md)", "(paper/paper.html)"):
        assert phrase in paper
    assert "paper/" in GUIDE.split("## What is stored and what is missing")[1]
    build = " ".join(DETAILS.split("## Build the report")[1].split("###")[0].split())
    for phrase in ("same drive", "inside the checkout", "user name"):
        assert phrase in build


def test_the_guide_matches_the_route_v_closing_record() -> None:
    paragraph = GUIDE.split("**Route V, photographs.**")[1].split("The page list")[0]
    zl = records.read(ROOT / "results/v/closing.json")["layout"]["ZL"]["total"]
    assert re.findall(r"\b\d+\b", paragraph) == [
        str(zl["both"]), str(zl["either"]), str(zl["either"] - (zl["compared"] - zl["same_count"])),
    ]


def test_the_numbers_of_the_guide_come_from_stored_results() -> None:
    a, b = re.findall(r"[\d.]+%", page.judged_shares(ROOT))
    assert f"{a} of the words of text A and {b} of the words of text B" in PLAIN and "about 75%" not in PLAIN
    crops = take(ROOT).crops
    assert crops is not None
    looked, out, usable, *kinds = re.findall(r"\d+", page._crops(crops))
    assert f"{looked} cut-outs were looked at one by one, {out} were left out, and {usable} can be used" in PLAIN
    assert "({} parts of plants, {} figures, {} plants)".format(*kinds) in PLAIN
    assert "interim" not in GUIDE_MD
    layout = records.read(ROOT / "results/v/closing.json")["layout"]
    zl = layout["ZL"]["total"]
    same = zl["either"] - (zl["compared"] - zl["same_count"])
    assert "still running" not in GUIDE_MD
    for guide in (GUIDE, " ".join(DETAILS.split())):
        assert f"{zl['both']} of {zl['either']} lines" in guide and f"{same} of those lines" in guide
        assert "second-look.md" in guide
    assert f"{zl['same_count']:,} of {zl['compared']:,}" in DETAILS
    assert f"{layout['correct_control_items']} of {layout['offered_control_items']}" in DETAILS
    assert f"{layout['repeat']['same_count']} of {layout['repeat']['compared']}" in DETAILS


def test_public_instructions_and_limits() -> None:
    install = GUIDE.split("## Install")[1].split("## Check the results")[0]
    for step in ("Python 3.11", "setuptools>=68", 'python -m pip install -e ".[dev]"',
                 "python -m arena verify", "python -m arena score examples/sample.json"):
        assert step in install
    assert "The full suite took between 40 and 61 minutes in two runs on one Windows computer." in GUIDE
    assert GUIDE.endswith(
        "The code is under the [MIT licence](LICENSE), and the paper, the documents and the results are under "
        "[CC BY 4.0](LICENSE-CC-BY-4.0). [NOTICE.md](NOTICE.md) lists the material from other sources."
    )
    assert "[the solver guide](../GUIDE.md)" in DETAILS
    assert "[MIT](../LICENSE)" in DETAILS and "[CC BY 4.0](../LICENSE-CC-BY-4.0)" in DETAILS
    assert "no LICENSE file" not in page._owner(ROOT)
    assert "Licence." not in page._owner(ROOT)
    assert "1e-6" in GUIDE and "1e-6" in DETAILS


def test_release_inventory_separates_accounts_from_code() -> None:
    warning = DETAILS.split("## Before public release")[1].split("\n## ")[0]
    accounts, source = warning.split("### Source code and tests")
    code, decision = source.split("### Release decision")
    assert "2026-12-18" in decision and "the owner chose" in decision and "(redaction.json)" in decision
    references, paths = accounts.split("- Local paths")
    assert "private plan" in references
    for route in ("A", "C", "D1", "D2", "F", "G", "H", "H2", "I", "V", "p2"):
        assert re.search(rf"\b{route}\b", references), route
    assert not re.search(r"\bB\b", accounts)
    assert "a/findings.md" in references and "data/corpora/SOURCES.md" in references
    for item in ("D1", "F", "H", "user name", "H2", "HOME", "D2", "I", "worktree"):
        assert re.search(rf"\b{item}\b", paths), item
    for route in ("B", "D1", "D2", "F", "G", "H", "V"):
        assert re.search(rf"\b{route}\b", code), route
    for path in ("routes/b/cipher.py", "routes/b/key.py", "routes/b/limits.py", "results/p2/rule22.py",
                 "arena/controls", "arena/core", "arena/lang", "arena/types.py", "arena/report",
                 "arena/audit.py", "arena/core/seal.py", "arena/models.py", "routes/d/inventory/calls.py",
                 "routes/f/run.py", "routes/g/picture.py", "routes/h/close.py", "routes/h/check.py",
                 "tests/controls", "tests/lang", "tests/report", "tests/audit", "tests/core", "tests/integration"):
        assert path in code and (ROOT / path).exists(), path


def test_release_inventory_counts_files_with_replaced_paths() -> None:
    changes = records.read(ROOT / "results/redaction.json")["files"]
    files = [name for name, change in changes.items() if any(change["replacements"].values())]
    found = Counter(Path(name).parts[1].upper() for name in files)
    paths = DETAILS.split("## Before public release")[1].split("### Source code")[0]
    reported = {route: int(n) for route, n in re.findall(r"\b([A-Z]\d?) \((\d+) ", paths)}
    assert reported == found and f"in {len(files)} files" in paths


def test_the_numbers_of_the_second_runs_come_from_stored_results() -> None:
    n = records.read(ROOT / "results/f/astra-2/report.json")["models"]["astra-2"]
    c, others = n["counts"]["control"], [n["counts"][k] for k in ("negative", "extract")]
    answered = sum(x["packets"] - x["unusable"] for x in others)
    assert sum(x["key"] for x in others) == 0 and n["tries"]["audit-failed"] == 3
    assert (
        f"{c['read, rule 2.2']} of {c['packets']} controls read, no key for the {answered} other texts with a usable "
        "reply, and 3 calls lost to a failed audit"
    ) in PLAIN
    closing = records.read(ROOT / "results/h2/closing.json")
    assert closing["hand-in"]["keys"] == [] and closing["audit"] == "no verdict: not passed"
    assert "handed in no key either, and its audit gave no verdict, which is no pass" in PLAIN


def test_the_guide_says_how_route_d2_ended() -> None:
    result = records.read(ROOT / "results/d2/test.json")
    assert f'with the result "{result["result"]}"' in PLAIN
    assert f"Two sessions named {len(result['matches'])} pairs in common, and none could enter the test" in PLAIN
    assert result["M1"]["matches"] == result["M2"]["matches"] == 0
    calls = [x for route, x in take(ROOT).calls if route == "d2"]
    assert f"**Route D2**: all files, its {len(calls)} calls too." in PLAIN


def test_the_guide_names_the_d2_code_lock() -> None:
    assert re.search(r"Route D2[^.]*commit .?7b5333e", GUIDE)


def test_one_list_says_what_is_taken_as_stored() -> None:
    """Each point was found in a review: nothing in the build can show a wrong value there. The page points here."""
    title = "What is taken as stored"
    here = " ".join(DETAILS.split(f"### {title}")[1].split("\n## ")[0].split())
    for point in (
        "The audit of each call",
        "The audit total keeps the recorded outcome",
        "A rejected reply stops the build if a credited result needs it",
        "names unused replies that the replay rejected",
        "arena/report/routes.py",
        "37 and 71 pairs",
        "25 pairs in common",
        "83 of 116 cut-outs",
        "0 of 223",
        "2 of 389",
        "The pictures that Astra got",
        "which photo or cut-out each of them shows",
        "fable-reads.json",
        "fable-tasks.json",
        "the ink and the source of the planted glyphs",
        "twice.json",
        "visual_exclusions.json",
        "usable_map.json and counts.json",
        "the sample (sample.json)",
        "the question of the four calls",
        "places.json",
        "the grades of Fable (answers-fable.json)",
        "Route G, measurements",
        "The quoted text of every route",
        "limits.json",
        "results/p2/units.json",
        "the four Arabic cells",
        "the result of the calibration",
        "frozen.json and closing.json with their counts and hashes",
        "the hashes of Fable's folder",
        "flagged-astra.json",
        "Route D2",
    ):
        assert point in here, point
    assert DETAILS.count(f"### {title}") == 1 and PLAIN.count("fable-reads.json") == 2
    assert sum(f"results/README.md lists them under “{title}”" in x for x in page.OPEN) == 1
    crops = take(ROOT).crops
    assert crops is not None and f"results/README.md lists them under “{title}”" in page._crops(crops)


def test_the_tuning_counts_are_those_of_the_stored_runs() -> None:
    seen: dict[float, list[int]] = defaultdict(lambda: [0, 0])
    for at in ROOT.glob("results/*/tune-*/status.json"):
        part = next(p for p in records.read(at)["rules"] if p["rule"] == "2.2")
        for i, key in enumerate(("hits", "required")):
            seen[part["cell"]["error"]][i] += part["groups"][TRUE_KEY][key]
    said = [f"{hits} of {all_}" for _, (hits, all_) in sorted(seen.items())]
    assert len(said) == 5
    assert (
        f"accepted the true key for {said[0]} controls without copying errors, {said[1]} at 5%, {said[2]} at 20%, "
        f"{said[3]} at 37% and {said[4]} at 56%"
    ) in GUIDE
    assert "760 true keys" in GUIDE and "190, 186, 62 and 2 of 190" in GUIDE


def test_the_documented_report_leaves_the_tree_clean_for_final(tmp_path: Path) -> None:
    """Use Git's ignore rules on the actual output path of the guide, including when build/ is absent."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_bytes((ROOT / ".gitignore").read_bytes())
    path, = re.findall(r"^    python -m arena report --out (\S+)$", GUIDE_MD, re.M)
    assert path == "build/check.html"
    write_text(tmp_path / path, "report\n")
    untracked = subprocess.check_output(
        ["git", "ls-files", "--others", "--exclude-standard", "--", path], cwd=tmp_path
    )
    assert not untracked
    assert f"Omit `--out {path}`" in GUIDE
    assert "clean outside `results/`" in GUIDE


def test_the_quickstart_works() -> None:
    """Exercise the solver and the cell file as printed in the guide."""
    part = GUIDE_MD.split("## Quickstart for a new solver")[1].split("\n## ")[0]
    blocks = [re.sub(r"(?m)^    ", "", x).strip() for x in re.findall(r"(?:^    .*\n|^\n(?=    |\n    ))+", part, re.M)]
    code, cell_file = blocks[0], json.loads(blocks[1])
    cell = cell_from(cell_file)
    assert cell.solver == "routes.mine.solver" and cell.route == "mine"
    solver = ModuleType("solver")
    exec(code, solver.__dict__)
    model = lang.load(cell.language)
    lines = [Line("A1", "f1r", ("xy", "yzz")), Line("A1", "f1r", ("y",))]
    key = solver.solve(lines, model, 1, cell.settings)
    assert keys.faults(key, model) == [] and key == solver.solve(lines, model, 1, cell.settings)
    assert len(code.splitlines()) <= 14 and {u["glyphs"] for u in key["units"]} == set("xyz")


def test_the_places_that_the_guide_names_are_there() -> None:
    for at in re.findall(r"\b(?:results|routes|arena|tests|examples|data)/[\w./-]*\w", GUIDE_MD):
        if not any(x in at for x in ("mine", "corpora/raw", "ROUND", "ROUTE")):
            assert list(ROOT.glob(at)), at
    skipped = (ROOT / "tests/core/test_real_data.py").read_text(encoding="utf-8")
    assert all(f"def {x}(" in skipped for x in re.findall(r"\btest_\w+(?= and| in)", GUIDE_MD))
    assert set(collect.STORED_ONLY) == {(c.route, c.run) for c in take(ROOT).cells if not c.recomputed}


def test_hash_covered_files_and_photo_warning() -> None:
    for path, evidence in (("data/image_pages.csv", "data/manifest.json"),
                           ("data/image_pages.csv", "results/d2/map.json"),
                           ("routes/h/kit/README.md", "results/h2/kit.json")):
        digest = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
        assert digest in (ROOT / evidence).read_text(encoding="utf-8")
    assert "165 to 167" in GUIDE_MD and "f90" in GUIDE_MD
    for route in ("a", "b", "c", "f"):
        body = (ROOT / f"results/{route}/findings.md").read_text(encoding="utf-8")
        assert body.splitlines()[2] == "Since 2026-12-17 rule 2.2 is the official rule; this text was written before."
