"""Check the paper against the register, independently of the archive rebuild."""

import json
import re
from datetime import date
from pathlib import Path

import pytest

PAPER = Path(__file__).resolve().parents[2] / "paper"
SOURCE = re.sub(r"<!--.*?-->", "", (PAPER / "paper.md").read_text(encoding="utf-8"), flags=re.S)
REGISTER = {r["name"]: r["value"] for r in json.loads((PAPER / "numbers.json").read_bytes())}


def test_printed_numbers():
    check_printed(SOURCE)


@pytest.mark.parametrize(
    ("place", "old", "new"),
    [
        ("Abstract", "1,424", "1,425"),
        ("3a", "| 408 | 304 |", "| 304 | 408 |"),
        ("4b", "−3.0 to 11.1", "3.0 to 11.1"),
        ("6", "72.0 (67.4", "72.1 (67.4"),
        ("A12", "| 12 | 0 | 6 | 0 |", "| 12 | 0 | 5 | 0 |"),
    ],
)
def test_reject_changed_claim(place, old, new):
    changed = SOURCE.replace(old, new, 1)
    assert changed != SOURCE
    with pytest.raises(AssertionError, match=place):
        check_printed(changed)


# The register also contains supporting records without individual printed values.
# The manual checks in Appendix C cover bibliographic and structural identifiers,
# verbal summaries, solver settings described in words and intermediate calculations.
# Keep these separate from the ordered numeric comparisons below.
NUMBER = re.compile(r"(?<!\w)[+−-]?\d+(?:,\d{3})*(?:\.\d+)?%?(?!\w)")
RULES = ("2.1", "2.2")


def printed(value, fmt=","):
    return format(value, fmt).replace("-", "−")


class Claims:
    def __init__(self, source):
        self.used = set()
        self.places = {}
        for heading in re.finditer(r"^(#{2,3}) (Abstract|\d+(?:\.\d+)?|[AB]\.\d+)\.?(?: |$)", source, re.M):
            end = re.search(r"^#{1," + str(len(heading[1])) + r"} ", source[heading.end() :], re.M)
            assert end
            self.places[heading[2]] = source[heading.end() : heading.end() + end.start()]
        for table in re.finditer(r"^Table (\w+)\. (.+\n\n(?:\|.*\n)+)", source, re.M):
            self.places["Table " + table[1]] = table[2]

    def value(self, key):
        self.used.add(key)
        return REGISTER[key]

    def numbers(self, prefix, *fields, fmt=","):
        return [printed(self.value(f"{prefix}.{field}"), fmt) for field in fields]

    def exact(self, place, expected):
        """Include captions, headers and repeated values. Preserve signs, scale and precision."""
        actual = NUMBER.findall(self.places[place])
        assert actual == expected, place

    def at(self, place, prefix, *fields, fmt=","):
        for field in fields:
            key = f"{prefix}.{field}"
            self.contains(place, key, printed(self.value(key), fmt))

    def contains(self, place, key, text):
        # A small integer must not match a digit inside a larger count or fraction.
        pattern = r"(?<![\w+−])(?<!\d[.,])" + re.escape(text) + r"(?!\w|[.,]\d)"
        assert re.search(pattern, self.places[place]), (place, key, text)


def abstract(c):
    words = {1: "one", 2: "two"}
    c.contains(
        "Abstract",
        "roles",
        f"Under {words[c.value('method.owner_role')]} owner, "
        f"{words[c.value('method.systems')]} artificial intelligence systems",
    )
    c.contains("Abstract", "sheet", "Sheet F1")
    c.exact(
        "Abstract",
        [
            *c.numbers(
                "bench.2.1", "conditions", "artificial.hits", "artificial.required", "both", "both_disqualified"
            ),
            *c.numbers("release", "rescorable"),
            *c.numbers("layout.main", "sheets", "hits", "places", "hits_at_spaces", "spaces"),
            *c.numbers("layout.main", "excess_points.points", fmt=".1f"),
            printed(c.value("layout.interval.percent"), ".0f") + "%",
            *c.numbers("layout.main", "low_not_rounded.points", "high_not_rounded.points", fmt=".1f"),
            *c.numbers("layout.sheet.F1", "hits"),
            *c.numbers("layout.primary", "hits"),
            *c.numbers("links", "sheets"),
        ],
    )


