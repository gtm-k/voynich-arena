"""Rebuild the paper's number register from the archive.

From the repository root, run python -IB paper/numbers.py .
From a separate paper folder, run python -IB numbers.py ../tree

All sources are relative to the tree. A key names a field, calculation or text
locator. The file reports original values before presentation rounding, except
where the key or name specifies percent, points or rounding. No model calls.
"""

import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else HERE.parent / "tree"
records: list[dict[str, object]] = []
names: set[str] = set()


def raw(path):
    return (ROOT / path).read_text(encoding="utf-8-sig")


def read(path):
    return json.loads(raw(path))


def lines(path):
    return [json.loads(s) for s in raw(path).splitlines() if s.strip()]


def add(name, value, file, key):
    if name in names:
        raise ValueError(f"Repeated name: {name}")
    names.add(name)
    records.append({"name": name, "value": value, "file": str(file), "key": key})


def match(name, file, pattern, cast=int):
    m = re.search(pattern, raw(file), re.MULTILINE)
    if m is None:
        raise ValueError(f"Missing {name} in {file}: {pattern}")
    add(name, cast(m[1].replace(",", "")), file, "match " + pattern)


def population():
    sheets = "data/sheets.csv"
    pages = list(csv.DictReader(raw(sheets).splitlines()))
    for group in ("all", "reserve", "open"):
        rows = [
            r
            for r in pages
            if group == "all" or (r["use"] == "open") == (group == "open")
        ]
        for field in ("page", "sheet"):
            add(
                "material." + group + "." + field,
                len({r[field] for r in rows}),
                sheets,
                "distinct " + field + ", " + group + " (reserve means non-open)",
            )
    add(
        "material.A1",
        [r["page"] for r in pages if r["sheet"] == "A1"],
        sheets,
        "page for sheet=A1",
    )
    match("material.ZL", "data/open/text/ZL3b-n.txt", r"# Version (\w+)", str)
    match(
        "material.comma_pct",
        "data/corpora/SOURCES.md",
        r"mean letter error about ([\d.]+)%",
        float,
    )
    match(
        "literature.Schwartz.trials",
        "research/fable-A.md",
        r"randomised tables in ([\d,]+) trials",
    )
    for i, pat in enumerate(
        (r"best fits have (\d+) and", r"best fits have \d+ and ([\d,]+) code words")
    ):
        match(f"literature.Zhang.codes.{i + 1}", "results/c/findings.md", pat)
    match(
        "literature.Feaster.accuracy_above_pct",
        "research/spaces.md",
        r"slightly over (\d+)%",
    )
    match("literature.Rozanova.auc", "research/spaces.md", r"AUC (0\.\d+)", float)
    _reference_locations()
    _study_roles()


def _reference_locations():
    # Locators added when the reference list was shortened to the documented sources.
    survey = "research/astra-A.md"
    forum = "results/g/restart.md"
    for label, source, pattern in (
        ("Aldarrab", survey, r"Aldarrab and May, (2022, Tables 2–3)"),
        ("Aldarrab.paper", survey, r"aclanthology\.org/(2022\.emnlp-main\.44)\.pdf"),
        ("Hauer", survey, r"Original paper, (§§5\.2–5\.4)"),
        ("Hauer.paper", survey, r"aclanthology\.org/(Q16-1006)\.pdf"),
        ("Feaster", "research/spaces.md", r"Griffonage-Dot-Com, (\d+ August \d{4})"),
        ("Rozanova", "results/i/findings.md", r"arXiv 2608\.17096, sections ([\d.]+ and \d+)"),
        ("Kummervold", forum, r"preprint of 10 December 2026, version ([\d.]+)"),
        ("MarcoP.thread", forum, r"MarcoP 2019\*\* \(\[thread (\d+)"),
        ("MarcoP.first", forum, r"His first post \((\d+ September)\)"),
        ("MarcoP.second", forum, r"thread-2945-page-2.html\), (\d+ September \d{4})"),
        ("quimqu.thread", forum, r"quimqu 2026\*\* \(\[thread (\d+)"),
        ("quimqu.first", forum, r"thread-6265.html\), (\d+ November \d{4})"),
        ("quimqu.correction", forum, r"On (\d+ November) \(page 3\)"),
        ("Zhang.version", survey, r"arxiv.org/pdf/(2610\.34499v\d+)"),
    ):
        match("literature.locator." + label, source, pattern, str)
    # The catalogue number is still on the front page, the source named in the register.
    catalogue = r"Beinecke MS (\d+)"
    match("material.catalogue", "README.md", catalogue)
    assert re.findall(catalogue, raw("GUIDE.md")) == re.findall(catalogue, raw("README.md"))


def _study_roles():
    file = "results/d1/calls.jsonl"
    models = sorted({x["model"] for x in lines(file)})
    add(
        "method.model_versions",
        models,
        file,
        "distinct model",
    )
    add("method.systems", len(models), file, "number of distinct model names")
    owner_note = "results/p2/rule22.md"
    roles = set(re.findall(r"The (owner) chose rule", raw(owner_note)))
    assert roles == {"owner"}
    add("method.owner_role", len(roles), owner_note,
        "singular project owner who chose the rule, opening paragraph")
    add("method.study_roles", len(roles) + len(models), file,
        f"distinct models plus the owner role in {owner_note}")
    file = "results/f/run.json"
    add(
        "method.packet_limit_minutes",
        read(file)["cap_seconds"] / 60,
        file,
        "cap_seconds / 60",
    )
    match(
        "method.packet_prompt_minutes",
        "results/f/prompts/astra-01.txt",
        r"You have (\d+) minutes",
    )
    for route, pattern in (
        ("h", r"request allowed (\d+)"),
        ("h2", r"declared cap (\d+)"),
    ):
        match("method." + route + ".minutes", f"results/{route}/README.md", pattern)
    match(
        "credits.claude_reviewers",
        "results/i/README.md",
        r"- (Four) Claude reviewers",
        lambda x: {"Four": 4}[x],
    )
    match(
        "method.extra_observations",
        "routes/i/score.py",
        r"self.total \+ (\d+) \* self.spaces",
    )
    match("method.tie", "routes/i/score.py", r"axis=1\) - (0\.\d+) \* neg", float)


def _benchmark_runs():
    by_rule = {"2.1": [], "2.2": []}
    delivered, missing = [], []
    for route in ["p2", "a", "b", "c"]:
        base = f"results/{route}/"
        log = base + "final_runs.jsonl"
        events = lines(log)
        finished = {e["run"] for e in events if e["event"] == "finished"}
        started = {e["run"] for e in events if e["event"] == "started"}
        assert (
            finished
            == started
            == {p.parent.name for p in (ROOT / base).glob("20*/status.json")}
        )
        add(
            "method.dates." + route,
            sorted({e["at"][:8] for e in events}),
            log,
            "dates in at, UTC",
        )
        for run in sorted(finished):
            folder = base + run
            file = folder + "/status.json"
            rules = read(file)["rules"]
            (delivered if (ROOT / folder / "inputs").is_dir() else missing).append(run)
            for row in rules:
                by_rule[row["rule"]].append(row)
                name = "bench." + row["cell"]["name"] + "." + row["rule"]
                for k in ("twin", "markov", "copying", "scrambled"):
                    add(
                        name + "." + k,
                        row["groups"][k]["hits"],
                        file,
                        f"rules[rule={row['rule']}].groups.{k}.hits",
                    )
                for sample, d in row["manuscript"].items():
                    add(
                        name + "." + sample + ".over",
                        d["over"],
                        file,
                        f"rules[rule={row['rule']}].manuscript.{sample}.over (bits per letter)",
                    )
    return by_rule, delivered, missing


def benchmark():
    files = "results/{p2,a,b,c}/20*/status.json"
    by_rule, delivered, missing = _benchmark_runs()
    assert (
        len(delivered) == 22
        and len(missing) == 4
        and all("arabic" in x for x in missing)
    )
    add(
        "release.rescorable",
        len(delivered),
        files,
        "finished runs with sibling inputs/ directories",
    )
    add(
        "release.arabic",
        len(missing),
        files,
        "finished runs without inputs/ directories, all Arabic",
    )
    kinds = ("twin", "markov", "copying", "scrambled")
    for version, rows in by_rule.items():
        _rule_totals(version, rows, files, kinds)
    _limits(by_rule, files)
    _verbose_checks()
    _table_checks()
    file = "results/c/coded_words.json"
    for k, c in read(file)["cells"].items():
        if c["all"] is not None:
            add("coded." + c["cell"], c["all"], file, f"cells.{k}.all (mean share)")


def _outcome_counts(rows, total):
    for s in (
        "unspecific",
        "rule blind",
        "solver blind",
        "not detected",
        "candidate",
        "lead",
        "incomplete",
    ):
        total(
            "outcomes." + s,
            sum(r["status"] == s for r in rows),
            "count status=" + s,
        )


def _manuscript_totals(rows, total):
    total(
        "sample_trials",
        sum(len(r["manuscript"]) for r in rows),
        "sum manuscript lengths",
    )
    total(
        "sample_hits",
        sum(m["d"] for r in rows for m in r["manuscript"].values()),
        "sum manuscript.*.d",
    )
    total(
        "both",
        sum(all(m["d"] for m in r["manuscript"].values()) for r in rows),
        "both manuscript.*.d true",
    )
    total(
        "both_disqualified",
        sum(all(m["d"] for m in r["manuscript"].values()) and r["status"] == "unspecific"
            for r in rows),
        "both manuscript.*.d true and status=unspecific (excess false alarms)",
    )


def _rule_totals(version, rows, files, kinds):
    assert len(rows) == 26
    key = f"rules[rule={version}] on finished runs"

    def total(label, value, where):
        add("bench." + version + "." + label, value, files, key + " / " + where)

    total("conditions", len(rows), "count")
    total(
        "abbr",
        sum(r["cell"]["language"] == "latin_abbr" for r in rows),
        "count latin_abbr",
    )
    for group in ("control", "true_key", *kinds):
        for metric in ("hits", "required"):
            total(
                group + "." + metric,
                sum(r["groups"][group][metric] for r in rows),
                f"sum groups.{group}.{metric}",
            )
    for metric in ("hits", "required"):
        total(
            "artificial." + metric,
            sum(r["groups"][k][metric] for r in rows for k in kinds),
            "sum four artificial groups " + metric,
        )
    _manuscript_totals(rows, total)
    _outcome_counts(rows, total)
    for r in rows:
        if any(x["d"] for x in r["manuscript"].values()):
            assert max(r["groups"][k]["hits"] for k in kinds) > 1
    _family_totals(rows, kinds, total)


