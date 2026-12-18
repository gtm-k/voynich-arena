"""Parts of findings as HTML, and the checks of the finished page."""

from __future__ import annotations

from pathlib import Path

from arena.report import text

FINDINGS = """# Route X: a test

**The five cells are "not detected".** More here.

## 1. Does it hold?

**Yes,** <b>it</b> does.

**Opinion of the other model: agree in part.** One
more row.

## Limits

- a

## Opinion of the other model (Astra), 2026-12-17

| Conclusion | Opinion |
|---|---|
| All are "not detected" | agree |

- first
  - second, with `code`
    and a tail
"""


def test_a_paragraph_named_result_is_the_lead_also_after_a_remark() -> None:
    got = text.lead("# B\n\n**Interim.** Not all is checked.\n\n**Result.** 20 of 20.\n\n## Cells\n\n**No.**\n")
    assert got == [("", "**Result.** 20 of 20.")]


def test_the_lead_is_the_bold_opening_or_the_bold_opening_of_each_section() -> None:
    assert text.lead(FINDINGS) == [("", '**The five cells are "not detected".** More here.')]
    assert text.lead(FINDINGS.replace("**The five", "Text: the five")) == [
        ("1. Does it hold?", "**Yes,** <b>it</b> does.")
    ]
    assert text.title_of(FINDINGS) == "Route X: a test"


def test_a_file_without_a_bold_opening_has_its_first_paragraph_as_lead() -> None:
    """Route D2: the program writes its result as the plain first line. Without it the page would say nothing."""
    assert text.lead("# D2\n\ntoo few pairs\n\n**Notes.** More.\n\n## M1\n\nCounts.\n") == [("", "too few pairs")]


def test_d1_quotes_the_calibration_result_without_the_approval_or_matcher_instructions() -> None:
    source = Path(__file__).resolve().parents[2] / "results/d1/findings.md"
    body = source.read_text(encoding="utf-8")
    [(_, result)] = text.lead(body)
    assert result.startswith("**Both models qualify on set b.**")
    assert "GO" not in result and "matcher folder" not in result and "Phase 7 uses" not in result
    assert text.lead(body.split("## Calibration (")[0]) == []


def test_the_opinion_is_found_as_a_section_and_as_a_paragraph() -> None:
    inside, whole = text.opinion(FINDINGS)
    assert inside == ("1. Does it hold?", ["**Opinion of the other model: agree in part.** One\nmore row."])
    assert whole[0].startswith("Opinion") and len(whole[1]) == 2
    assert text.opinion("# D1\n\n**Opinion of Astra (a fresh session):** it agrees.") == [
        ("D1", ["**Opinion of Astra (a fresh session):** it agrees."])
    ]


def test_blocks_are_escaped_and_not_detected_gets_its_numbers() -> None:
    table, items = text.opinion(FINDINGS)[1][1]
    got = text.block(table, "controls read: 20 of 20, 95% interval 0.83 to 1.00")
    assert "&quot;not detected&quot; [controls read: 20 of 20, 95% interval 0.83 to 1.00]" in got
    assert got.count("<tr>") == 2 and '<th scope="row">' in got
    assert text.block(items) == "<ul><li>first</li><li>second, with <code>code</code> and a tail</li></ul>"
    assert text.block("**Yes,** <b>it</b>") == "<p><strong>Yes,</strong> &lt;b&gt;it&lt;/b&gt;</p>"
    assert text.inline("[a](https://x.org/y) and [b](c/d.json)") == '<a href="https://x.org/y">a</a> and b'
    assert "<a" not in text.inline("[a](javascript:alert)")


def test_a_not_detected_without_its_numbers_is_found() -> None:
    good = "<p>not detected. 19 of 20, 95% interval 0.75 to 1.00</p>"
    assert text.alone(good) == [] and text.alone("<td>not detected</td>" + good) == ["not detected"]
    assert text.alone("<li>not detected; reads 20 of 20</li>") != []
    for lone in (
        "<p>Not detected.</p>",
        "<p>NOT\ndetected</p>",
        "<h4>not detected</h4>",
        "<summary>not detected</summary>",
    ):
        assert len(text.alone(good + lone + good)) == 1, lone


def test_strong_words_are_found_outside_the_checked_uses() -> None:
    assert text.claims("<p>A control is a test text.</p><style>a{}</style>") == []
    for bad in (
        "the text is meaningless",
        "the manuscript is meaningless text",
        "It has no state “solved”",
        "it was deciphered",
        "Latin is ruled out",
        "this is solved",
        "an honest test",
        "the manuscript is read",
        "Italian is excluded",
    ):
        assert len(text.claims(f"<p>{bad}</p>")) == 1, bad


def test_a_table_is_named_by_its_place_and_its_columns() -> None:
    got = text.block("| Cell | **Text** |\n|---|---|\n| a | b |", where="Route X")
    assert got.count('role="region" aria-label="Route X: Cell and Text"') == got.count("aria-label") == 1