def benchmarks(c):
    first = "bench.2.1"
    groups = ("control", "true_key", "twin", "markov", "copying", "scrambled")
    trials = {c.value(f"bench.{r}.{g}.required") for r in RULES for g in groups}
    assert len(trials) == 1
    expected = [printed(trials.pop())]
    for group in (*groups, "artificial", "sample"):
        if group in ("artificial", "sample"):
            field = "artificial.required" if group == "artificial" else "sample_trials"
            assert c.value(f"bench.2.2.{field}") == c.value(f"{first}.{field}")
            expected.extend(c.numbers(first, field))
        field = "sample_hits" if group == "sample" else group + ".hits"
        expected.extend(printed(c.value(f"bench.{r}.{field}")) for r in RULES)
    c.exact("Table 3a", expected)

    expected = ["4.3"]  # section reference
    for family in ("p2", "free", "hard", "b", "low", "high"):
        rates = {"low": (5,), "high": (37, 56)}.get(family, ())
        expected.extend(printed(c.value(f"A4.nomenclator-latin-{rate}.error"), ".0%") for rate in rates)
        count = c.value(f"{first}.family.{family}.n")
        assert count == c.value(f"bench.2.2.family.{family}.n")
        for rule in RULES:
            (status,) = c.value(f"bench.{rule}.family.{family}.status")
            c.contains("Table 3b", family, status.capitalize())
        expected.append(printed(count))
    c.exact("Table 3b", expected)


def development(c):
    rates = [
        printed(c.value(f"A4.{cell}.error"), ".0%")
        for cell in ("simple-latin-0", "latin-5-free", "nomenclator-latin-37", "nomenclator-latin-56")
    ]
    per_group = c.value("development.simple.0pct.n")
    expected = [printed(per_group), *rates]
    for family in ("simple", "homophonic", "verbose_hard", "verbose_free", "nomenclator", "all", "replay"):
        total = family in ("all", "replay")
        for rule in ("s21_D", "gb_D"):
            if total:
                expected.extend(c.numbers("development.all.0pct", "n"))
            for rate in rates:
                prefix = f"development.{'all' if total else family}.{rate[:-1]}pct"
                assert c.value(prefix + ".n") == (5 * per_group if total else per_group)
                expected.extend(c.numbers(prefix, ("replay." if family == "replay" else "") + rule))
    c.exact("Table 3c", expected)


def beginnings(c):
    expected = [*c.numbers("layout.primary", "sheets"), *c.numbers("layout.old", "eligible_sheets")]
    for name in ("y + k/t/p/f", "o + k/t/p/f", "bare k/t/p/f", "k/t/p/f, with or without y"):
        for sample in ("new", "old"):
            prefix = f"layout.beginnings.{sample}.{name}"
            for hits, count, share in (("hits", "marks", "mark_pct"), ("space_hits", "spaces", "space_pct")):
                expected.extend(c.numbers(prefix, hits, count))
                expected.append(printed(c.value(f"{prefix}.{share}"), ".1f") + "%")
    c.exact("Table 4a", expected)

    expected = [printed(c.value("layout.interval.percent"), ".0f") + "%"]
    for group in (
        "same_place_in_the_line",
        "same_line_and_word_length",
        "preceding.matched",
        "currier.A",
        "currier.B",
        "currier.-",
        "IT",
        "GC",
    ):
        if group in ("IT", "GC"):
            expected.append("2025")  # revision year, Table 9
        prefix = "layout." + group
        expected.extend(c.numbers(prefix, "sheets", "hits", "places", "hits_at_spaces", "spaces"))
        if group != "currier.-":
            expected.extend(
                c.numbers(
                    prefix, "excess_points.points", "low_not_rounded.points", "high_not_rounded.points", fmt=".1f"
                )
            )
    c.exact("Table 4b", expected)


