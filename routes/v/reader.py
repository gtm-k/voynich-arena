"""Score the frozen layout inventory before any sign comparison. Never infer a crossing from a word break."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable
from functools import lru_cache

from arena.core.ivtff import read_pages
from arena.core.sheets import read_rows
from arena.core.units import glyph_words
from routes.g import restart
from routes.v import address, design, stats
from routes.v.design import Row

MEASURED = "The reader and transcription counts are reported in both directions."
FAILED = "The reader missed the layout checks. No manuscript agreement or start comparison is reported."
JOIN_FAIL = "The reader missed the address check. Only layout agreement is reported."
EMPTY = "No readable bands remained for the agreement comparison."
EDGE = 15


@lru_cache(maxsize=2)
def other_lines(source: str) -> dict[str, tuple[str, ...]]:
    """Labels and circular text can compete for a reading but are never counted as bands."""
    name, column = restart.FILES[source]
    names = {getattr(r, column): r.page for r in read_rows(design.ROOT / "data/sheets.csv") if r.use == "open"}
    return {
        names[p.name]: tuple(design.clean(line.raw)[0] for line in p.lines if not line.kind.startswith("P"))
        for p in read_pages(design.ROOT / "data/open/text" / name)
        if p.name in names
    }


def corpus(source: str) -> dict[str, list[Row]]:
    """Private addresses, in paragraph order. The optional IT reading gets its own independent joins."""
    data: dict[str, list[Row]] = defaultdict(list)
    raw = design.index() if source == "ZL" else {}
    for split in ("old", "new"):
        for x in restart.load(design.ROOT, split, source):
            if x.page == design.PILOT or x.page in design.EXCEPTIONAL or x.page.startswith("f90"):
                continue
            text = ""
            places: dict[str, list[int]] = defaultdict(list)
            for word, kind in zip(x.words, x.kinds, strict=True):
                places[kind].append(len(text))
                text += design.expand(word)
            bad: set[int] = set()
            if source == "ZL":
                s, bad = raw[x.page][len(data[x.page])]
                if s != text:
                    raise ValueError("changed paragraph text")
            data[x.page].append(
                dict(
                    text=text,
                    opens=x.opens,
                    bad=sorted(bad),
                    marks=places[restart.MARK],
                    spaces=places[restart.SPACE],
                    other=places[restart.OTHER],
                )
            )
    for page, lines in data.items():
        lines[0]["other_lines"] = other_lines(source).get(page, ())
    return data


def contexts(line: Row) -> dict[int, tuple[str, str]]:
    """Map raw gaps to the preceding sign and the next two signs within one Route G word."""
    text = line["text"]
    breaks = [0, *sorted(line["marks"] + line["spaces"] + line.get("other", [])), len(text)]
    out: dict[int, tuple[str, str]] = {}
    previous = ""
    for a, b in zip(breaks, breaks[1:], strict=False):
        (word,) = glyph_words(text[a:b])
        offset = a
        for i, sign in enumerate(word):
            out[offset] = previous, word[i : i + 2]
            offset += len(design.expand(sign))
            previous = sign
    return out


def capacity(pages: Row) -> dict[str, int]:
    """Only a design proxy. Count candidates in each stratum without classifying the following ink."""
    data = corpus("ZL")
    counts: Counter[str] = Counter()
    for p, page in pages.items():
        marks: Counter[tuple[int, str]] = Counter()
        spaces: Counter[tuple[int, str]] = Counter()
        for x in data[p]:
            if x["opens"]:
                continue
            signs = contexts(x)
            for key, target in (("marks", marks), ("spaces", spaces)):
                target.update((j * 3 // len(x["text"]), signs[j][0]) for j in x[key])
        counts[page["sheet"]] += sum((marks & spaces).values())
    return dict(sorted((k, n) for k, n in counts.items() if n))


def join(lines: list[Row], n: int, mark: Row) -> int | None:
    """Locate by flanks in unspaced ink, before consulting either set of boundaries."""
    observed = mark["before"][-6:], mark["after"][:6]
    page = tuple(line["text"] for line in lines) + lines[0].get("other_lines", ())
    match = address.resolve(page, observed)
    return match[1] if match and match[0] == n - 1 else None


def by_line(row: Row, n: int) -> list[Row] | None:
    if row["unclear"] or n in row["skip"]:
        return None
    return [m for m in row["marks"] if m["line"] == n]


def near(a: Row, b: Row) -> bool:
    return all(abs(a[key] - b[key]) <= EDGE for key in ("left", "right"))


CLASSES = ("cross", "miss", "blank")
PRECISION = 0.88
ACCURACY = 0.90
CHARACTERS = 0.94


def check_band(lines: list[Row], n: int, expected: list[Row], marks: list[Row], hits: Counter[str]) -> None:
    """The planted edge windows are disjoint. Consume a returned mark at most once."""
    hits["returned"] += len(marks)
    left = list(marks)
    for x in expected:
        if x["kind"] != "cross":
            hits[x["kind"]] += int(not marks)
            continue
        mate = next((m for m in left if near(x, m)), None)
        if mate is None:
            continue
        left.remove(mate)
        hits["cross"] += 1
        hits["joined"] += join(lines, n, mate) == len(x["before"])
        for key in ("before", "after"):
            observed, target = mate[key], x[key]
            if key == "before":
                observed, target = observed[::-1], target[::-1]
            hits["letters"] += len(target[:6])
            hits["correct_letters"] += sum(a == b for a, b in zip(observed, target[:6], strict=False))


def check_page(truth: list[Row], row: Row, hits: Counter[str], counts: Counter[str]) -> None:
    expected: dict[int, list[Row]] = defaultdict(list)
    for index, x in enumerate(truth, 1):
        expected[x.get("line", index)].append(x)
    hits["offered_rows"] += len(expected)
    if row.get("lost"):
        hits["lost_pages"] += 1
        hits["lost_rows"] += len(expected)
        return
    lines = [dict(text=v[0].get("before", "") + v[0].get("after", "")) for v in expected.values()]
    for n, items in expected.items():
        counts.update(x["kind"] for x in items)
        marks = by_line(row, n)
        if marks is None:
            hits["skipped_rows"] += 1
            hits["skipped_items"] += len(items)
        else:
            check_band(lines, n, items, marks, hits)


def control(keys: Row, rows: Row) -> Row:
    hits: Counter[str] = Counter()
    counts: Counter[str] = Counter()
    for k, truth in keys.items():
        check_page(truth, rows[k], hits, counts)
    precision = hits["cross"] / hits["returned"] if hits["returned"] else 0.0
    share = hits["correct_letters"] / hits["letters"] if hits["letters"] else 0.0
    received = hits["offered_rows"] - hits["lost_rows"]
    minimum = (9 * hits["offered_rows"] + 9) // 10
    missing = received < minimum or not all(counts[k] for k in CLASSES)
    layout = not missing and all(hits[k] >= ACCURACY * counts[k] for k in CLASSES) and precision >= PRECISION
    return {
        **{
            k: hits[k]
            for k in (
                *CLASSES,
                "returned",
                "joined",
                "letters",
                "correct_letters",
                "lost_pages",
                "lost_rows",
                "skipped_rows",
                "offered_rows",
            )
        },
        "returned_rows": received,
        "minimum_rows": minimum,
        "missing": missing,
        "denominators": dict(counts),
        "incorrect": sum(counts[k] - hits[k] for k in CLASSES) - hits["skipped_items"],
        "false_positive_marks": hits["returned"] - hits["cross"],
        "precision": precision,
        "character_share": share,
        "pass": layout,
        "address_pass": share >= CHARACTERS,
    }


def pilot_check(plan: Row, rows: Row) -> Row:
    """The real donor page has no content key. A valid empty reading needs no denominator."""
    result = control(plan["controls"], rows)
    for k in plan.get("pages", {}):
        row = rows[k]
        marks = row.get("marks", [])
        lines: list[Row] = [dict(text=s) for s, _ in design.index()[design.PILOT]]
        lines[0]["other_lines"] = other_lines("ZL").get(design.PILOT, ())
        joined = sum(join(lines, m["line"], m) is not None for m in marks)
        result["real"] = dict(
            format_ok=not row.get("lost"), marks=len(marks), joined=joined, share=joined / len(marks) if marks else None
        )
        if row.get("lost"):
            result.update(missing=True, **{"pass": False})
    return result


def totals(items: Iterable[Counter[str]], details: bool = True) -> Row:
    c: Counter[str] = Counter()
    for row in items:
        c.update(row)
    result = dict(
        c,
        both=c["both"],
        reader=c["reader"],
        transcriber=c["transcriber"],
        reader_only=c["reader"] - c["both"] - c["unmapped"] - c["duplicates"],
        duplicates=c["duplicates"],
        unmapped=c["unmapped"],
        transcriber_unconfirmed=c["transcriber"] - c["both"],
        reader_confirmed=c["both"] / c["reader"] if c["reader"] else None,
        transcriber_confirmed=c["both"] / c["transcriber"] if c["transcriber"] else None,
        band_reader_confirmed=c["bands_both"] / c["bands_reader"] if c["bands_reader"] else None,
        band_transcriber_confirmed=c["bands_both"] / c["bands_other"] if c["bands_other"] else None,
    )

    if not details:
        for name in (
            "both",
            "reader_only",
            "unmapped",
            "duplicates",
            "transcriber_unconfirmed",
            "reader_confirmed",
            "transcriber_confirmed",
        ):
            result.pop(name)
    return result


def summarize(pages: Row, results: dict[str, Counter[str]], details: bool) -> Row:
    groups: dict[str, list[Counter[str]]] = defaultdict(list)
    density: dict[str, list[Counter[str]]] = defaultdict(list)
    for k, c in results.items():
        groups[pages[k]["section"]].append(c)
        density[str(pages[k]["lines"])].append(c)
    total = totals(results.values(), details)
    for denom, num in (
        ("bands_reader", "bands_both"),
        ("bands_other", "bands_both"),
        ("reader", "both"),
        ("transcriber", "both"),
    ):
        if num == "both" and not details:
            continue
        sheets = [pages[k]["sheet"] for k, c in results.items() for _ in range(c[denom])]
        indicator = [float(i < c[num]) for c in results.values() for i in range(c[denom])]
        total[denom + "_agreement"] = stats.interval(sheets, indicator)
    return dict(
        pages={pages[k]["page"]: totals([c], details) for k, c in results.items()},
        sections={s: totals(v, details) for s, v in groups.items()},
        by_band_count={n: totals(v, details) for n, v in density.items()},
        total=total,
    )


def repeated(real: list[Row], other: list[Row]) -> int:
    """Match each repeated spatial event at most once."""
    remainder = list(other)
    for mark in real:
        if (mate := next((x for x in remainder if near(x, mark)), None)) is not None:
            remainder.remove(mate)
    return len(other) - len(remainder)


def agreement(pages: Row, rows: Row, data: dict[str, list[Row]] | None, details: bool = True) -> Row:
    """For repeats, match each spatial event at most once. Text comparisons also report band presence."""
    results: dict[str, Counter[str]] = {}
    for k, page in pages.items():
        if bool(page["copy"]) != (data is None):
            continue
        a = rows[page["copy"] or k]
        lines = data.get(page["page"], []) if data is not None else []
        c = results[k] = Counter(
            {"offered": page["lines"], "recognised": int(a["recognised"]), "lost_pages": int(bool(a.get("lost")))}
        )
        if data is None:
            c["lost_originals"] = c["lost_pages"]
            c["lost_repeats"] = int(bool(rows[k].get("lost")))
            c["lost_pages"] += c["lost_repeats"]
        if data is not None and len(lines) != page["lines"]:
            c["incompatible_bands"] = page["lines"]
            continue
        for n in range(1, page["lines"] + 1):
            real = by_line(a, n)
            if real is None:
                c["missing"] += 1
                continue
            if data is None:
                other = by_line(rows[k], n)
                if other is None:
                    c["missing"] += 1
                    continue
                both = repeated(real, other)
            else:
                hits = [j for m in real if (j := join(lines, n, m)) is not None] if details else []
                addresses = set(hits)
                other = lines[n - 1]["marks"]
                both = len(addresses.intersection(other))
                c["unmapped"] += len(real) - len(hits)
                c["duplicates"] += len(hits) - len(addresses)
            c.update(
                dict(
                    compared=1,
                    reader=len(real),
                    transcriber=len(other),
                    both=both,
                    bands_both=int(bool(real and other)),
                    bands_reader=int(bool(real)),
                    bands_other=int(bool(other)),
                    same_count=int(len(real) == len(other)),
                )
            )
    return summarize(pages, results, details)


def evaluate(plan: Row, rows: Row, data: Row | None = None, *, address_pass: bool = True) -> Row:
    """Called once, after the audited reader freeze. Calibration never uses manuscript marks."""
    from routes.v import starts

    checks = control(plan["controls"], rows)
    out: Row = dict(controls=checks, opinion_of_the_other_model="not yet checked")
    if not checks["pass"]:
        return dict(out, status="control failed", sentence=stats.MISSING if checks["missing"] else FAILED)
    if data is None:
        data = {source: corpus(source) for source in ("ZL", "IT")}
    pages = plan["pages"]
    details = checks["address_pass"] and address_pass
    out["agreement"] = {s: agreement(pages, rows, lines, details) for s, lines in data.items()}
    out["repeat"] = agreement(pages, rows, None)
    if not out["agreement"]["ZL"]["total"].get("compared"):
        return dict(out, status="too few", sentence=EMPTY)
    unknown = {k: x for k, x in pages.items() if not rows[k]["recognised"]}
    out["unrecognised"] = {s: agreement(unknown, rows, lines, details)["total"] for s, lines in data.items()}
    if details:
        out["starts"] = starts.evaluate(pages, rows, data["ZL"])
    else:
        out["starts"] = dict(status="control failed", sentence=JOIN_FAIL)
    return dict(out, status="measured", sentence=MEASURED)