def _family_totals(rows, kinds, total):
    def category(c):
        if c["route"] == "c":
            return "low" if c["error"] == 0.05 else str(round(c["error"] * 100))
        if c["route"] == "a":
            return c["settings"]["space_mode"]
        return c["route"]

    for g in ("p2", "free", "hard", "b", "low", "37", "56", "high"):
        selected = [
            r
            for r in rows
            if category(r["cell"]) in ({"37", "56"} if g == "high" else {g})
        ]
        assert selected
        prefix = "family." + g + "."
        total(
            prefix + "n",
            len(selected),
            "count by cell route, solver and error: " + g,
        )
        total(
            prefix + "status",
            dict(Counter(r["status"] for r in selected)),
            "status counts for " + g,
        )
        for group in ("control", "true_key"):
            for metric in ("hits", "required"):
                total(
                    prefix + group + "." + metric,
                    sum(r["groups"][group][metric] for r in selected),
                    f"sum groups.{group}.{metric} for {g}",
                )
        total(
            prefix + "alarms",
            sum(r["groups"][k]["hits"] for k in kinds for r in selected),
            "sum artificial hits for " + g,
        )


def _limits(by_rule, files):
    for n in (0, 20):
        group = next(
            v for r in by_rule["2.2"] for v in r["groups"].values() if v["hits"] == n
        )
        add(
            f"limits.exact95.{n}",
            group["interval"],
            files,
            f"groups with {n} hits of 20, interval",
        )
    match(
        "limits.assumed_rate_pct",
        "arena/judge/status.py",
        r"with a true false-alarm rate of (\d+)%",
    )
    match(
        "limits.pass_probability",
        "arena/judge/status.py",
        r"passes one family with probability (0\.\d+)",
        float,
    )


def _verbose_checks():
    file = "results/a/tune-20261217T102328Z-check-hard-spaces-4b8c/status.json"
    for row in read(file)["rules"]:
        for k in ("hits", "required"):
            add(
                "extra." + row["rule"] + "." + k,
                row["groups"]["control"][k],
                file,
                "rules by version, groups.control." + k,
            )
        add(
            "extra." + row["rule"] + ".error",
            row["cell"]["error"],
            file,
            "rules by version, cell.error",
        )
    for label, pat in zip(
        ("min", "max", "A", "B"),
        (
            r"have (\d+) or \d+ different",
            r"or (\d+) different",
            r"have (\d+) \(text A\)",
            r"and (\d+) \(text B\)",
        ),
        strict=True,
    ):
        match("solving.inventory." + label, "results/a/findings.md", pat)


def _table_checks():
    file = "results/b/limits.json"
    limits = read(file)
    for s in "AB":
        a = {
            v["ceiling"]["share_of_glyphs_by_text"][s]["dictionary_judged"]
            for v in limits.values()
        }
        assert len(a) == 1
        add(
            "table.dictionary." + s,
            a.pop(),
            file,
            f"all ceiling.share_of_glyphs_by_text.{s}.dictionary_judged",
        )
        add(
            "table.max_consumed." + s,
            max(share for v in limits.values() for share in
                v["ceiling"]["share_of_glyphs_by_text"][s]["consumed_judged"].values()),
            file,
            f"max ceiling.share_of_glyphs_by_text.{s}.consumed_judged across keys and runs",
        )
    for flag in (False, True):
        add(
            "table.conditions." + ("reference" if flag else "random"),
            sum(v["reference_only"] == flag for v in limits.values()),
            file,
            f"count reference_only={flag}",
        )
    note = "results/b/findings.md"
    excluded = re.search(r"(\w+), (\w+) and (\w+) texts fail because the list does not\s+cover", raw(note))
    assert excluded and "Only the shuffled-letter twins test the letter search." in raw(note)
    add("table.artificial_types_failing_coverage", len(excluded.groups()), note,
        "The quiet negatives, count of types excluded by coverage")
    run = next(k for k, v in limits.items() if v["cell"] == "random-italian")
    folder = f"results/b/{run}/inputs"
    tests = [read(p.relative_to(ROOT)) for p in sorted((ROOT / folder).glob("r*.json"))]
    controls = [t for t in tests if t["group"] == "control"]
    unused = sum(not any(u["glyphs"] == "dar" and u["pos"] == "word"
                         for u in t["key"]["units"]) for t in controls)
    add("table.random_italian.controls", len(controls), folder + "/r*.json", "group=control")
    add("table.random_italian.dar_unused", unused, folder + "/r*.json",
        "controls with no whole-word dar in key.units")
    add(
        "table.max_coverage",
        max(v["ceiling"]["most_consumed"] for v in read(file).values()),
        file,
        "max ceiling.most_consumed",
    )


def development():
    f = "results/p2/rule22-evidence.json"
    doc = read(f)
    for path, digest in doc["pin"].items():
        if path.startswith("arena/controls/"):
            add(
                "development.same_file." + path,
                hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest,
                f,
                "pin compared with " + path,
            )
    batches = doc["batches"]
    for b in ("calibration", "negative_check"):
        rows = batches[b]
        add("development." + b + ".n", len(rows), f, "length of batches." + b)
        for kind in sorted({r["group"] for r in rows}):
            part = [r for r in rows if r["group"] == kind]
            add(
                "development." + b + "." + kind + ".seeds",
                sorted([r["seed"], r["layout"]] for r in part),
                f,
                f"batches.{b} seed and layout where group={kind}",
            )
            add(
                "development." + b + "." + kind + ".n",
                len(part),
                f,
                f"batches.{b} count where group={kind}",
            )
        for flag in ("s21_D", "gb_D"):
            add(
                "development." + b + "." + flag,
                sum(r[flag] for r in rows),
                f,
                f"batches.{b} sum {flag}",
            )
    add(
        "development.artificial",
        len(batches["calibration"]) + len(batches["negative_check"]),
        f,
        "combined lengths of calibration and negative_check",
    )
    _development_grid(batches["true_grid"], f)


def _development_grid(grid, f):
    add("development.true_n", len(grid), f, "length of batches.true_grid")
    replay = "results/p2/rule22.json"
    saved = read(replay)
    changes = 0
    for r, old, new in zip(
        grid, saved["true_grid"]["rows"], saved["frozen_judge"]["rows"], strict=True
    ):
        assert old == [
            r[k] for k in ("lang", "family", "err", "seed", "layout", "gb_D", "s21_D")
        ]
        changes += int(old[-2:] != new)
    add(
        "replay.changed",
        changes,
        replay,
        "true_grid vs frozen_judge (at least one decision changed)",
    )
    _development_by_error(grid, f, replay, saved)


def _development_by_error(grid, f, replay, saved):
    for err in sorted({r["err"] for r in grid}):
        ids = [i for i, r in enumerate(grid) if r["err"] == err]
        verbose = [grid[i] for i in ids if grid[i]["family"].startswith("verbose_")]
        assert all(len(r["vals"]) == 1 and r["vals"][0]["lang"] == r["lang"] for r in verbose)
        label = f"development.verbose.{round(100 * err)}pct."
        key = f"batches.true_grid, both verbose families, err={err}"
        add(label + "n", len(verbose), f, key + ", count")
        add(
            label + "coverage_failures",
            sum("2" in r["vals"][0]["fails"] for r in verbose),
            f,
            key + ", count with failure 2 in vals[0].fails, even alongside other failures",
        )
        for family in ["all", *sorted({r["family"] for r in grid})]:
            part = [
                grid[i] for i in ids if family == "all" or grid[i]["family"] == family
            ]
            label = f"development.{family}.{round(100 * err)}pct."
            key = f"batches.true_grid, family={family}, err={err}"
            add(label + "n", len(part), f, key + " count")
            add(
                label + "languages",
                dict(Counter(r["lang"] for r in part)),
                f,
                key + " count by lang",
            )
            for i, flag in enumerate(("gb_D", "s21_D")):
                add(label + flag, sum(r[flag] for r in part), f, key + " sum " + flag)
                if family == "all":
                    add(
                        label + "replay." + flag,
                        sum(saved["frozen_judge"]["rows"][idx][i] for idx in ids),
                        replay,
                        f"frozen_judge column {i} filtered by true_grid error {err}",
                    )


population()
benchmark()
development()


def links_and_spaces():
    source = "results/g/numbers.json"
    data = read(source)
    for k in ("shuffles", "bootstrap_draws", "matched_samples"):
        add("links." + k, data[k], source, k)
    all_links = data["edge_link_by_junction"]["all"]
    for k in ("lines", "sheets"):
        add("links." + k, all_links[k], source, "edge_link_by_junction.all." + k)
    for kind in ("certain", "line_end", "gap"):
        for k in ("value", "low", "high", "junctions", "plain_information"):
            add(
                "links." + kind + "." + k,
                all_links["link"][kind][k],
                source,
                "edge_link_by_junction.all.link." + kind + "." + k,
            )
        if kind != "certain":
            for k in ("matched", "of"):
                add(
                    f"links.match.{kind}.{k}",
                    all_links["matched"][kind][k],
                    source,
                    f"edge_link_by_junction.all.matched.{kind}.{k}",
                )
            for k in ("value", "low", "high"):
                path = f"edge_link_by_junction.all.matched.{kind}.certain_minus_this_kind.{k}"
                add(
                    "links.match." + kind + "." + k,
                    all_links["matched"][kind]["certain_minus_this_kind"][k],
                    source,
                    path,
                )
    _line_models(data, source)
    _space_predictions()


def _model_constants():
    match(
        "models.synthetic.classes",
        "routes/g/tests/test_models.py",
        r"maker = Segmental\((\d+),",
    )
    match(
        "models.maximum_unit", "routes/g/segmental.py", r"units of 1 to (\d+) symbols"
    )
    match("models.first_class", "routes/g/segmental.py", r"first unit of a line has class (\d+)")


def _line_models(data, source):
    for stream, table in data["bits_per_symbol"].items():
        prefix = "models." + stream + "."
        path = "bits_per_symbol." + stream + "."
        add(
            prefix + "test_sheets",
            len(table["sheets"]),
            source,
            path + "length of sheets",
        )
        for k in ("ngram_order", "classes"):
            add(prefix + k, table["chosen"][k], source, path + "chosen." + k)
        for unit in ("differences", "differences_per_glyph"):
            for contrast in (
                "3-gram reset - 3-gram blind",
                "3-gram reset - 3-gram carry",
                "hidden units - 3-gram reset",
            ):
                for k in ("value", "low", "high"):
                    add(
                        prefix + unit + "." + contrast + "." + k,
                        table[unit][contrast][k],
                        source,
                        path
                        + unit
                        + "."
                        + contrast
                        + "."
                        + k
                        + " (negate costs for savings)",
                    )
        add(
            prefix + "per_line",
            table["line_starts"]["blind_minus_reset_for_each_line"]["value"],
            source,
            path + "line_starts.blind_minus_reset_for_each_line.value",
        )
        if stream == "uncertain spaces kept":
            for kind in ("continuation", "other start"):
                group = table["line_starts"]["by_start"][kind]
                label = prefix + "by_start." + kind + "."
                field = path + "line_starts.by_start." + kind + "."
                add(label + "starts", group["starts"], source, field + "starts")
                add(
                    label + "carry_minus_reset",
                    group["carry_minus_reset"]["value"],
                    source,
                    field + "carry_minus_reset.value (negative cost means a saving per start)",
                )
    _model_constants()


def _space_predictions():
    file = "results/i/summary.json"
    summary = read(file)
    draws_file = "results/i/draws.jsonl"
    draws = lines(draws_file)
    add("spaces.resamples", summary["resamples"], file, "resamples")
    match("spaces.band_percent", "results/i/findings.md", r"Brackets give (\d+)% intervals")
    for lang, s in summary["strata"].items():
        _stratum(lang, s, file, draws_file, draws)