def checks_and_photos(c):
    items = c.value("layout.plan.secondary_items")
    c.exact(
        "Table 4c",
        [
            printed(len(items)),
            printed(c.value("layout.primary.level_percent"), ".0f") + "%",
            *c.numbers("layout.primary", "hits", "places"),
            printed(items[8]),
            *c.numbers("layout.primary.flip", "at_least_observed", "patterns"),
            printed(items[0]),
            printed(items[2]),
            *c.numbers("layout.secondary.y, then no tall sign", "hits", "places"),
            printed(items[3]),
            printed(items[7]),
            *c.numbers("layout.herbal", "hits", "places"),
            *c.numbers("layout.neighbours", "marks"),
            *c.numbers("layout.preceding.matched", "hits", "places"),
        ],
    )
    expected = c.numbers("layout.ink", "bare_positive", "misplaced")
    for group in ("y + tall after a mark", "y + tall at a space", "bare tall at a space"):
        prefix = "layout.ink." + group
        expected.extend(c.numbers(prefix, "selected"))
        for grader in ("astra", "fable"):
            expected.extend(c.numbers(f"{prefix}.{grader}", "whole sign like A", "graded"))
    c.exact("Table 4d", expected)

    expected = ["2025"]  # revision year, Table 9
    for field, denominator in (("both", "either"), ("same_interrupted", "either"), ("same_count", "compared")):
        for reading in ("ZL", "IT"):
            prefix = f"layout.photo.{reading}"
            expected.extend(c.numbers(prefix, field, denominator))
            if field == "same_interrupted":
                expected.append(printed(c.value(prefix + ".same_interrupted_pct"), ".1f") + "%")
    c.exact("Table 5", expected)


def prediction(c):
    # The caption cites Figure 3. Header labels are the widths in p1 and p2.
    expected = [printed(c.value("spaces.band_percent")) + "%", "3", "1", "2", "1", "2"]
    for group in ("A.raw", "A.composite", "B.raw", "B.composite"):
        prefix = "spaces." + group
        expected.extend(c.numbers(prefix, "eligible", "spaces"))
        for score in ("p1.reduction", "p2.reduction", "p1.auc", "p2.auc"):
            key = f"{prefix}.{score}"
            expected.append(printed(100 * c.value(key), ".1f"))
            if score == "p1.reduction":
                ends = [printed(x * 100, ".1f") for x in c.value(key + ".interval")]
                assert ends == [printed(x, ".1f") for x in c.value(key + ".band_percent")]
                expected.extend(ends)
    c.exact("Table 6", expected)


def conditions(c):
    # Register order follows the final logs, as does Table A12.
    cells = [k.removesuffix(".error") for k in REGISTER if k.startswith("A4.") and k.endswith(".error")]
    assert len(cells) == c.value("A4.final_count")
    expected = [printed(len(cells))]
    for group in ("control", "true_key"):
        required = {c.value(f"{cell}.{rule}.{group}.required") for cell in cells for rule in RULES}
        assert len(required) == 1
        expected.append(printed(required.pop()))
    for cell in cells:
        expected.append(printed(c.value(cell + ".error"), ".0%"))
        for group in ("control", "true_key"):
            expected.extend(printed(c.value(f"{cell}.{rule}.{group}.hits")) for rule in RULES)
    c.exact("Table A12", expected)
    condition_totals(c, cells)


def check_printed(source):
    c = Claims(source)
    abstract(c)
    benchmarks(c)
    development(c)
    beginnings(c)
    checks_and_photos(c)
    prediction(c)
    conditions(c)
    for place, prefix, fields, *fmt in PRINTED:
        c.at(place, prefix, *fields.split(), fmt=fmt[0] if fmt else ",")
    methods(c)
    comparisons(c)
    supplements(c)
    other_forms(c)
    return c


