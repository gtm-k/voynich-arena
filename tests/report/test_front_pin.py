"""The reviewed text of the front page, the guide and the notice is pinned.

The phrase checks in test_front.py bind each number and each stated result. A sentence added around a checked
phrase can still turn its meaning. This pin detects any departure from the pinned text.
It cannot tell whether a new pin had a new review. The person who records a new SHA-256 in front_pin.json
confirms that review and names it there.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PIN = json.loads((ROOT / "tests/report/front_pin.json").read_text(encoding="utf-8"))
README = (ROOT / "README.md").read_text(encoding="utf-8")

# Edits that keep every checked phrase of test_front.py and still turn the meaning (code review rel3, finding 6).
TURNED = (
    ("MarcoP (2019) and quimqu (2026) reported this pattern earlier.",
     "We were wrong to say that MarcoP (2019) and quimqu (2026) reported this pattern earlier."),
    ("- It does not show that the manuscript has no message.",
     "- Myth: It does not show that the manuscript has no message."),
    ("Lines of unread words", "Lines of words we can now read"),
)


def digest(text: str) -> str:
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


@pytest.mark.parametrize("name", sorted(PIN["files"]))
def test_the_text_is_the_reviewed_text(name: str) -> None:
    text = (ROOT / name).read_text(encoding="utf-8")
    assert digest(text) == PIN["files"][name], (
        f"{name} differs from the reviewed text ({PIN['reviewed']}). "
        "Have the new text reviewed. Recording its SHA-256 and the review in front_pin.json is a manual step."
    )


def test_the_pin_names_its_review() -> None:
    assert set(PIN["files"]) == {"README.md", "GUIDE.md", "NOTICE.md"}
    assert "agreement" in PIN["reviewed"] and "review" in PIN["reviewed"]


@pytest.mark.parametrize(("old", "new"), TURNED)
def test_an_edit_around_a_checked_phrase_fails_the_pin(old: str, new: str) -> None:
    assert README.count(old) == 1
    assert digest(README.replace(old, new)) != PIN["files"]["README.md"]