def _stratum(lang, s, file, draws_file, draws):
    for form, m in s["manuscript"].items():
        base = f"strata.{lang}.manuscript.{form}"
        name = f"spaces.{lang}.{form}."
        for k in ("eligible", "spaces"):
            add(
                name + k,
                m["validation"]["counts"][k],
                file,
                base + ".validation.counts." + k,
            )
        counts = set()
        for context in ("p1", "p2"):
            for metric in ("reduction", "auc"):
                counts.add(_prediction_metric(lang, form, context, metric, s, file, draws_file, draws))
        count, = counts
        add(
            name + "family_count",
            len(
                [
                    c
                    for c in s["comparisons"]
                    if c["form"] == form and c["context"] == "p1"
                ]
            ),
            file,
            base + " comparisons for p1",
        )
        add(
            name + "draws_per_family",
            count,
            draws_file,
            f"{lang} {form}, verified in every panel",
        )


def _comparison_values(draws, lang, comp, context, metric):
    return [
        d["scores"][context][metric]
        for d in draws
        if d["stratum"] == lang and d["family"] == comp["family"] and d["form"] == comp["family_form"]
    ]


def _prediction_metric(lang, form, context, metric, stratum, file, draws_file, draws):
    m = stratum["manuscript"][form]
    base = f"strata.{lang}.manuscript.{form}"
    name = f"spaces.{lang}.{form}."
    value = m["scores"][context][metric]
    label = name + context + "." + metric
    add(label, value, file, base + ".scores." + context + "." + metric)
    lo, hi = m["intervals"][context][metric]["bounds"]
    add(
        label + ".interval",
        [lo, hi],
        file,
        base + ".intervals." + context + "." + metric + ".bounds",
    )
    if context == "p1" and metric == "reduction":
        add(
            label + ".band_percent",
            [round(100 * x, 1) for x in (lo, hi)],
            file,
            base + ".intervals.p1.reduction.bounds × 100, rounded once",
        )
    counts = set()
    for comp in stratum["comparisons"]:
        if (comp["form"], comp["context"]) != (form, context):
            continue
        fam = comp["family"]
        vals = _comparison_values(draws, lang, comp, context, metric)
        assert (
            len(vals) == 20
            and sum(x < value for x in vals) == comp[metric]["below"]
        )
        counts.add(len(vals))
        if fam in ("latin", "italian", "homophonic"):
            assert max(vals) < value
        if fam == "markov":
            assert min(vals) > value
            add(
                label + ".Markov_inside",
                sum(lo <= x <= hi for x in vals),
                draws_file,
                base
                + f" {context} {metric} within inclusive bounds in {file}",
            )
        if context == "p1" and metric == "reduction":
            _draw_scores(label, vals, comp, lang, base, value, lo, hi, file, draws_file)
    count, = counts
    return count


def _draw_scores(label, vals, comp, lang, base, value, lo, hi, file, draws_file):
    fam = comp["family"]
    if fam == "naibbe":
        for suffix, count in (
            ("above", sum(x > value for x in vals)),
            ("inside", sum(lo <= x <= hi for x in vals)),
        ):
            add(
                label + ".Naibbe_" + suffix,
                count,
                draws_file,
                f"stratum={lang}, family=naibbe, form={comp['family_form']}, "
                f"scores.p1.reduction {suffix} {file} {base}."
                + ("scores.p1.reduction" if suffix == "above"
                   else "intervals.p1.reduction.bounds, inclusive"),
            )
    add(
        label + "." + fam,
        vals,
        draws_file,
        f"stratum={lang}, form={comp['family_form']}, family={fam}, scores.p1.reduction",
    )


def other_attempts():
    for name, file in (
        ("astra", "results/f/report.json"),
        ("astra-2", "results/f/astra-2/report.json"),
    ):
        info = read(file)["models"][name]
        for k in ("calls", "ok", "audit-failed"):
            add(
                "packets." + name + "." + k,
                info["tries"][k],
                file,
                f"models.{name}.tries.{k}",
            )
        for kind, count in info["counts"].items():
            for item, n in count.items():
                if type(n) is int:
                    add(
                        f"packets.{name}.{kind}.{item}",
                        n,
                        file,
                        f"models.{name}.counts.{kind}.{item}",
                    )
    file = "results/f/packets.json"
    texts = read(file)["texts"]
    add(
        "packets.control_names",
        [t["name"] for t in texts if t["kind"] == "control"],
        file,
        "texts with kind=control",
    )
    match(
        "packets.languages",
        "results/f/findings.md",
        r"letter tables of (four)",
        lambda x: {"four": 4}[x],
    )
    match(
        "packets.error",
        "routes/f/packets.py",
        r"make_control\(family, language, layout, ([0-9.]+),",
        float,
    )
    _open_searches()
    _drawing_checks()


def _open_searches():
    file = "results/h/astra/logs/log.md"
    column = raw(file).split("Abbreviated Latin, fit to reserve:")[1].split("Markov")[0]
    add("open.abbreviated_keys", len(re.findall(r"\b[AB] \+", column)), file,
        "H5, sample-specific key scores under Abbreviated Latin, fit to reserve")
    for lang in "AB":
        pair = re.search(
            lang + r" \+([0-9.]+) to −([0-9]+\.[0-9]+)",
            raw(file).split("Abbreviated Latin, fit to reserve:")[1],
        )
        assert pair
        for k, v in (("fit", float(pair[1])), ("reserve", -float(pair[2]))):
            add(
                f"open.{lang}.{k}",
                v,
                file,
                "H5 follow-up, abbreviated Latin, " + lang + " " + k,
            )
    file = "results/h2/closing.json"
    for k in ("scripts of the session", "scripts it could not trace"):
        add("open." + k, read(file)[k], file, k)
    add(
        "open.second.keys",
        len(read(file)["hand-in"]["keys"]),
        file,
        "hand-in.keys length",
    )
    file = "results/h/scores.json"
    add(
        "open.first.keys",
        len(read(file)["astra"]["hand-in"]["keys"]),
        file,
        "astra.hand-in.keys length",
    )
    add("open.flags", len(read(file)["astra"]["flagged"]), file, "astra.flagged length")


def _drawing_simulations(test, file, crops, offered, power):
    match(
        "drawings.min", "results/d2/README.md", r"fewer than (\d+) distinct assignments"
    )
    for m in ("m1", "m2"):
        f = "results/d2/" + m + ".json"
        add("drawings." + m + ".calls", len(read(f)["calls"]), f, "calls length")
        f = f"results/d2/matches-{m}.json"
        add("drawings." + m + ".pairs", len(read(f)["pairs"]), f, "pairs length")
    add("drawings.both", len(test["matches"]), file, "length of matches")
    log = "results/d2/calls.jsonl"
    add("drawings.calls", len(lines(log)), log, "count of matching calls")
    add("drawings.sessions", len({row["run_id"].rsplit("-", 1)[0] for row in lines(log)}),
        log, "distinct matching session prefixes in run_id")
    # Each simulation yields a result for each measure. Count the levels once.
    runs = read(power)
    levels = [(r["wanted"], r["runs"]) for r in runs["M1"]]
    assert levels == [(r["wanted"], r["runs"]) for r in runs["M2"]]
    assert len({n for _, n in levels}) == 1
    add("drawings.simulation_settings", len(levels), power, "length of M1, shared with M2")
    add("drawings.levels_pct", [p for p, _ in levels], power, "M1 and M2, wanted")
    add("drawings.positive_levels", sum(p > 0 for p, _ in levels), power, "M1, wanted > 0")
    add("drawings.joint_runs_per_level", levels[0][1], power, "common runs for each wanted")
    plants = [
        (a, b) for a, b in read(offered)["M2"]
        if crops[a]["state"] != "unclear" and crops[b]["state"] != "unclear"
    ]
    assert all(crops[a]["state"] == "labelled" and crops[b]["page"] for a, b in plants)
    assert len(plants) == test["M2"]["non_matches"] + test["M2"]["matches"]
    for label, count in (
        ("pairs_kept", len(plants)),
        ("labelled_parts", len({a for a, _ in plants})),
        ("whole_plants", len({b for _, b in plants})),
        ("without_label", len({b for _, b in plants if crops[b]["state"] == "no label"})),
        ("target_pages", len({crops[b]["page"] for _, b in plants})),
    ):
        add(
            "drawings.M2." + label, count, offered,
            f"M2 pairs after excluding unclear crops in results/d2/map.json, {label}",
        )


def _drawing_checks():
    file = "results/d2/test.json"
    test = read(file)
    offered = "results/d2/offered.json"
    crops = read("results/d2/map.json")["crops"]
    power = "results/d2/power.json"
    for measure, pairs in read(offered).items():
        add(
            "drawings." + measure + ".pairs",
            len(pairs),
            offered,
            "length of " + measure,
        )
        unclear = sum(
            any(crops[x]["state"] == "unclear" for x in pair) for pair in pairs
        )
        add(
            "drawings." + measure + ".unclear",
            unclear,
            offered,
            measure + " where either results/d2/map.json crops.*.state=unclear",
        )
        for k in ("matches", "non_matches", "assignments"):
            add(
                "drawings." + measure + "." + k,
                test[measure][k],
                file,
                measure + "." + k,
            )
        add(
            "drawings." + measure + ".both",
            test["votes"][measure]["both"],
            file,
            "votes." + measure + ".both",
        )
        trials = read(power)[measure]
        assert all(
            t["runs"] == t["untestable"] and t["planted"]["most"] == 0 for t in trials
        )
        for k in ("runs", "untestable", "planted"):
            add(
                f"drawings.{measure}.{k}",
                [t[k] for t in trials],
                power,
                measure + "[]." + k,
            )
    _drawing_simulations(test, file, crops, offered, power)


links_and_spaces()
other_attempts()


# Appendix A. All paths are relative to the archived source tree.


def literal(file, key):
    import ast

    for node in ast.parse(raw(file)).body:
        if isinstance(node, (ast.AnnAssign, ast.Assign)):
            target = (
                node.target if isinstance(node, ast.AnnAssign) else node.targets[0]
            )
            if isinstance(target, ast.Name) and target.id == key:
                return ast.literal_eval(node.value)
    raise KeyError((file, key))


def find(file, pattern, cast=int):
    match = re.search(pattern, raw(file))
    if not match:
        raise ValueError(f"Absent from {file}: {pattern}")
    return cast(match.group(1))


def sheets(name, entries, file, key):
    ids = sorted(set(entries))
    add("A1." + name + ".count", len(ids), file, key + " (distinct sheet count)")
    add("A1." + name + ".ids", ids, file, key)
    return set(ids)


def _a_methods():
    _study_sheets()
    _corpus_sizes()
    _archived_constants()
    _judge_settings()
    _cipher_settings()
    _final_conditions()