# Locations for prose and the other tables. Fields on one row share a prefix and
# a print format. Percentages stored as proportions use Python's percent format.
PRINTED = [
    ("1", "material", "catalogue"),
    ("2.2", "literature", "Schwartz.trials Zhang.codes.1 Zhang.codes.2"),
    ("2.3", "literature", "Feaster.accuracy_above_pct"),
    ("2.3", "literature", "Rozanova.auc", ".1%"),
    ("3.1", "material", "all.page all.sheet reserve.page reserve.sheet open.sheet"),
    ("3.1", "links", "lines sheets"),
    ("3.2", "material", "comma_pct", ".1f"),
    ("3.2", "bench", "2.1.abbr 2.2.abbr"),
    ("4.2", "development", "true_n calibration.n negative_check.n calibration.s21_D negative_check.s21_D"),
    ("4.4", "method", "h.minutes h2.minutes"),
    ("4.4", "links", "bootstrap_draws"),
    ("5.1", "A4", "input_pairs"),
    ("5.1", "development.verbose", "37pct.n 37pct.coverage_failures 56pct.n 56pct.coverage_failures"),
    ("5.1", "replay", "changed"),
    ("5.2", "bench.2.1.family", "p2.alarms p2.control.hits free.control.hits free.control.required hard.control.hits"),
    (
        "5.2",
        "bench.2.2.family",
        "p2.control.hits 37.true_key.hits 37.true_key.required 56.true_key.hits 56.true_key.required",
    ),
    ("5.2", "extra", "2.1.hits 2.1.required 2.2.hits 2.2.required"),
    ("5.2", "coded", "nomenclator-hebrew-5 nomenclator-arabic-5 nomenclator-latin-5", ".0%"),
    ("5.2", "figure1", "conditions"),
    ("5.3", "open", "abbreviated_keys"),
    ("5.4", "layout", "example.line earlier.search_sheets remaining.sheets calibration.layouts"),
    ("5.4", "layout", "plan.minimum_marks plan.minimum_sheets plan.power_pct", ".0f"),
    ("5.4", "layout.primary", "lines sheets hits places spaces hits_at_spaces"),
    ("5.4", "layout.primary", "excess_points low_not_rounded high_not_rounded", ".1f"),
    ("5.4", "layout.primary", "sheet_p p_sheet_flip", ".4f"),
    ("5.4", "layout.primary", "exchange_p p_exchange", ".7f"),
    ("5.4", "layout.primary", "without_F1", ".5f"),
    ("5.4", "layout", "omit.min omit.max pooled.points preceding.baseline", ".1f"),
    (
        "5.4",
        "layout",
        "sheets_without_hit sheet.H2.marks sheet.H2.hits earlier.extra_space position.before position.after",
    ),
    ("5.4", "layout", "preceding.y start.inside.sheets ink.total"),
    ("5.4", "layout.initial_y", "marks.joined spaces.joined marks.excluding_joined spaces.excluding_joined"),
    ("5.4", "layout.o", "excess_points.points low_not_rounded.points high_not_rounded.points", ".1f"),
    ("5.4", "layout.currier", "A.p_sheet_flip B.p_sheet_flip", "g"),
    ("5.4", "layout.currier.B.flip", "patterns at_least_observed"),
    ("5.4", "layout.currier.B.flip", "minimum_p", ".3f"),
    ("5.4", "layout.plan", "plant_chance", ".2%"),
    ("5.4", "layout.plan", "plant_points", ".2f"),
    ("5.4", "layout.photo", "hole"),
    ("5.5", "layout.photo", "pages sheets recognised_pages repeat_pages correct_control_items offered_control_items"),
    ("5.5", "layout.photo", "repeat.compared repeat.same_count ZL.offered ZL.skipped IT.skipped IT.f106r"),
    ("5.5", "layout.photo", "calls calls_with_controls differing favour.Astra favour.ZL favour.open"),
    ("5.5", "layout.photo.overlap", "skipped_marks comparable_marks marks hits"),
    ("5.5", "layout.photo.second_look", "differ.A differ.Z differ.N differ.split agree.n agree.o1 agree.o2 disputed"),
    ("5.5", "layout.photo.second_look", "unsure unsure.A unsure.Z"),
    ("5.5", "layout.sign.page", "letters correct_letters correct_percent required_percent", ",g"),
    ("5.6", "links", "shuffles matched_samples"),
    ("5.7", "spaces", "resamples"),
    ("7", "limits", "assumed_rate_pct", ".0f"),
    ("7", "limits", "pass_probability", ".0%"),
    ("8", "release", "rescorable arabic"),
    ("Table 8", "layout.photo.second_look", "total"),
    ("A.1", "A1", "reserve.maximum_percent validation.percent follow_up.judged_overlap", "g"),
    ("A.1", "AppendixA.arena/core/units.py", "MAX_WORDS JUDGED_WORDS"),
    ("A.1", "AppendixA.arena/core/units.py", "JUDGED_SHARE", ".0%"),
    ("Table 1", "A1.words", "A.solving A.judged B.solving B.judged"),
    ("Table A2", "A2.training_words", "latin latin_abbr italian hebrew german arabic"),
    ("A.2", "AppendixA.arena/lang/overlap.py", "BLOCK"),
    ("A.2", "AppendixA.arena/lang/build.py", "PASSAGES WORDS"),
    ("A.2", "AppendixA.arena/lang/build.py", "NOISE", ".0%"),
    ("A.2", "AppendixA.arena/judge/keys.py", "MAX_UNITS MAX_CODES"),
    ("A.2", "AppendixA.arena/judge/rule.py", "MIN_LETTERS WINDOW"),
    ("A.2", "AppendixA.arena/judge/status.py", "ENOUGH MAX_FALSE_ALARMS"),
    ("A.2", "A2", "unknown.cost max_edit_percent", ",g"),
    ("A.2", "A2", "hebrew_flagged_per_100_blocks", ".1f"),
    ("A.2", "A2.example", "seed words letters"),
    ("Table A3", "A2.example", "F T1 T2.letters T2.words", ".3f"),
    ("Table A4", "A2.limit_percent", "covered empty unit repeated_window", "g"),
    ("Table A4", "A2.letters_per_glyph", "minimum maximum_codes maximum_no_codes", "g"),
    ("A.3", "solving.inventory", "min max A B"),
    ("A.3", "table.conditions", "random reference"),
    ("A.3", "table", "dictionary.A dictionary.B max_consumed.A max_consumed.B max_coverage", ".1%"),
    ("Table A5", "AppendixA.routes/base/simple.py", "SAMPLE"),
    ("Table A6", "AppendixA.arena/controls/ciphers.py", "VERBOSE_GLYPHS"),
    ("Table A6", "AppendixA.routes/a/solver.py", "ROUNDS REFINED PASSES FIRST_UNITS"),
    ("Table A6", "AppendixA.routes/a/spans.py", "LONGEST"),
    ("Table A8", "A3", "naibbe.rows naibbe.groups naibbe.whole_dar sign_refinements"),
    ("Table A8", "AppendixA.routes/b/tables.py", "SLOTS"),
    ("A.3", "A3.single", "numerator denominator"),
    ("A.3", "AppendixA.routes/b/cipher.py", "MAX_DEALS"),
    ("Table A11", "AppendixA.routes/c/solver.py", "CAN_BE_CODE LEFT_OUT LONG"),
    ("Table A11", "A3", "minimum_selection"),
    ("A.4", "A4.naibbe.maximum_percent", "A B", ".1f"),
    ("A.5", "layout.first", "total both initial.hits initial.places later.hits later.places later.f45v_hits"),
    ("A.5", "layout.first", "drawing.places drawing.hits same-line.places same-line.hits"),
    ("A.5", "layout.first", "drawing.percent same-line.percent", ".1f"),
    ("A.5", "layout.earlier", "annotated.spaces annotated.hits_at_spaces"),
    ("A.5", "layout", "one_space_earlier.places one_space_earlier.hits one_space_later.places one_space_later.hits"),
    ("A.5", "layout", "joining.places neighbours.marks GC.excluded.hits GC.excluded.places"),
    ("A.5", "layout.initial_y", "marks.all spaces.all marks.excluding_joined spaces.excluding_joined"),
    ("A.5", "layout.length", "mark.mean_signs space.mean_signs", ".2f"),
    ("A.5", "layout.earlier.IT", "lines equal marked_by_either equal_positive"),
    ("B.1", "open", "A.fit B.fit A.reserve B.reserve", "+.3f"),
    ("B.1", "open", "flags"),
    ("B.2", "method", "packet_prompt_minutes packet_limit_minutes", "g"),
    (
        "B.2",
        "packets.astra",
        "calls ok control.packets negative.packets extract.packets negative.abstain extract.abstain",
    ),
    ("B.2", "packets.astra-2", "audit-failed negative.abstain extract.abstain"),
    ("Table B1", "drawings.M1", "pairs unclear both matches"),
    ("Table B1", "drawings.M2", "pairs unclear both matches"),
    ("B.3", "drawings", "min m1.calls m2.calls m1.pairs m2.pairs both simulation_settings positive_levels"),
    ("B.3", "drawings", "joint_runs_per_level M2.pairs_kept M2.labelled_parts M2.assignments"),
    ("B.4", "layout.sign", "first_pilot.1 first_pilot.2 first_pilot.1.letters first_pilot.2.letters"),
    ("B.4", "layout.sign.pilot", "strict.correct_letters strict.letters attempt_1.failed attempt_2.failed"),
    ("B.4", "layout.strips", "controls.1.named controls.1.correct controls.2.named controls.2.correct"),
    ("B.4", "layout.strips.f1r", "count 1.total 2.total 1.named 2.named 1.correct 2.correct"),
    ("B.4", "layout", "masked.loss width.sites.1 width.sites.2 width.sites width.order.all.0 width.order.all.1"),
    ("B.4", "layout", "group.simulated_pct group.retained_pct group.required_pct width.veto_pct", "g"),
]


