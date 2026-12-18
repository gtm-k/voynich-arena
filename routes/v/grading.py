"""Make grade packets only from frozen location records. No photographic grading here."""

from __future__ import annotations

import math
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from PIL import Image

from routes.v import bands, calibration, packets, pictures, scoring, stats
from routes.v.design import SEED, Row, photos


def readiness(t: int, keys: list[list[str]], sites: Row) -> Row:
    sheets = [sites[k[0]]["sheet"] for k in keys]
    by_sheet = Counter(sheets)
    info: Row = {"n": len(keys), "sheets": dict(by_sheet)}
    if sheets:
        info["simulation"] = stats.ideal(t, tuple(sorted(by_sheet.values())))
        return info
    return {**info, **stats.verdict(t, "too few")}


def repeat_report(keys: list[str], checks: Row, found: Row) -> Row:
    pairs = [(a, b) for a, b in checks.items() if b in keys]
    good = [(a, b) for a, b in pairs if found[a] and found[b]]
    hits = sum(scoring.agree(found[a], found[b]) for a, b in good)
    return dict(
        n=len(pairs), comparable=len(good), missing=len(pairs) - len(good), agreed=hits, disagreed=len(good) - hits
    )


COMPARABLE = 0.35
AGREEMENT = 0.65
PLANT_RATE = 0.68


def locate(locations: Row, rows: Row) -> tuple[Row, Row]:
    sites, groups = locations["sites"], locations["groups"]
    found = {k: packets.boxes(x, rows[k]) for k, x in sites.items()}
    checks = {k: x["copy"] for k, x in sites.items() if x["copy"]}
    arms = [list(a) for a in zip(*groups, strict=True)]
    summary = repeat_report([k for g in groups for k in g], checks, found)
    controls = [k for g in locations["controls"] for k in g]
    exact = sum(scoring.agree(found[k], sites[k]["truth"]["boxes"]) for k in controls)
    report: Row = dict(
        test=locations["test"],
        repeated=len(checks),
        **summary,
        repeat_by_arm=[repeat_report(a, checks, found) for a in arms],
        quality=[scoring.quality(a, rows) for a in arms],
        repeat_quality=scoring.quality(list(checks), rows),
        unaligned=[sum(found[k] is None for k in a) for a in arms],
        planted=scoring.quality(controls, rows),
        planted_exact=exact,
    )
    received = len(controls) - report["planted"]["lost"]
    if received < 0.8 * len(controls):
        report.update(stats.verdict(locations["test"], "control failed"), sentence=stats.MISSING)
    elif (
        not checks
        or summary["comparable"] < COMPARABLE * len(checks)
        or summary["agreed"] < AGREEMENT * summary["comparable"]
        or exact < PLANT_RATE * received
    ):
        report.update(stats.verdict(locations["test"], "control failed"))
    report["lost_comparisons"] = sum(any(not found[k] for k in g) for g in groups)
    scoring.record_loss(report, "location", len(groups), report["lost_comparisons"], report["unaligned"])
    return report, found


def render(t: int, sites: Row, found: Row, rows: Row, fractions: dict[str, list[float]]) -> dict[str, Image.Image]:
    """Reconstruct each original strip, independently of the role's returned boxes."""
    by_page: dict[str, list[str]] = defaultdict(list)
    for k, x in sites.items():
        if not x["copy"] and found[k]:
            by_page[x["page"]].append(k)
    guides, known = bands.table(), photos()
    revised = any("source" in site for site in sites.values())
    if revised:
        from routes.v import real_lines

        donor = pictures.photo("004_1r.jpg")
    else:
        controls = calibration.strips(t)
    crops = {}
    for page, keys in by_page.items():
        source = None if page == "plant" else pictures.photo(known[page])
        for k in keys:
            site = sites[k]
            if source is not None:
                strip = bands.numbered(source, guides[page], site["line"])
            elif revised:
                truth = site["truth"]
                actual, strip = real_lines.make(
                    donor, site["source"], round(truth["gap"] * truth["body"]), site["size"], truth["body"]
                )
                if actual != site:
                    raise ValueError("planted key no longer follows f1r")
                real_lines.prove(actual, strip)
            else:
                strip = controls[site["plant"]][1]
            fractions[k] = []
            if page == "plant" and revised:
                card = real_lines.issue(site, strip, found[k], rows[k]["body"])
            else:
                card = pictures.render(strip, found[k], rows[k]["body"], site["size"], fractions[k])
            if card is not None:
                crops[k] = card
    return crops


def diagnostics(keys: list[str], rows: Row, found: Row) -> Row:
    pairs = [found[k] for k in keys if found[k]]
    return dict(
        n=len(pairs),
        overlap=sum(a[2] > b[0] for a, b in pairs),
        overlap_share=sum(a[2] > b[0] for a, b in pairs) / len(pairs) if pairs else None,
        median_body=median(rows[k]["body"] for k in keys if found[k]) if pairs else None,
        median_heights=[median(pair[i][3] - pair[i][1] for pair in pairs) for i in (0, 1)] if pairs else [],
        median_widths=[median(pair[i][2] - pair[i][0] for pair in pairs) for i in (0, 1)] if pairs else [],
    )


def control_screen(groups: list[list[str]], cards: dict[str, Image.Image], sites: Row) -> dict[str, float]:
    """The four descriptive pairs cannot rescue primary calibration."""
    complete = [g for g in groups[: calibration.PRIMARY] if all(k in cards for k in g)]
    if len(complete) < scoring.MIN_PAIRS:
        return {"insufficient": 1.0}
    return scoring.shortcuts(complete, {k: cards[k] for g in complete for k in g}, sites)