def _cipher_sheets():
    source = "results/p2/units.json"
    layouts = read(source)["layouts"]
    sets = {}
    for group in ("solving", "judged"):
        sets[group] = set()
        for layout, info in layouts.items():
            key = f"layouts.{layout}.{group}"
            sets[group].update(
                sheets(
                    "cipher." + layout + "." + group,
                    info[group]["sheets"],
                    source,
                    key + ".sheets",
                )
            )
            add(
                "A1.words." + layout + "." + group,
                info[group]["words"],
                source,
                key + ".words",
            )
    return sets

def _word_beginning_sheets(sets):
    source = "routes/g/restart.py"
    earlier = sheets(
        "earlier",
        find(source, r'OLD_SHEETS = frozenset\("([^"]+)"', str).split(),
        source,
        "OLD_SHEETS",
    )
    assert earlier == sets["solving"]
    source = "results/g/restart.json"
    restart = read(source)
    follow = sheets(
        "follow_up", restart["primary"]["by_sheet"], source, "primary.by_sheet keys"
    )
    old = sheets(
        "earlier_eligible",
        restart["old_sheets_for_reference"]["y + k/t/p/f"]["by_sheet"],
        source,
        "old_sheets_for_reference.y + k/t/p/f.by_sheet keys",
    )
    assert earlier - old == {"F3"} and earlier.isdisjoint(follow)
    assert sets["judged"] <= follow
    add(
        "A1.follow_up.judged_overlap",
        len(follow & sets["judged"]),
        source,
        "primary.by_sheet intersect results/p2/units.json layouts.*.judged.sheets",
    )


def _other_study_sheets(groups, opened, page_map):
    source = "results/v/reader.json"
    photos = sheets(
        "photo",
        [p["sheet"] for p in read(source)["pages"].values() if not p["copy"]],
        source,
        "pages.*.sheet excluding copies",
    )
    assert opened - photos == {"I1", "J1", "K1", "M1", "N1"}
    source = "data/open/text/ZL3b-n.txt"
    para_pages = re.findall(r"^<(f\w+)\.\w+,.P", raw(source), re.MULTILINE)
    paragraph = sheets(
        "paragraph",
        (page_map[p] for p in para_pages),
        source,
        "P loci joined to data/sheets.csv by page",
    )
    assert opened - paragraph == {"K1"}
    assert (
        len(paragraph)
        == read("results/g/numbers.json")["edge_link_by_junction"]["all"]["sheets"]
    )
    source = "results/i/summary.json"
    for layout, info in read(source)["strata"].items():
        for role in ("fit", "validation"):
            ids = sheets(
                "spaces." + layout + "." + role,
                info[role]["sheets"],
                source,
                f"strata.{layout}.{role}.sheets",
            )
            assert ids <= groups[role] & paragraph
    source = "results/d2/map.json"
    crops = list(read(source)["crops"].values())
    sheets(
        "drawings.possible",
        (page_map[p] for c in crops for p in c["possible_pages"]),
        source,
        "crops.*.possible_pages, map to sheets via data/sheets.csv",
    )
    sheets(
        "drawings.labelled",
        (c["sheet"] for c in crops if c["state"] == "labelled"),
        source,
        "crops.*.sheet where state=labelled",
    )


def _study_sheets():
    source = "data/sheets.csv"
    rows = list(csv.DictReader(raw(source).lstrip("\ufeff").splitlines()))
    page_map = {r["page"]: r["sheet"] for r in rows}
    groups = {
        g: sheets(
            "split." + g,
            (r["sheet"] for r in rows if r["split"] == g),
            source,
            "sheet where split=" + g,
        )
        for g in ("fit", "validation", "-")
    }
    opened = groups["fit"] | groups["validation"]
    add("A1.open", len(opened), source, "distinct sheet where use=open")
    assert opened == {r["sheet"] for r in rows if r["use"] == "open"}
    script = "arena/core/sheets.py"
    div = find(script, r"(\d+) \* \(used \+ words\[s\]\) <= total")
    add(
        "A1.reserve.maximum_percent",
        100 / div,
        script,
        "draw_reserve, 100 / multiplier",
    )
    val = re.search(r"\((\d+) \* len\(g\) \+ \d+\) // (\d+)", raw(script))
    assert val
    add(
        "A1.validation.percent",
        100 * int(val[1]) / int(val[2]),
        script,
        "draw_validation, percent before rounding",
    )
    sets = _cipher_sheets()
    _word_beginning_sheets(sets)
    _other_study_sheets(groups, opened, page_map)


def _corpus_sizes():
    for lang in ("latin", "latin_abbr", "italian", "hebrew", "german"):
        file = f"data/corpora/{lang}/frozen.json"
        add(
            "A2.training_words." + lang,
            sum(read(file)["words_by_role"]["model"].values()),
            file,
            "sum(words_by_role.model.*)",
        )
    file = "data/corpora/arabic/README.md"
    words = [
        int(r.split("|")[4].strip().replace(",", ""))
        for r in raw(file).splitlines()
        if r.startswith("| model |")
    ]
    assert len(words) == 2
    add(
        "A2.training_words.arabic",
        sum(words),
        file,
        "sum(Folded words) where Role=model",
    )
    file = "results/c/overlap.json"
    add(
        "A2.hebrew_flagged_per_100_blocks",
        100
        * read(file)["passages"]["hebrew"]["controls"]["Al-Nakawa, Menorat ha-Maor"],
        file,
        "passages.hebrew.controls.Al-Nakawa, Menorat ha-Maor × 100 "
        "(arena/lang/overlap.py, measure: flagged blocks / (letters / BLOCK))",
    )


def _archived_constants():
    # Read the archived source as syntax. Do not import it or run its commands.
    constants = {
        "arena/core/units.py": ("MAX_WORDS", "JUDGED_SHARE", "JUDGED_WORDS"),
        "arena/lang/overlap.py": ("BLOCK",),
        "arena/lang/model.py": ("ORDER",),
        "arena/lang/build.py": ("LENGTHS", "PASSAGES", "NOISE", "WORDS"),
        "arena/judge/keys.py": ("MAX_UNITS", "MAX_CODES", "MAX_OUT"),
        "arena/judge/rule.py": ("MIN_LETTERS", "WINDOW"),
        "arena/judge/status.py": ("PER_LAYOUT", "ENOUGH", "MAX_FALSE_ALARMS"),
        "arena/controls/negatives.py": ("LINES_BACK", "CHAIN"),
        "arena/controls/ciphers.py": ("VERBOSE_GLYPHS",),
        "routes/base/simple.py": ("SAMPLE",),
        "routes/a/solver.py": (
            "ROUNDS",
            "REFINED",
            "PASSES",
            "FIRST_UNITS",
            "SEARCH",
            "REPAIR",
        ),
        "routes/a/spans.py": ("LONGEST",),
        "routes/b/tables.py": ("SLOTS", "WEIGHTS", "TABLES"),
        "routes/b/cipher.py": ("MAX_DEALS",),
        "routes/b/search.py": ("ORDERS",),
        "routes/c/solver.py": ("CAN_BE_CODE", "LEFT_OUT", "LONG"),
        "routes/c/letters.py": ("SCHEDULE", "POLISH"),
    }
    for file, keys in constants.items():
        for key in keys:
            add("AppendixA." + file + "." + key, literal(file, key), file, key)


def _judge_limits():
    file = "arena/judge/rule.py"
    for label, pattern in {
        "covered": r"decoded.covered >= (\d+) \* decoded.glyphs",
        "empty": r"decoded.empty <= (\d+) \* decoded.glyphs",
        "unit": r"top_unit <= (\d+) \* n",
        "repeated_window": r"top_string <= (\d+) \* max",
    }.items():
        add(
            "A2.limit_percent." + label,
            find(file, pattern),
            file,
            "measure, " + pattern,
        )
    rate = re.search(
        r"(\d+) \* n >= (\d+) \* decoded.glyphs\s+and \d+ \* n <= \((\d+) if has_codes else (\d+)\)",
        raw(file),
    )
    assert rate
    for i, label in enumerate(("minimum", "maximum_codes", "maximum_no_codes"), 2):
        add(
            "A2.letters_per_glyph." + label,
            int(rate[i]) / int(rate[1]),
            file,
            "measure, condition 3",
        )
    distance = re.search(
        r"(\d+) \* edit_distance\(got, true\) <= (\d+) \* len\(true\)", raw(file)
    )
    assert distance
    add(
        "A2.max_edit_percent",
        100 * int(distance[2]) / int(distance[1]),
        file,
        "close_enough",
    )


def _judge_settings():
    file = "arena/lang/model.py"
    add("A2.context", literal(file, "ORDER") - 1, file, "ORDER minus current letter")
    add(
        "A2.unknown.denominator",
        find(file, r"UNKNOWN = float\(np\.log2\(1 / (\d+)\)\)"),
        file,
        "UNKNOWN",
    )
    file = "arena/lang/build.py"
    add("A2.percentile", find(file, r"np.percentile\(scores, (\d+)\)"), file, "limits")
    file = "arena/judge/decode.py"
    add(
        "A2.unknown.cost",
        find(file, r"UNKNOWN = (\d+) \* MICRO"),
        file,
        "UNKNOWN / MICRO",
    )
    _judge_limits()


def _cipher_settings():
    file = "arena/controls/ciphers.py"
    for label, pattern in {
        "verbose_units_per_letter": r"sizes = \{c: int\(rng.integers\((\d+), (\d+)\)\)",
        "code_length": r"size=int\(rng.integers\((\d+), (\d+)\)\)",
    }.items():
        match = re.search(pattern, raw(file))
        assert match
        add(
            "A3." + label,
            [int(match[1]), int(match[2]) - 1],
            file,
            pattern + ", inclusive bounds",
        )
    file = "routes/b/tables.py"
    add(
        "A3.naibbe.single_letter_fraction",
        find(file, r"SINGLES = ([\d /]+)", str).strip(),
        file,
        "SINGLES",
    )
    file = "routes/b/naibbe_tables.csv"
    strings = list(csv.DictReader(raw(file).lstrip("\ufeff").splitlines()))
    add("A3.naibbe.rows", len(strings), file, "rows after header")
    add(
        "A3.naibbe.groups",
        len({r["code"].rsplit("_", 1)[0] for r in strings}),
        file,
        "distinct role and sub-table",
    )
    add(
        "A3.naibbe.whole_dar",
        sum(r["glyphs"] == "dar" and r["code"].startswith("unigram_") for r in strings),
        file,
        "count unigram rows with glyphs=dar",
    )
    file = "routes/b/align.py"
    add(
        "A3.sign_refinements",
        find(file, r"for _, key in found\[:(\d+)\]"),
        file,
        "align, best starts retained",
    )
    file = "routes/c/solver.py"
    add(
        "A3.minimum_selection",
        find(file, r"\.sum\(\) >= (\d+)\]"),
        file,
        "letter_keys, minimum remaining length",
    )


def _naibbe_keys(path, cell, label):
    inputs = path.parent / "inputs"
    keys = []
    for inp in sorted(inputs.glob("*.json")):
        record = read(inp.relative_to(ROOT).as_posix())
        if record["group"] == "control":
            keys.append(json.dumps(record["key"], sort_keys=True))
    distinct = len(set(keys))
    assert len(keys) == 20 and distinct == (
        1 if cell["family"] == "naibbe-known" else 20
    )
    add(
        label + "distinct_keys",
        distinct,
        inputs.relative_to(ROOT).as_posix() + "/*.json",
        "distinct key objects where group=control",
    )