def english_date(stamp):
    day = date.fromisoformat(stamp)
    assert day.month == 12
    return f"{day.day} December {day.year}"


def methods(c):
    for key in REGISTER:
        if key.startswith("A1.") and key.endswith(".count"):
            c.at("Table 4a" if "earlier_eligible" in key else "Table A1", key[:-6], "count")
        elif key.startswith("A1.") and key.endswith(".ids"):
            if key not in ("A1.photo.ids", "A1.paragraph.ids", "A1.earlier.ids", "A1.earlier_eligible.ids"):
                for sheet in c.value(key):
                    c.contains("Table A1", key, sheet)
        elif key.startswith("A4.") and key.endswith(".time_limit_s"):
            c.contains("A.3", key, printed(c.value(key)))
        elif key.startswith("A4.") and key.endswith(".settings"):
            solver_settings(c, key)
        elif key.startswith("method.dates."):
            for stamp in c.value(key):
                c.contains("4.4", key, english_date(stamp))
        elif key.startswith("development.") and key.endswith(".languages") and ".all." not in key:
            for count in c.value(key).values():
                c.contains("A.2", key, printed(count))
        elif key.startswith("development.") and key.endswith(".seeds"):
            seeds = c.value(key)
            c.contains("A.2", key, f"{seeds[0][0]}–{seeds[-1][0]}")
        elif (
            key.startswith("development.")
            and key.endswith(".n")
            and ("calibration." in key or "negative_check." in key)
        ):
            c.contains("4.2", key, printed(c.value(key)))
    for key, table in (
        ("a/solver.py.SEARCH", "A6"),
        ("a/solver.py.REPAIR", "A6"),
        ("c/letters.py.SCHEDULE", "A10"),
        ("c/letters.py.POLISH", "A11"),
    ):
        for _, trials, _, _ in c.value("AppendixA.routes/" + key):
            c.contains("Table " + table, key, printed(trials))
    for key, place in (
        ("AppendixA.arena/lang/build.py.LENGTHS", "A.2"),
        ("A3.verbose_units_per_letter", "Table A6"),
        ("A3.code_length", "Table A11"),
    ):
        for number in c.value(key):
            c.contains(place, key, printed(number))


