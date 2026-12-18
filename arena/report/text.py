"""Parts of a findings file as HTML: its main result, and the opinion of the other model.

Findings are written in a small part of Markdown: headings, paragraphs, flat or nested lists, tables, bold, italic,
code and links. Everything is escaped first, so a file can add no markup of its own.
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterable
from dataclasses import dataclass

OPINION = re.compile(r"\**Opinion of (?:the other model|the model that did not write this page|Astra)")
NOT_YET = "not yet checked"
ND = re.compile(r"not detected(?:&quot;)?", re.I)
# Route F speaks of a proposal for the manuscript, which is a key and not a rule.
OLD = re.compile(r"\b(?:official|proposed|proposals?(?! for the manuscript)|undecided|not (?:yet )?decided)\b", re.I)


@dataclass(frozen=True)
class Part:
    """A heading and the blocks below it, down to the next heading."""

    title: str
    level: int
    blocks: tuple[str, ...]


def parts(text: str) -> list[Part]:
    out: list[Part] = []
    title, level, rows = "", 0, list[str]()

    def close() -> None:
        blocks = tuple(b.strip("\n") for b in re.split(r"\n\s*\n", "\n".join(rows)) if b.strip())
        out.append(Part(title, level, blocks))

    for row in text.splitlines():
        if m := re.match(r"(#+) (.*)", row):
            close()
            title, level, rows = m[2].strip(), len(m[1]), []
        else:
            rows.append(row)
    close()
    return [p for p in out if p.title or p.blocks]


def title_of(text: str) -> str:
    return next((p.title for p in parts(text) if p.level == 1), "")


def lead(text: str) -> list[tuple[str, str]]:
    """The main result as (heading, block): the first paragraph when it opens in bold, without a heading, or the bold
    opening of each section with the heading, which holds the question. D1 gives its result below the calibration
    table. Otherwise a plain first paragraph can give the result, as in D2."""
    # The dated line belongs to the source. It must not displace the original lead.
    found = parts(text.replace("Since 2026-12-17 rule 2.2 is the official rule; this text was written before.\n", ""))
    top = next((p for p in found if p.level == 1), None)
    named = [b for b in (top.blocks if top else []) if b.startswith("**Result.**")]
    if named:
        return [("", named[0])]
    if top and top.blocks and top.blocks[0].startswith("**"):
        return [("", top.blocks[0])]
    if top and "Route D1:" in top.title:
        calibration = next((p.blocks for p in found if p.title.startswith("Calibration (")), ())
        return [("", b) for b in calibration if b.startswith("**")][:1]
    bold = [
        (p.title, p.blocks[0])
        for p in found
        if p.level == 2 and p.blocks and p.blocks[0].startswith("**") and not OPINION.match(p.blocks[0])
    ]
    return bold or [("", b) for b in (top.blocks[:1] if top else ())]


def opinion(text: str) -> list[tuple[str, list[str]]]:
    """What the other model said: (heading, blocks). Empty when the file has no such place."""
    out = []
    for p in parts(text):
        if p.level > 1 and OPINION.match(p.title):
            out.append((p.title, list(p.blocks)))
        elif said := [b for b in p.blocks if OPINION.match(b)]:
            out.append((p.title if said[0].startswith("**") else "", said))
    return out


def old_words(blocks: Iterable[str]) -> bool:
    """A block uses a word for the rules, or for their state, from before the owner's decision."""
    return any(OLD.search(" ".join(b.split())) for b in blocks)


# Apply the edits in order. The final edit puts the two conclusions of A and C in today's order.
NAME_EDITS = (
    (re.compile(r"The plan asked for a commit of the checks before the scoring\."),
     "The checks were due in a commit before scoring."),
    (re.compile(r"The review reports are kept with the project's plan, which is not part of this repository\."),
     "The review reports are outside this repository."),
    (re.compile(r"attempt, and its final check is still open\."), "attempt. This account predates the final review."),
    (re.compile("the official and the proposed status"), "the statuses under both rules"),
    (re.compile("the four official results"), "the four results under rule 2.1"),
    (re.compile(r"the proposed rule 2\.2, on which the owner has not decided,"), "rule 2.2"),
    (re.compile(r"rule 2\.2, which the owner chose as official on 2026-12-17 05:33 "
                r"\(the code still writes 2\.1 first until phase 11\),"), "rule 2.2"),
    (re.compile(r"Under the official rule 2\.1 ([^.]+\.) (Under rule 2\.2 [^.]+\.)"), r"\2 Under rule 2.1 \1"),
)