def _condition_result(file, cell, label, route):
    versions = {r["rule"]: r for r in read(file)["rules"]}
    for key, rule in versions.items():
        assert rule["cell"] == cell
        for kind in ("control", "true_key"):
            for metric in ("hits", "required"):
                add(
                    label + key + "." + kind + "." + metric,
                    rule["groups"][kind][metric],
                    file,
                    f"rules[rule={key}].groups.{kind}.{metric}",
                )
        passed = sum(d["d"] for d in rule["manuscript"].values())
        add(
            label + key + ".accepted_samples",
            passed,
            file,
            f"sum rules[rule={key}].manuscript.*.d",
        )
        assert passed == (2 if key == "2.1" and route != "b" else 0)
    qualifying = route != "b" and versions["2.2"]["status"] == "not detected"
    add(
        label + "eligible",
        qualifying,
        file,
        "rule 2.2 passes control checks. Exclude the inventory constraint in results/b/limits.json.",
    )
    return qualifying

def _maximum_coverage():
    file = "results/b/limits.json"
    for layout in ("A", "B"):
        values = [
            x
            for row in read(file).values()
            for x in row["ceiling"]["share_of_glyphs_by_text"][layout][
                "consumed_judged"
            ].values()
        ]
        add(
            "A4.naibbe.maximum_percent." + layout,
            max(values) * 100,
            file,
            f"max over runs and languages, ceiling.share_of_glyphs_by_text.{layout}.consumed_judged × 100",
        )


def _final_conditions():
    # Each A4 row comes from a final run. The recorded rule labels had changed order in some reports.
    pairs, eligible, paths = set(), 0, []
    for route in ("p2", "a", "b", "c"):
        for path in sorted((ROOT / "results" / route).glob("20*/status.json")):
            file = path.relative_to(ROOT).as_posix()
            paths.append(file)
            run_file = path.with_name("run.json").relative_to(ROOT).as_posix()
            run = read(run_file)
            assert run["mode"] == "final"
            cell = run["cell"]
            label = "A4." + cell["name"] + "."
            if run["pair"]:
                pairs.add(run["salt"])
            if route == "b":
                _naibbe_keys(path, cell, label)
            for attr in ("error", "time_limit_s", "settings", "languages"):
                add(label + attr, cell[attr], run_file, "cell." + attr)
            eligible += _condition_result(file, cell, label, route)
    add(
        "A4.final_count",
        len(paths),
        "results/{p2,a,b,c}/20*/status.json",
        "one per final condition",
    )
    add(
        "A4.input_pairs",
        len(pairs),
        "results/a/20*/run.json",
        "distinct salts among paired runs",
    )
    add(
        "A4.eligible",
        eligible,
        "results/{p2,a,b,c}/20*/status.json",
        "rule 2.2 not detected, excluding Naibbe",
    )
    _maximum_coverage()


_a_methods()