def solver_settings(c, key):
    table = "A5" if "simple-latin" in key else "A6" if "space_mode" in REGISTER[key] else "A8"
    if "known" in key:
        table = "A9"
    if "codes" in REGISTER[key]:
        table = "A11" if REGISTER[key]["codes"] else "A10"
    for field, setting in c.value(key).items():
        if field == "error":
            assert setting == c.value(key.removesuffix("settings") + "error")
        elif field not in ("space_mode", "codes") and not (table == "A10" and field in ("keep", "code_trials")):
            for count in setting if isinstance(setting, list) else [setting]:
                c.contains("Table " + table, key, printed(count))


def comparisons(c):
    for field in ("certain", "line_end", "gap", "match.line_end", "match.gap"):
        prefix = f"links.{field}"
        c.at("5.6", prefix, "value", "low", "high", fmt=".3f")
        if field.startswith("match."):
            c.at("5.6", prefix, "matched", "of")
        else:
            c.at("5.6", prefix, "junctions")
            if field != "gap":
                c.at("5.6", prefix, "plain_information", fmt=".3f")
    kept = "models.uncertain spaces kept"
    for kind in ("kept", "removed"):
        prefix = "models.uncertain spaces " + kind
        c.at("B.5", prefix, "classes", "test_sheets")
        c.at("B.5", prefix + ".differences.hidden units - 3-gram reset", "value", "low", "high", fmt=".3f")
    c.at("5.6", kept, "per_line", fmt=".2f")
    for group in ("differences", "differences_per_glyph"):
        key = f"{kept}.{group}.3-gram reset - 3-gram blind.value"
        c.contains("5.6", key, printed(-c.value(key), ".3f"))
    for group in ("continuation", "other start"):
        prefix = kept + ".by_start." + group
        c.at("5.6", prefix, "starts")
        c.contains("5.6", prefix, printed(abs(c.value(prefix + ".carry_minus_reset")), ".3f"))
    for group in ("A.raw", "A.composite", "B.raw", "B.composite"):
        prefix = "spaces." + group
        c.at("5.7", prefix, "draws_per_family", "p1.reduction.Markov_inside", "p1.reduction.Naibbe_above")
    for hits in ("0", "20"):
        key = "limits.exact95." + hits
        for endpoint in c.value(key):
            c.contains("7", key, printed(endpoint, ".0%") if endpoint else "0")