def current_names(block: str) -> str:
    """Update rule names in the historical summaries and opinions displayed on the page only."""
    for pattern, replacement in NAME_EDITS:
        block = pattern.sub(replacement, block)
    return block


def inline(text: str) -> str:
    out = html.escape(text, quote=True)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', out)
    out = re.sub(r"\[([^\]]+)\]\([^)\s]+\)", r"\1", out)  # a file of the repository: its name alone
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out, flags=re.S)
    return re.sub(r"(?<![\w*])\*([^*\s][^*]*?)\*(?![\w*])", r"<em>\1</em>", out)


def block(text: str, beside: str = "", where: str = "") -> str:
    """One block as HTML. "beside" is put after each "not detected": the controls read and their interval. "where" says
    in the name of a table which part of the page it belongs to."""
    rows = text.split("\n")
    if len(rows) > 1 and rows[0].startswith("|") and re.fullmatch(r"[|\s:-]+", rows[1]):
        out = _table([r for i, r in enumerate(rows) if i != 1], where)
    elif re.match(r"\s*- ", rows[0]):
        items: list[str] = []
        for row in rows:
            if m := re.match(r"\s*- (.*)", row):
                items.append(m[1])
            else:
                items[-1] += " " + row.strip()
        out = "<ul>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>"
    else:
        out = f"<p>{inline(' '.join(rows))}</p>"
    return ND.sub(lambda m: f"{m[0]} [{html.escape(beside)}]", out) if beside else out


def _table(rows: list[str], where: str) -> str:
    cells = [[inline(c.strip()) for c in r.strip().strip("|").split("|")] for r in rows]
    head = "".join(f'<th scope="col">{c}</th>' for c in cells[0])
    body = "".join(
        f'<tr><th scope="row">{r[0]}</th>' + "".join(f"<td>{c}</td>" for c in r[1:]) + "</tr>" for r in cells[1:]
    )
    columns = " and ".join(re.sub(r"<[^>]+>", "", c) for c in cells[0] if c)
    name = f"{html.escape(where)}: {columns}" if where else columns
    return (
        f'<div class="wide" role="region" aria-label="{name}" tabindex="0"><table><thead><tr>{head}'
        "</tr></thead>"
        f"<tbody>{body}</tbody></table></div>"
    )


# --- Checks of the finished page ---

CLAIMS = re.compile(
    r"\b(?:solved|decipher(?:ed|s)?|translated|ruled out|rules? out|excluded|excludes?|meaningless|gibberish|"
    r"honest\w*|transparent\w*|candid(?:ly)?|"
    r"manuscript (?:is|was|has been|can be) read|(?:read|reads) the manuscript)\b",
    re.I,
)
# Whole sentences of the page, each one read: they speak of test texts, or say what the report does not have. A phrase
# is never allowed by itself.
ALLOWED: tuple[str, ...] = ()
BLOCKS = ("p", "li", "td", "th", "dd", "dt", "h1", "h2", "h3", "h4", "caption", "summary")


def opinion_pending(markup: str) -> bool:
    """Separate blocks, but keep words intact across inline formatting."""
    spaced = re.sub(r"</(?:" + "|".join(BLOCKS) + ")>", " ", markup)
    visible = html.unescape(re.sub(r"<[^>]+>", "", spaced))
    return NOT_YET in " ".join(visible.split()).casefold()


def claims(page: str, allowed: Iterable[str] = ALLOWED) -> list[str]:
    """Words that could claim too much, each with its surroundings, outside the sentences that were read.

    This is a partial search for a list of words. A claim in other words passes, so a person has to read the page.
    """
    plain = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<style>.*?</style>", "", page)))
    plain = " ".join(plain.split())
    for good in allowed:
        plain = plain.replace(good, " ")
    return [plain[max(0, m.start() - 60) : m.end() + 40] for m in CLAIMS.finditer(plain)]


def alone(page: str) -> list[str]:
    """Every "not detected" that does not stand with its "x of 20" and its interval in the same block."""
    out = []
    for m in re.finditer(r"not\s+detected", page, re.I):
        start = max(page.rfind(f"<{t}", 0, m.start()) for t in BLOCKS)
        end = min((e for t in BLOCKS if (e := page.find(f"</{t}>", m.end())) >= 0), default=len(page))
        here = page[start:end]
        if not re.search(r"\d+ of 20\b", here) or "interval" not in here:
            out.append(re.sub(r"<[^>]+>", "", here)[:200])
    return out