def _latin_score(latin, model, text):
    import collections
    import itertools
    import math
    import struct
    import zipfile

    # Decode the two unsigned-integer arrays using the stored NPY format.
    def get_array(z, name):
        data = z.read(name + ".npy")
        assert data[:8] == b"\x93NUMPY\x01\x00"
        start = 10 + int.from_bytes(data[8:10], "little")
        assert b"'<u4'" in data[10:start]
        return [a for (a,) in struct.iter_unpack("<I", data[start:])]

    with zipfile.ZipFile(ROOT / model) as z:
        codes = itertools.accumulate(get_array(z, "steps"))
        counts = get_array(z, "counts")
    # Suffix counts for the 5-letter Witten–Bell model, as in arena/lang/model.py.
    size = len(latin["alphabet"])
    totals = [collections.Counter() for _ in range(5)]
    for code, freq in zip(codes, counts, strict=True):
        for order in range(5):
            totals[order][code % (size ** (order + 1))] += freq
    seen, types = [], []
    for freqs in totals:
        c, d = collections.Counter(), collections.Counter()
        for code, freq in freqs.items():
            c[code // size] += freq
            d[code // size] += 1
        seen.append(c)
        types.append(d)
    bits, previous = [], 0
    for i, letter in enumerate(text):
        idx = latin["alphabet"].index(letter)
        p = 1 / size
        for order in range(min(i, 4) + 1):
            h = previous % (size**order)
            distinct = types[order][h]
            if distinct:
                p = (totals[order][h * size + idx] + distinct * p) / (
                    seen[order][h] + distinct
                )
        bits.append(math.log2(p))
        previous = (previous * size + idx) % (size**4)
    return math.fsum(bits) / len(text)


def _string_threshold(parts, letters):
    import math

    return math.fsum(c * math.log2(c / len(parts)) for c in Counter(parts).values()) / letters


def _a_example():
    """Replay the published Latin fixture without importing or running the repository."""
    import random

    fixture = "tests/judge/test_judge_cases.py"
    model = "data/corpora/latin/model.npz"
    listing = "data/corpora/latin/frozen.json"
    source = raw(fixture).split(
        "def test_the_same_letters_can_get_different_decisions"
    )[1]
    match = re.search(r"random\.Random\((\d+)\)\.choices\(words, k=(\d+)\)", source)
    assert match and "assert [v.d for v in new] == [True, False]" in source
    seed, count = map(int, match.groups())
    latin = read(listing)
    words = random.Random(seed).choices(list(dict.fromkeys(latin["words"])), k=count)
    text = "".join(words)
    n = len(text)
    k = max(int(k) for k in latin["T"] if int(k) <= n)
    score = _latin_score(latin, model, text)
    t1 = latin["T"][str(k)]
    t2letters, t2words = _string_threshold(text, n), _string_threshold(words, n)
    assert t1 <= t2letters <= score < t2words
    add(
        "A2.example.seed",
        seed,
        fixture,
        "test_the_same_letters_can_get_different_decisions_under_the_official_rule, latin",
    )
    add("A2.example.words", count, fixture, "Random(seed).choices(..., k)")
    add("A2.example.letters", n, listing, "words, concatenate the Latin fixture draws")
    add(
        "A2.example.F",
        score,
        model,
        "steps, counts. Recompute Witten–Bell on the Latin fixture. Double precision.",
    )
    add("A2.example.T1", t1, listing, f"T.{k}")
    for name, value in (("letters", t2letters), ("words", t2words)):
        add(
            "A2.example.T2." + name,
            value,
            listing,
            "words, Latin fixture, sum(c log2(c/M))/N by " + name,
        )


_a_example()


def record(name, value, file, key):
    add("layout." + name, value, file, key)


def fields(name, file, *path, keys=()):
    node = read(file)
    for part in path:
        node = node[part]
    for k in keys or node:
        number = node[k]
        if type(number) in (int, float):
            record(name + "." + k, number, file, " / ".join(map(str, (*path, k))))


def _layout_sheets(code, sheet_file):
    # Count positions independently of the saved summaries. Treat a line start
    # and a <~> as neither a mark nor an ordinary space. See restart.cut.
    old = set(re.search(r'OLD_SHEETS = frozenset\("([^"]+)"', raw(code))[1].split())
    pages = {
        r["page"]: r["sheet"]
        for r in csv.DictReader(raw(sheet_file).splitlines())
        if r["use"] == "open"
    }
    remaining = set(pages.values()) - old
    units = read("results/p2/units.json")["layouts"]
    fit = {s for u in units.values() for s in u["solving"]["sheets"]}
    judged = {s for u in units.values() for s in u["judged"]["sheets"]}
    assert old == fit and judged <= remaining
    record("earlier.search_sheets", len(old), code, "OLD_SHEETS")
    record(
        "remaining.sheets",
        len(remaining),
        sheet_file,
        "distinct open sheets outside " + code + " OLD_SHEETS",
    )
    record(
        "calibration.layouts",
        len(judged),
        "results/p2/units.json",
        "union of layouts.*.judged.sheets outside OLD_SHEETS",
    )
    return old, pages, remaining

def _photo_overlap(score, skips, skipped, lines, lock, plan, source, photo):
    picture_pages = score["agreement"]["ZL"]["pages"]
    assert set(picture_pages) == set(skips)
    shared = sum(row[2] for row in lines if row[1] in picture_pages)
    skip_key = (f"answers.*.skip on original pages in {plan}, eligible marks in {source} "
                "indexed by page and sequential paragraph line")
    record("photo.overlap.skipped_by_line", dict(skipped), lock, skip_key)
    record("photo.overlap.skipped_marks", sum(skipped.values()), lock, skip_key + ", sum")
    record("photo.overlap.comparable_marks", shared - sum(skipped.values()), lock,
           skip_key + ", page total minus skipped")
    for label, i in (("marks", 2), ("hits", 3)):
        record(
            "photo.overlap." + label,
            sum(x[i] for x in lines if x[1] in picture_pages),
            source,
            "eligible "
            + label
            + " on pages in "
            + photo
            + " agreement.ZL.pages, not matched addresses",
        )


def _example_mark(source, g, gfile):
    example = next(
        line for line in raw(source).splitlines() if line.startswith("<f11v.2,")
    )
    assert "dam<->ykchy.dain" in example
    record(
        "example.line",
        int(example.split(".")[1].split(",")[0]),
        source,
        "f11v.2, dam<->ykchy.dain",
    )
    record(
        "old.eligible_sheets",
        g["old_sheets_for_reference"]["y + k/t/p/f"]["sheets"],
        gfile,
        "old_sheets_for_reference / y + k/t/p/f / sheets",
    )


def layout_numbers():
    """Recalculate the main line comparison, then audit its checks and the photographs."""
    gfile = "results/g/restart.json"
    photo = "results/v/score-1b.json"
    close = "results/v/closing.json"
    source = "data/open/text/ZL3b-n.txt"
    sheet_file = "data/sheets.csv"
    code = "routes/g/restart.py"
    g = read(gfile)
    primary = g["primary"]
    score = read(photo)
    closing = read(close)
    old, pages, remaining = _layout_sheets(code, sheet_file)

    plan = "results/v/reader.json"
    reader = read(plan)
    lock = "results/v/reader.lock.json"
    replies = read(lock)["answers"]
    skips = {
        page["page"]: replies[identifier]["skip"]
        for identifier, page in reader["pages"].items() if not page["copy"]
    }
    lines, skipped, initial_y = _count_lines(source, pages, remaining, skips)
    assert len(lines) == primary["lines"]
    sheet_names = sorted({row[0] for row in lines})
    checked = {
        sheet: [sum(row[i] for row in lines if row[0] == sheet) for i in range(2, 6)]
        for sheet in sheet_names
    }
    assert checked == primary["by_sheet"]
    _initial_y(g, gfile, primary, initial_y, source)
    _sign_test(g, gfile, primary, checked, lines, sheet_names, source)
    _sheet_estimates(primary, gfile, lines, sheet_names, checked, code, sheet_file, source)
    _photo_overlap(score, skips, skipped, lines, lock, plan, source, photo)
    _example_mark(source, g, gfile)
    _earlier_lines(g, gfile)
    _main_counts(g, gfile, primary, code)
    _other_comparisons(g, gfile, primary)
    _cut_outs()
    _photo_agreement(close, closing, score)
    _photo_differences(reader, plan, closing, pages, old)
    _strip_pilot(close, closing)
    _page_controls(photo, score, close, closing)
    _width_pilot(close, closing)


def _count_lines(source, pages, remaining, skips):
    line_number, skipped, initial_y = Counter(), Counter(), Counter()
    lines = []
    for line in raw(source).splitlines():
        loc = re.fullmatch(r"<(f\w+)\.(\w+),.P\w?(?:;\w)?>\s*(.*)", line)
        if not loc or pages[loc[1]] not in remaining:
            continue
        page, _locus, text = loc.groups()
        line_number[page] += 1
        pending = "first"
        seen = False
        counts = [0, 0, 0, 0]  # marks, hits, spaces, hits
        y_counts = Counter()
        for part in re.split(r"(<[-~]>)", re.sub(r"<!.*?>", "", text)):
            if part in ("<->", "<~>"):
                if seen and pending != "<->":
                    pending = part
                continue
            part = re.sub(r"<.*?>", "", part)
            part = re.sub(r"\[([^:\]]*):[^\]]*\]", r"\1", part)
            part = re.sub(r"[{}',]", "", part).lower()
            part = re.sub(r"@\d+;", "#", part)
            part = re.sub(r"c[tkpf]h", "J", part)  # a joined tall glyph
            part = re.sub(r"ch|sh", "#", part)
            for word in re.findall(r"[^.\s]+", part):
                if pending in ("<->", ".") and "?" not in word[:2]:
                    index = 0 if pending == "<->" else 2
                    counts[index] += 1
                    counts[index + 1] += word[:2] in {"yk", "yt", "yp", "yf"}
                    y_counts[index, "all"] += word.startswith("y")
                    y_counts[index, "joined"] += word.startswith("yJ")
                pending, seen = ".", True
        m, hm, s, hs = counts
        if m and s:
            lines.append((pages[page], page, m, hm, s, hs))
            initial_y.update(y_counts)
            if line_number[page] in skips.get(page, []):
                skipped[f"{page}.{line_number[page]}"] += m
    return lines, skipped, initial_y


def _initial_y(g, gfile, primary, initial_y, source):
    # _y_not_tall excludes joined tall forms as well as plain ones. The
    # conditional shares in §5.4 omit those joined forms from the denominator.
    no_tall = g["features"]["y, then no tall sign"]
    with_joined = g["features"]["y + k/t/p/f, benched too"]
    for group in (no_tall, with_joined):
        assert all(group[k] == primary[k] for k in ("lines", "places", "spaces"))
    for index, place, field in ((0, "marks", "hits"), (2, "spaces", "hits_at_spaces")):
        label = "initial_y." + place + "."
        total = initial_y[index, "all"]
        joined = initial_y[index, "joined"]
        assert total == with_joined[field] + no_tall[field]
        assert joined == with_joined[field] - primary[field]
        assert total - joined == primary[field] + no_tall[field]
        key = f"{field} in primary and features, checked against {source} on eligible lines"
        record(label + "all", total, gfile, key + ", including joined tall forms")
        record(label + "joined", joined, gfile, key + ", benched too minus primary")
        record(label + "excluding_joined", total - joined, gfile,
               key + ", primary plus y, then no tall sign")
        record(label + "plain_over_eligible", [primary[field], total - joined], gfile,
               key + ", primary / (primary + y, then no tall sign)")
        record(label + "plain_over_all", [primary[field], total], gfile,
               key + ", primary / (benched too + y, then no tall sign)")


def _sign_test(g, gfile, primary, checked, lines, sheet_names, source):
    from fractions import Fraction

    # Enumerate signs from unrounded line contributions, including negative
    # ones. Zero contributions do not add a distinct sign choice.
    surplus = {
        name: sum(Fraction(hm * s - m * hs, m + s)
                  for sheet, _, m, hm, s, hs in lines if sheet == name)
        for name in sheet_names
    }
    for label, group in (("primary", primary), ("currier.A", g["by_language"]["A"]),
                         ("currier.B", g["by_language"]["B"])):
        ids = group["by_sheet"]
        assert all(checked[sheet] == ids[sheet] for sheet in ids)
        values = [surplus[sheet] for sheet in ids if surplus[sheet]]
        sums = [Fraction(0)]
        for value in values:
            sums = [x + sign * value for x in sums for sign in (-1, 1)]
        observed = sum(values)
        tail = sum(x >= observed for x in sums)
        assert tail / len(sums) == group["p_sheet_flip"]
        detail = (f"{label} by_sheet in {gfile}, sum (hm*s-m*hs)/(m+s) over lines "
                  "per sheet, enumerate both signs of nonzero sums")
        for suffix, value in (
            ("zero_sheets", [s for s in ids if not surplus[s]]),
            ("nonzero_count", len(values)),
            ("patterns", len(sums)),
            ("at_least_observed", tail),
            ("minimum_p", 1 / len(sums)),
        ):
            record(f"{label}.flip.{suffix}", value, source, detail + ", " + suffix)
    for sheet, values in checked.items():
        for i, key in enumerate(("marks", "hits", "spaces", "space_hits")):
            record(
                "sheet." + sheet + "." + key,
                values[i],
                gfile,
                f"primary.by_sheet.{sheet}[{i}], checked against {source}",
            )


def _sheet_estimates(primary, gfile, lines, sheet_names, checked, code, sheet_file, source):
    def weighted(skip=None):
        terms = [
            (m * s / (m + s), hm / m - hs / s)
            for sheet, _, m, hm, s, hs in lines
            if sheet != skip
        ]
        return 100 * sum(w * d for w, d in terms) / sum(w for w, d in terms)

    assert round(weighted(), 2) == primary["excess_points"]
    omission = {sheet: weighted(sheet) for sheet in sheet_names}
    for name, val in (("min", min(omission.values())), ("max", max(omission.values()))):
        record(
            "omit." + name,
            round(val, 1),
            source,
            f"{name} line-weighted difference in points over omitted sheets ({sheet_file}, {code} OLD_SHEETS)",
        )
    record(
        "pooled.points",
        round(
            100
            * (
                primary["hits"] / primary["places"]
                - primary["hits_at_spaces"] / primary["spaces"]
            ),
            1,
        ),
        gfile,
        "primary, 100*(hits/places - hits_at_spaces/spaces)",
    )
    record(
        "sheets_without_hit",
        sum(x[1] == 0 for x in checked.values()),
        gfile,
        "primary.by_sheet, count with hits = 0",
    )


def _earlier_lines(g, gfile):
    eye = g["marks_set_by_eye"]["places"]
    record(
        "first.total",
        eye["both"] + eye["eye only"],
        gfile,
        "marks_set_by_eye.places, both + eye only",
    )
    fields("first", gfile, "marks_set_by_eye", "places")
    # The earlier columns in Table 4a combine two disjoint sets of lines.
    other = g["marks_set_by_eye"]["marks_on_old_sheets_that_the_eye_did_not_annotate"]
    earlier_counts = g["after_the_count"]["old"]["y + k/t/p/f"]
    for idx, (label, left, right) in enumerate((
        ("marks", "both", "ZL only"),
        ("hits", "both, y + tall", "ZL only, y + tall"),
        ("spaces", "neither", "eye only"),
        ("hits_at_spaces", "neither, y + tall", "eye only, y + tall"),
    )):
        annotated = eye[left] + eye[right]
        record(
            "earlier.annotated." + label, annotated, gfile,
            f"marks_set_by_eye.places: {left} + {right}",
        )
        rest = ("places", "hits", "spaces", "hits_at_spaces")[idx]
        assert annotated + other[rest] == earlier_counts[idx]
    fields("earlier.IT", gfile, "marks_of_IT_and_ZL_on_old_lines")
    agreement = g["marks_of_IT_and_ZL_on_old_lines"]
    for label, field in (("marked_by_either", "lines"), ("equal_positive", "equal")):
        record("earlier.IT." + label, agreement[field] - agreement["none in either"],
               gfile, f"marks_of_IT_and_ZL_on_old_lines, {field} minus none in either")


def _beginning_counts(g, gfile):
    earlier = g["after_the_count"]["old"]
    record(
        "earlier.extra_space",
        earlier["bare k/t/p/f"][2] - earlier["y + k/t/p/f"][2],
        gfile,
        "after_the_count.old, bare denominator at spaces minus two-sign denominator",
    )
    for part, groups in g["after_the_count"].items():
        for label, values in groups.items():
            key = "after_the_count / " + part + " / " + label
            for i, name in enumerate(("marks", "hits", "spaces", "space_hits")):
                record(
                    f"beginnings.{part}.{label}.{name}", values[i], gfile, f"{key}[{i}]"
                )
            for i, suffix in ((0, "mark"), (2, "space")):
                record(
                    f"beginnings.{part}.{label}.{suffix}_pct",
                    round(100 * values[i + 1] / values[i], 1),
                    gfile,
                    f"{key}, 100 * [{i + 1}]/[{i}]",
                )


def _main_counts(g, gfile, primary, code):
    record("primary.verdict", g["verdict"], gfile, "verdict")
    fields(
        "primary",
        gfile,
        "primary",
        keys=(
            "lines",
            "sheets",
            "places",
            "hits",
            "spaces",
            "hits_at_spaces",
            "p_sheet_flip",
            "p_exchange",
            "excess_points",
            "low_not_rounded",
            "high_not_rounded",
        ),
    )
    record(
        "primary.sheet_p",
        round(primary["p_sheet_flip"], 4),
        gfile,
        "primary.p_sheet_flip, rounded",
    )
    record(
        "primary.exchange_p",
        round(primary["p_exchange"], 7),
        gfile,
        "primary.p_exchange, rounded",
    )
    record("primary.level_percent", 100 * g["level"], gfile, "100 * level")
    limits = [
        float(x)
        for x in re.search(r"drawn @ size\), \[([\d., ]+)\]", raw(code))[1].split(",")
    ]
    record(
        "interval.percent",
        max(limits) - min(limits),
        code,
        "summary: upper percentile minus lower percentile",
    )
    thresholds = re.search(
        r"return min\(i, (\d+)\), min\(len\(ln.words\) - 1 - i, (\d+)\)", raw(code)
    )
    for k, value in zip(("before", "after"), thresholds.groups(), strict=True):
        record("position." + k, int(value), code, "same_place, cap on words " + k)
    _beginning_counts(g, gfile)


def comparison(name, file, *path):
    obj = read(file)
    for part in path:
        obj = obj[part]
    fields(
        name,
        file,
        *path,
        keys=("sheets", "places", "hits", "spaces", "hits_at_spaces"),
    )
    for k in ("excess_points", "low_not_rounded", "high_not_rounded"):
        if k in obj:
            record(
                name + "." + k + ".points",
                round(obj[k], 1),
                file,
                " / ".join((*path, k)) + ", rounded once",
            )


def _neighbour_checks(g, gfile):
    for k, name in (("IT, its own marks", "IT"), ("GC read at the marks of ZL", "GC")):
        comparison(name, gfile, "by_transliteration", k)
    fields(
        "GC.excluded",
        gfile,
        "by_transliteration",
        "marks of ZL not read in GC, other number of words in the line",
    )
    for k in ("one_space_earlier", "one_space_later"):
        fields(k, gfile, k, keys=("places", "hits"))
    fields("neighbours", gfile, "marks_between_two_ordinary_spaces")
    fields(
        "joining",
        gfile,
        "divided_word",
        "new",
        "y + tall after mark",
        keys=("places", "both parts joined", "joined without the y"),
    )
    for f in ("bare k/t/p/f", "y + k/t/p/f"):
        data = g["line_starts"]["line inside a paragraph"][f]
        for total, hits in (("places", "hits"), ("spaces", "hits_at_spaces")):
            record(
                f"start.{f}.{total}_pct",
                round(100 * data[hits] / data[total], 1),
                gfile,
                f"line_starts / line inside a paragraph / {f}, 100 * {hits}/{total}",
            )
    left = "results/g/restart-left-sign.json"
    fields("preceding", left, "new", keys=("readable marks",))
    comparison(
        "preceding.matched", left, "new", "same sheet and last sign", "same last sign"
    )
    base = read(left)["new"]["same sheet and last sign"]["same marks, any last sign"]
    record(
        "preceding.baseline",
        round(base["excess_points"], 1),
        left,
        "new / same sheet and last sign / same marks, any last sign / excess_points",
    )
    record(
        "preceding.y",
        read(left)["new"]["by last sign"]["y"][1],
        left,
        "new / by last sign / y[1]",
    )


def _other_comparisons(g, gfile, primary):
    for desc in ("y + k/t/p/f, benched too", "y, then no tall sign", "d on both sides"):
        comparison("secondary." + desc, gfile, "features", desc)
    for desc in g["by_length"]:
        comparison("length." + desc, gfile, "by_length", desc)
    for position in ("mark", "space"):
        fields("length." + position, gfile, "lengths", position, "all")
    for desc in ("y + k/t/p/f", "bare k/t/p/f"):
        fields(
            "paragraph." + desc,
            gfile,
            "line_starts",
            "first line of a paragraph",
            desc,
            keys=("places", "hits"),
        )
    comparison(
        "earlier.unannotated",
        gfile,
        "marks_set_by_eye",
        "marks_on_old_sheets_that_the_eye_did_not_annotate",
    )
    record(
        "primary.without_F1",
        round(primary["p_exchange_without_strongest_sheet"], 5),
        gfile,
        "primary.p_exchange_without_strongest_sheet, rounded to 5 places",
    )

    comparison("main", gfile, "primary")
    comparison("o", gfile, "features", "o + k/t/p/f")
    for k in ("same_place_in_the_line", "same_line_and_word_length"):
        comparison(k, gfile, k)
    for k in ("A", "B", "-"):
        comparison("currier." + k, gfile, "by_language", k)
    record("currier.unclassified_ids", sorted(g["by_language"]["-"]["by_sheet"]),
           gfile, "by_language / - / by_sheet keys")
    for lang in "AB":
        fields("currier." + lang, gfile, "by_language", lang, keys=("p_sheet_flip",))
    fields("herbal", gfile, "by_section", "H", keys=("hits", "places", "sheets"))
    fields("start.inside", gfile, "line_starts", "line inside a paragraph",
           "y + k/t/p/f", keys=("sheets", "places", "hits", "spaces", "hits_at_spaces"))
    _neighbour_checks(g, gfile)


def _cut_outs():
    # Regrade only the recorded observations. No new observer sessions.
    path = "results/g/picture/"
    sample = read(path + "sample.json")
    wrong = set(read(path + "places.json")["wrong"])
    record(
        "ink.total", len(sample), path + "sample.json", "number of selected cut-outs"
    )
    record("ink.misplaced", len(wrong), path + "places.json", "length of wrong")
    record("ink.excluded_ids", sorted(wrong), path + "places.json", "wrong")
    record("ink.kept", len(sample) - len(wrong), path + "sample.json",
           "sample count minus length of wrong in places.json")
    for group, count in Counter(item["group"] for item in sample).items():
        record(
            "ink." + group + ".selected",
            count,
            path + "sample.json",
            "count by group = " + group,
        )
        use = {x["number"] for x in sample if x["group"] == group} - wrong
        positive = set()
        for who in ("astra", "fable"):
            answers = read(path + "answers-" + who + ".json")
            assert {x["number"] for x in answers} == {x["number"] for x in sample}
            yes = sum(
                x["before"] == "whole" and x["like_a"]
                for x in answers
                if x["number"] in use
            )
            result = read(path + "result.json")[who][group]
            assert (len(use), yes) == (result["graded"], result["whole sign like A"])
            positive.update(use.difference(result["not a whole sign like A"]))
            fields(
                "ink." + group + "." + who,
                path + "result.json",
                who,
                group,
                keys=("graded", "whole sign like A"),
            )
        if group == "bare tall at a space":
            record(
                "ink.bare_positive", len(positive), path + "result.json",
                "bare tall at a space in sample.json, excluding wrong in places.json: "
                "count distinct cut-outs missing from at least one grader's 'not a whole sign like A' list",
            )


def _photo_agreement(close, closing, score):
    fields(
        "photo",
        close,
        "layout",
        keys=(
            "pages",
            "sheets",
            "recognised_pages",
            "repeat_pages",
            "correct_control_items",
            "offered_control_items",
        ),
    )
    fields("photo.repeat", close, "layout", "repeat", keys=("compared", "same_count"))
    for src in ("ZL", "IT"):
        total = closing["layout"][src]["total"]
        fields(
            "photo." + src,
            close,
            "layout",
            src,
            "total",
            keys=("offered", "skipped", "compared", "same_count", "both", "either"),
        )
        other = score["agreement"][src]["total"]
        assert total["both"] == other["bands_both"]
        assert (
            total["either"]
            == other["bands_reader"] + other["bands_other"] - other["bands_both"]
        )
        assert (total["compared"], total["same_count"]) == (
            other["compared"],
            other["same_count"],
        )
        count = total["same_count"] - (total["compared"] - total["either"])
        key = f"layout.{src}.total, same_count - (compared - either)"
        record("photo." + src + ".same_interrupted", count, close, key)
        record(
            "photo." + src + ".same_interrupted_pct",
            round(100 * count / total["either"], 1),
            close,
            key + ", as percent of either",
        )
    fields("photo.IT", close, "layout", "IT", "incompatible")


def _photo_differences(reader, plan, closing, pages, old):
    controls = set(reader["controls"])
    calls = reader["calls"]
    record("photo.calls", len(calls), plan, "length of calls")
    record(
        "photo.calls_with_controls",
        sum(
            any(x.removesuffix(".png") in controls for x in call["images"])
            for call in calls
        ),
        plan,
        "calls containing at least one image from controls",
    )
    differences = "results/v/differences.md"
    rows = [
        line.split("|")
        for line in raw(differences).splitlines()
        if line.startswith("| f")
    ]
    assert (
        len(rows)
        == closing["layout"]["ZL"]["total"]["compared"]
        - closing["layout"]["ZL"]["total"]["same_count"]
    )
    record("photo.differing", len(rows), differences, "number of inspection rows")
    for label, n in Counter(row[-2].strip() for row in rows).items():
        record(
            "photo.favour." + label, n, differences, "count of My judgment = " + label
        )
    record(
        "photo.hole",
        sum(r[1].strip() == "f99v" and "hole" in r[5] for r in rows),
        differences,
        "f99v rows describing the hole in the parchment",
    )
    assert pages["f99v"] in old
    _second_look(rows)


def _second_look(rows):
    second = "results/v/second-look.json"
    blind = read(second)
    summary = blind["summary"]
    observer_keys = sorted(k for k in summary if k.startswith("observer"))
    record("photo.second_look.observers", len(observer_keys), second,
           "number of observer entries in summary")
    fields("photo.second_look.differ", second, "summary", "differ")
    fields("photo.second_look.agree", second, "summary", "agree")
    # Recount the disputed lines from the recorded responses.
    disputed = {(r[1].strip(), int(r[2])): (int(r[3]), int(r[4])) for r in rows}
    observed = Counter()
    tasks = set()
    unsure = Counter()
    for task in blind["tasks"]:
        page_id, line_id = task["task"].split(" line ")
        address = (blind["pages"][page_id], int(line_id))
        assert address not in tasks
        tasks.add(address)
        if address in disputed:
            astra, zl = disputed[address]
            first, second_count = (task[k]["count"] for k in observer_keys)
            if first != second_count:
                outcome = "split"
            else:
                outcome = "A" if first == astra else "Z" if first == zl else "N"
            observed[outcome] += 1
            if any(not task[k]["sure"] for k in observer_keys):
                unsure[outcome] += 1
    assert observed == summary["differ"] and disputed.keys() <= tasks
    assert len(tasks) - len(disputed) == summary["agree"]["n"]
    record("photo.second_look.disputed", sum(observed.values()), second,
           "sum of summary.differ, checked against tasks and results/v/differences.md")
    record("photo.second_look.total", len(tasks), second, "distinct page and line pairs in tasks")
    record("photo.second_look.unsure", sum(unsure.values()), second,
           "tasks matching results/v/differences.md with at least one observer unsure")
    for label, who in (("A", "Astra"), ("Z", "ZL")):
        record("photo.second_look.unsure." + label, unsure[label], second,
               f"tasks in results/v/differences.md where both counts match {who} and at least one sure flag is false")


def _pilot_attempts(closing):
    pilot_log = "results/v/runs/flank-pilot/calls.jsonl"
    attempts = [json.loads(row) for row in raw(pilot_log).splitlines() if row.strip()]
    assert {a["run_id"]: a["attempt"] for a in attempts if a["outcome"] == "ok"} == (
        closing["starts"]["valid_attempts"]
    )
    for attempt in sorted({r["attempt"] for r in attempts}):
        by_outcome = Counter(r["outcome"] for r in attempts if r["attempt"] == attempt)
        assert sum(by_outcome.values()) == closing["starts"]["calls"]
        for k in ("failed", "ok"):
            record(f"sign.pilot.attempt_{attempt}.{k}", by_outcome[k], pilot_log,
                   f"count where attempt={attempt}, outcome={k}")


def _strip_pilot(close, closing):
    _pilot_attempts(closing)
    fields("sign.pilot.strict", close, "starts", "strict", "controls")
    fields("sign.pilot.strict.f1r", close, "starts", "strict", "format")
    starts = closing["starts"]
    strict = starts["strict"]["controls"]
    assert starts["failed_calls"] + starts["valid_calls"] == starts["calls"]
    assert starts["valid_answer_all_unknown"] and strict["correct_letters"] == 0
    assert strict["letters"] == starts["ignoring_unclear"][0]["controls"]["total"]

    for i, attempt in enumerate(closing["starts"]["ignoring_unclear"]):
        for source_name in ("controls", "f1r"):
            label = f"strips.{source_name}.{i + 1}"
            fields(
                label,
                close,
                "starts",
                "ignoring_unclear",
                i,
                source_name,
                keys=("total", "correct", "unknown", "wrong"),
            )
            item = attempt[source_name]
            assert item["total"] == item["correct"] + item["wrong"] + item["unknown"]
            record(
                label + ".named",
                item["total"] - item["unknown"],
                close,
                f"starts.ignoring_unclear[{i}].{source_name}, total minus unknown",
            )
    record(
        "strips.f1r.count",
        len(closing["starts"]["ignoring_unclear"][0]["f1r_correct_by_line"]),
        close,
        "length of starts.ignoring_unclear[0].f1r_correct_by_line",
    )
    fields(
        "sign.pilot",
        close,
        "starts",
        keys=("calls", "attempts", "valid_calls", "failed_calls", "required"),
    )
    record(
        "sign.pilot.required_pct",
        100 * closing["starts"]["required"],
        close,
        "100 * starts.required",
    )


def _page_controls(photo, score, close, closing):
    fields(
        "sign.page",
        photo,
        "controls",
        keys=("letters", "correct_letters", "character_share", "cross", "miss", "blank", "joined"),
    )
    controls_page = score["controls"]
    assert controls_page["pass"] and not controls_page["address_pass"]
    assert controls_page["character_share"] == controls_page["correct_letters"] / controls_page["letters"]
    record("sign.page.correct_percent", round(100 * controls_page["character_share"], 1),
           photo, "100 * controls.correct_letters / controls.letters, rounded to one decimal")
    match("layout.sign.page.required_percent", "results/v/contract.md",
          r"(\d+)% flank characters correct across detected crossings for address scoring")
    for i, n in enumerate(closing["starts"]["contract_1_correct"]):
        record(f"sign.first_pilot.{i + 1}", n, close, f"starts.contract_1_correct[{i}]")
        pilot = "results/v/reader-pilot" + ("-2" if i else "") + "-score.json"
        assert read(pilot)["controls"]["correct_letters"] == n
        fields(
            f"sign.first_pilot.{i + 1}",
            pilot,
            "controls",
            keys=("letters", "character_share"),
        )


def _width_order(close, closing):
    fields("width", close, "test_3", keys=("veto", "contract_2_calls"))
    record(
        "width.veto_pct", 100 * closing["test_3"]["veto"], close, "100 * test_3.veto"
    )
    fields(
        "width.simulation",
        close,
        "test_3",
        "simulation_at_97_percent",
        keys=("original_percent",),
    )
    fields(
        "width.simulation",
        close,
        "test_3",
        "simulation_at_97_percent",
        "review",
        keys=("joint_percent",),
    )
    for sample_name, pair in closing["test_3"]["inverse_orders"].items():
        for i, n in enumerate(pair):
            record(
                f"width.order.{sample_name}.{i}",
                n,
                close,
                f"test_3.inverse_orders.{sample_name}[{i}]",
            )


def _width_pilot(close, closing):
    for i, n in enumerate(closing["test_3"]["contract_1_sites_found"]):
        record(f"width.sites.{i + 1}", n, close, f"test_3.contract_1_sites_found[{i}]")
    findings = "results/v/findings.md"
    for k, pattern in (
        ("masked.loss", r"lost all (\d+) unpainted crossings"),
        ("width.sites", r"Gap pilots located .*? of (\d+) sites"),
        ("group.required_pct", r"We required (\d+)%"),
        ("group.simulated_pct", r"At (\d+)% simulated accuracy"),
    ):
        record(
            k, int(re.search(pattern, raw(findings))[1]), findings, "match " + pattern
        )
    retained, passed = closing["test_2"]["powered_of_joint_passes_at_97_percent"]
    record(
        "group.retained_pct",
        round(100 * retained / passed, 2),
        close,
        "test_2.powered_of_joint_passes_at_97_percent, 100 * [0]/[1]",
    )
    record(
        "group.retained",
        retained,
        close,
        "test_2.powered_of_joint_passes_at_97_percent[0]",
    )
    record(
        "group.passed", passed, close, "test_2.powered_of_joint_passes_at_97_percent[1]"
    )
    _width_order(close, closing)


layout_numbers()


def layout_calibration():
    plan = "results/g/restart-prediction.md"
    script = "routes/g/restart_made.py"
    check = "results/g/restart-check.json"
    result = "results/g/restart.json"
    check_data = read(check)
    follow = read(result)
    _earlier_hits(script)
    levels = [float(x) for x in re.search(r"^STRICTER = \(([\d., ]+)\)", raw(script), re.MULTILINE)[1].split(",")]
    levels.append(float(re.search(r"^LEVEL = ([\d.]+)", raw(script), re.MULTILINE)[1]))
    assert levels[-1] == follow["level"]
    add("layout.plan.candidate_percent", [100 * x for x in levels], script,
        "100 × each of STRICTER and LEVEL")
    items = re.findall(r"^(\d+)\. ", raw(plan).split("## Secondary")[1], re.MULTILINE)
    add("layout.plan.secondary_items", list(map(int, items)), plan,
        "numbered items in Secondary, without a verdict")
    add("layout.check.halves", len(check_data), check, "number of sets of earlier lines")
    target = int(re.search(r"effect in at least (\d+)% of made texts", raw(plan))[1])
    qualifying = []
    for level in levels:
        metric = "found_by_exchange" + ("" if level == levels[-1] else f"_at_{level}")
        planted = [batch[family + ", half the effect"] for batch in check_data.values()
                   for family in ("markov", "copying")]
        counts = [r[metric] for r in planted]
        add(f"layout.check.planted.at_{level}", counts, check,
            f"half 1 then half 2, markov then copying with half the effect, {metric}")
        if all(100 * r[metric] >= target * r["texts"] for r in planted):
            qualifying.append(level)
    assert qualifying == [follow["level"]]
    add("layout.check.qualifying_percent", [100 * x for x in qualifying], check,
        f"candidate levels detecting the planting in at least {target}% of each set ({plan})")
    for half, data in [*check_data.items(), ("follow_up", follow["made_texts_on_these_lines"])]:
        src = result if half == "follow_up" else check
        key = "made_texts_on_these_lines" if half == "follow_up" else half
        for family in ("markov", "copying"):
            for condition in ("no rule", "half the effect"):
                cell = f"{family}, {condition}"
                row = data[cell]
                prefix = f"layout.check.{half}.{family}.{condition}."
                for field in ("texts", "found_by_exchange"):
                    add(prefix + field, row[field], src, f"{key} / {cell} / {field}")
                add(prefix + "percent", 100 * row["found_by_exchange"] / row["texts"], src,
                    f"{key} / {cell}, 100 × found_by_exchange / texts")


def _earlier_hits(script):
    earlier = "results/g/restart-first-marks.tsv"
    rows = list(csv.DictReader(raw(earlier).splitlines(), delimiter="\t"))
    add("layout.first.lines", len({r["locus"] for r in rows}), earlier, "distinct locus")
    shares = []
    for kind in ("drawing", "same-line"):
        part = [r for r in rows if r["region"] == kind]
        hits = sum(r["right_start"] == "y+tall" for r in part)
        pct = round(100 * hits / len(part), 1)
        shares.append(pct)
        prefix = "layout.first." + kind + "."
        key = f"region={kind}"
        add(prefix + "places", len(part), earlier, key + ", count")
        add(prefix + "hits", hits, earlier, key + ", right_start=y+tall")
        add(prefix + "percent", pct, earlier, key + ", 100 * hits/places to one decimal")
    for phase, batches in (("initial", ("1", "2")), ("later", ("3",))):
        marks = [r for r in rows if r["region"] == "drawing" and r["batch"] in batches]
        positive = [r for r in marks if r["right_start"] == "y+tall"]
        prefix = "layout.first." + phase + "."
        key = "region=drawing, batch in " + ", ".join(batches)
        add(prefix + "places", len(marks), earlier, key + ", count")
        add(prefix + "hits", len(positive), earlier, key + ", right_start=y+tall")
        if phase == "later":
            add(prefix + "f45v_hits", sum(r["page"] == "f45v" for r in positive),
                earlier, key + ", right_start=y+tall, page=f45v")
    half = re.search(r"^HALF_EFFECT, HALF_EFFECT_POINTS = ([\d.]+), ([\d.]+)", raw(script), re.MULTILINE)
    chance, points = map(float, half.groups())
    assert round((shares[0] - shares[1]) / 2, 2) == points == round(100 * chance, 2)
    add("layout.plan.plant_chance", chance, script, "HALF_EFFECT in plant")
    add("layout.plan.plant_points", points, script,
        "HALF_EFFECT_POINTS, half the difference of the two rounded percentages in " + earlier)


layout_calibration()

for label, pattern in (
    ("minimum_marks", r"Minimum:\*\* (\d+) marks"),
    ("minimum_sheets", r"Minimum:\*\* \d+ marks on (\d+) sheets"),
    ("power_pct", r"effect in at least (\d+)% of made texts"),
):
    match("layout.plan." + label, "results/g/restart-prediction.md", pattern)
match("A3.single.numerator", "routes/b/tables.py", r"^SINGLES = (\d+) /")
match("A3.single.denominator", "routes/b/tables.py", r"^SINGLES = \d+ / (\d+)")


# The plot script separately recomputes the unrounded data and quartiles
# using the released judge. Keep this register usable without Matplotlib.
def figure_one():
    source = "results/a/ranges.json"
    finals = {
        r["run"]
        for r in lines("results/a/final_runs.jsonl")
        if r["event"] == "finished"
    }
    n = 0
    for entry in read(source):
        run = entry["run"]
        if run not in finals or not entry["cell"].endswith("-free"):
            continue
        status = f"results/a/{run}/status.json"
        n += 1
        for result in read(status)["rules"]:
            version = result["rule"]
            prefix = f"figure1.{entry['cell']}.{version}."
            for kind, span in entry["over"][version].items():
                add(
                    prefix + kind,
                    span,
                    source,
                    f"run={run}, over.{version}.{kind}, rounded endpoints",
                )
            for sample, data in result["manuscript"].items():
                add(
                    prefix + sample,
                    data["over"],
                    status,
                    f"rules[rule={version}].manuscript.{sample}.over",
                )
    assert n == 5
    add(
        "figure1.conditions",
        n,
        source,
        "free rows also present in results/a/final_runs.jsonl as finished",
    )


figure_one()
match(
    "open.holdout_order",
    "results/h/astra/logs/log.md",
    r"Reserve every (third) sorted sheet",
    str,
)


def strip_checks():
    source = "results/v/closing.json"
    for index, row in enumerate(read(source)["starts"]["ignoring_unclear"]):
        values = row["f1r_correct_by_line"]
        assert sum(values) == row["f1r"]["correct"]
        for line, value in enumerate(values, 1):
            add(
                f"layout.strips.f1r.{index + 1}.line_{line}",
                value,
                source,
                f"starts.ignoring_unclear[{index}].f1r_correct_by_line[{line - 1}]",
            )


strip_checks()

result_file = HERE / "numbers.json"
result_file.write_text(
    json.dumps(records, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
    encoding="utf-8",
    newline="\n",
)
print(f"{len(records)} records written to {result_file.name}")