def supplements(c):
    c.at("5.1", "bench.2.2.outcomes", "not detected")
    c.at("5.4", "layout.preceding", "readable marks")
    c.at("A.5", "layout.neighbours", "hits one space earlier", "hits at the mark", "hits one space later")
    c.at("A.5", "layout.first", "ZL only", "ZL only, y + tall", "both, y + tall")
    c.at("A.5", "layout.earlier.IT", "none in either")
    c.at("A.5", "layout.joining", "joined without the y")
    c.at("B.1", "open", "scripts of the session", "scripts it could not trace")
    for group in ("y + k/t/p/f", "bare k/t/p/f"):
        c.at("5.4", "layout.paragraph." + group, "hits", "places")
        c.at("5.4", "layout.start." + group, "places_pct", "spaces_pct", fmt=".1f")
    for group in (
        "secondary.y + k/t/p/f, benched too",
        "secondary.d on both sides",
        "length.1 to 4 signs",
        "length.5 signs or more",
        "earlier.unannotated",
    ):
        c.at("A.5", "layout." + group, "hits", "places", "hits_at_spaces", "spaces")
    c.at("A.5", "layout.secondary.y, then no tall sign", "hits", "hits_at_spaces")
    for group in ("half 1", "half 2", "follow_up"):
        for generator in ("markov", "copying"):
            prefix = f"layout.check.{group}.{generator}.no rule"
            c.at("5.4", prefix, "texts", "found_by_exchange")
            if group != "follow_up" and generator == "markov":
                c.at("5.4", prefix, "percent", fmt="g")
    for field in ("primary.flip.zero_sheets", "currier.unclassified_ids"):
        for sheet in c.value("layout." + field):
            c.contains("5.4", field, sheet)
    for key, place in (("drawings.levels_pct", "B.3"), ("layout.plan.candidate_percent", "5.4")):
        for rate in c.value(key):
            c.contains(place, key, printed(rate, "g") + "%")
    for run in ("astra", "astra-2"):
        c.at("4.4", "packets." + run, "calls")
        c.at(
            "B.2",
            "packets." + run,
            "control.key",
            "control.read, rule 2.1",
            "control.read, rule 2.2",
            "guess.extracts called Voynich",
        )


def condition_totals(c, cells):
    rows = c.places["Table A12"].splitlines()[4:]
    for cell, row in zip(cells, rows, strict=True):
        columns = [s.strip() for s in row.split("|")[1:-1]]
        languages = ["Abbreviated Latin" if s == "latin_abbr" else s.title() for s in c.value(cell + ".languages")]
        assert columns[3] == ", ".join(languages) and (columns[-1] == "Yes") == c.value(cell + ".eligible"), cell
    c.at("5.1", "A4", "eligible")
    for rule in RULES:
        prefix = f"bench.{rule}"
        assert c.value(prefix + ".conditions") == len(cells)
        for group in ("twin", "markov", "copying", "scrambled"):
            hits = sum(c.value(f"bench.{cell[3:]}.{rule}.{group}") for cell in cells)
            assert hits == c.value(f"{prefix}.{group}.hits")
        accepted = [c.value(f"{cell}.{rule}.accepted_samples") for cell in cells]
        assert sum(accepted) == c.value(prefix + ".sample_hits")
        assert accepted.count(2) == c.value(prefix + ".both") == c.value(prefix + ".both_disqualified")
        for metric in ("control.hits", "control.required", "true_key.hits", "true_key.required", "alarms"):
            groups = ["p2", "free", "hard", "b", "low", "high"]
            total = sum(c.value(f"{prefix}.family.{g}.{metric}") for g in groups)
            assert total == c.value(prefix + "." + ("artificial.hits" if metric == "alarms" else metric))
            high = sum(c.value(f"{prefix}.family.{rate}.{metric}") for rate in (37, 56))
            assert high == c.value(f"{prefix}.family.high.{metric}")
        for outcome in ("unspecific", "rule blind", "solver blind", "not detected", "candidate", "lead", "incomplete"):
            count = sum(c.value(f"{prefix}.family.{g}.status").get(outcome, 0) for g in groups)
            assert count == c.value(f"{prefix}.outcomes.{outcome}")