def plan(base: Path | None, locations: Row, rows: Row) -> Row:
    """Discard a whole comparison on any lost member. Never substitute the re-show."""
    t, sites, groups = locations["test"], locations["sites"], locations["groups"]
    report, found = locate(locations, rows)
    report["geometry"] = [diagnostics(list(arm), rows, found) for arm in zip(*groups, strict=True)]
    if "status" in report:
        return report
    aligned = [g for g in groups if all(found[k] for k in g)]
    report["aligned"] = ready = readiness(t, aligned, sites)
    if "status" in ready:
        return {**report, **stats.verdict(t, "too few")}
    fractions: dict[str, list[float]] = {}
    crops = render(t, sites, found, rows, fractions)
    for metrics, arm in zip(report["geometry"], zip(*groups, strict=True), strict=True):
        usable_ink = [fractions[k] for k in arm if k in crops]
        metrics["rendered"] = len(usable_ink)
        metrics["median_ink_fraction"] = [median(v) for v in zip(*usable_ink, strict=True)]
    usable = [g for g in aligned if all(k in crops for k in g)]
    report["cropped"] = ready = readiness(t, usable, sites)
    report["bad_crop"] = [sum(k not in crops for k in a) for a in zip(*aligned, strict=True)]
    scoring.record_loss(report, "cutting", len(aligned), len(aligned) - len(usable), report["bad_crop"])
    report["lost_comparisons"] = len(groups) - len(usable)
    if "status" in ready:
        return {**report, **stats.verdict(t, "too few")}
    report["screen"] = scoring.leak(usable, crops, sites)
    complete = [g for g in locations["controls"] if all(k in crops for k in g)]
    report["planted_pairs"] = len(complete)
    if len(complete) < scoring.MIN_PAIRS:
        return {**report, **stats.verdict(t, "control failed")}
    controls = {k: crops[k] for g in complete for k in g}
    report["shortcuts"] = scoring.shortcuts(complete, controls, sites)
    report["primary_shortcuts"] = control_screen(locations["controls"], controls, sites)
    if (
        not report["screen"]["pass"]
        or max(*report["shortcuts"].values(), *report["primary_shortcuts"].values()) >= 0.75
    ):
        return {**report, **stats.verdict(t, "control failed")}
    return deal(base, locations, rows, usable, crops, report)


def deal(
    base: Path | None,
    locations: Row,
    rows: Row,
    usable: list[list[str]],
    crops: dict[str, Image.Image],
    report: Row,
) -> Row:
    t, sites = locations["test"], locations["sites"]
    rng = random.Random(SEED + 2000 * t)
    aliases = {k: packets.name(rng) for g in usable for k in g}
    report["groups"] = [[aliases[k] for k in g] for g in usable]
    report["sheet"] = {a: sites[k]["sheet"] for k, a in aliases.items()}
    report["known"] = {a: rows[k]["recognised"] for k, a in aliases.items()}
    if t == 3:
        report["addresses"] = {
            a: [sites[k]["page"], sites[k]["line"], sites[k]["start"] + len(sites[k]["pair"][0]) - 1]
            for k, a in aliases.items()
        }
    report["aliases"] = dict(aliases)
    report["profile"] = {
        a: [
            sites[k]["previous"],
            sites[k]["before_y"],
            sites[k]["start"] / len(sites[k]["text"]),
            len(sites[k]["text"]) - sites[k]["start"] - len("".join(sites[k]["pair"])),
        ]
        for k, a in aliases.items()
    }
    families = [list(g) for g in report["groups"]]
    add_controls(locations, crops, report, rng, aliases, families)
    heights = {a: sites[k]["size"] for k, a in aliases.items() if k in crops}
    images = {a: pictures.labelled(crops[k], heights[a]) for k, a in aliases.items() if k in crops}
    selected = rng.sample(list(images), math.ceil(len(images) / 10))
    copies = {packets.name(rng): original for original in selected}
    for new, original in copies.items():
        images[new], heights[new] = images[original], heights[original]
        next(fam for fam in families if original in fam).append(new)
    report["copies"] = copies
    origins = None
    if "appearances" in locations:
        origins = {a: sites[k] for k, a in aliases.items() if k in crops}
        origins.update({a: origins[old] for a, old in copies.items()})
    calls = packets.deal(base, rng, images, families, heights, origins)
    report["calls"] = packets.revised(calls) if origins is not None else calls
    if len(report["calls"]) + len(locations["calls"]) > 60:
        raise ValueError("job cap exceeded")
    return report


def add_controls(
    locations: Row,
    crops: dict[str, Image.Image],
    report: Row,
    rng: random.Random,
    aliases: dict[str, str],
    families: list[list[str]],
) -> None:
    sites = locations["sites"]
    report.update(controls=[], missing_controls={})
    for a, b in locations["controls"]:
        family = []
        for k in (a, b):
            new = aliases[k] = packets.name(rng)
            if k in crops:
                family.append(new)
            else:
                report["missing_controls"][new] = dict(uncut=True, lost=True, unclear=True, recognised=False)
        if family:
            families.append(family)
        report["controls"].append([aliases[a], aliases[b], sites[a]["truth"]["gap"], sites[b]["truth"]["gap"]])