def other_forms(c):
    c.at("3.1", "A1", "open")
    c.at("4.1", "AppendixA.arena/controls/negatives.py", "LINES_BACK")
    c.at("Table 4a", "layout.o", "sheets", "hits", "places", "hits_at_spaces", "spaces")
    c.at("5.4", "layout.length", "mark.words", "space.words")
    c.at("5.5", "layout.sign.page", "character_share", fmt=".1%")
    c.at("5.5", "layout.sign.pilot", "required", fmt=".0%")
    c.at("5.5", "layout.sign.pilot", "required_pct", fmt="g")
    c.at("B.4", "layout.width", "veto", fmt=".0%")
    c.at("B.4", "layout.strips.controls", "1.total", "2.total")
    c.at("B.3", "drawings.M2", "non_matches")
    for group in ("marks", "spaces"):
        for field in ("plain_over_all", "plain_over_eligible"):
            key = f"layout.initial_y.{group}.{field}"
            for value in c.value(key):
                c.contains("A.5", key, printed(value))
    for place, key in (("3.1", "material.ZL"), ("B.1", "open.holdout_order"), ("5.4", "layout.primary.verdict")):
        c.contains(place, key, c.value(key))
    c.contains("A.2", "denominator", printed(c.value("A2.unknown.denominator")).replace(",", "{,}"))
    c.contains("A.3", "fraction", c.value("A3.naibbe.single_letter_fraction").replace(" ", ""))
    for label in ("Kummervold", "MarcoP.thread", "quimqu.thread", "Zhang.version"):
        c.contains("Table 9", label, c.value("literature.locator." + label))
    for key in ("primary.flip", "currier.A.flip", "currier.B.flip"):
        assert 2 ** c.value(f"layout.{key}.nonzero_count") == c.value(f"layout.{key}.patterns")
    for field, total in (("hits", "hits"), ("marks", "places"), ("space_hits", "hits_at_spaces"), ("spaces", "spaces")):
        n = sum(c.value(f"layout.sheet.{s}.{field}") for s in c.value("A1.follow_up.ids"))
        assert n == c.value(f"layout.primary.{total}")
    for group in ("marks", "spaces"):
        prefix = f"layout.initial_y.{group}"
        assert c.value(prefix + ".all") - c.value(prefix + ".joined") == c.value(prefix + ".excluding_joined")


# Every remaining key must belong to a named class. Pin the counts so a new
# entry needs an explicit decision even if it shares an existing prefix.
# Compare these by hand with the sources in Table C1. The archive replay still
# checks every value, including inputs which have no separate printed form.
HAND_CHECKS = {
    "Identifiers, citation locators and sheet sets described by exceptions": (
        16,
        r"literature\.locator\..+|material\.A1|method\.model_versions|A1\..+\.ids",
    ),
    "Verbal counts, roles, scoring conventions and settings (Sections 3–5, 9, A and B)": (
        28,
        r"material\.open\.page|credits\..+|method\..+|A2\.(context|percentile)|AppendixA\..+|A4\..+\.distinct_keys"
        r"|table\..+|models\.(first_class|maximum_unit|synthetic\.classes)|open\..+|extra\..+\.error",
    ),
    "Individual score differences and Figure 1 ranges": (174, r"bench\..+\.over|figure1\..+"),
    "Unprinted breakdowns of development, high-error and coded-word trials": (
        29,
        r"development\..+|bench\..+\.family\.(37|56)\.(n|status)|coded\..+-(37|56)",
    ),
    "Supplementary model estimates, simulation draws and intervals (Sections 5.6–5.7, B.5 and C.3)": (
        100,
        r"links\.gap\.plain_information|models\.uncertain spaces .+|spaces\.[AB]\..+",
    ),
    "Packet audit outcomes and drawing simulations (Appendix B)": (53, r"packets\..+|drawings\..+"),
    "Intermediate layout counts, randomisation and secondary analyses (Section 5.4 and Appendix A.5)": (
        73,
        r"layout\.(check|currier|earlier|first|herbal|ink|joining|length|primary|secondary|start)\..+",
    ),
    "Photograph, strip and width pilot details (Section 5.5 and Appendix B.4)": (
        51,
        r"layout\.(group|photo|sign|strips|width)\..+",
    ),
}


def test_all_entries_accounted_for():
    c = check_printed(SOURCE)
    remaining = set(REGISTER) - c.used
    for label, (expected, pattern) in HAND_CHECKS.items():
        keys = {k for k in remaining if re.fullmatch(pattern, k)}
        assert len(keys) == expected, label
        remaining -= keys
    assert not remaining, sorted(remaining)
