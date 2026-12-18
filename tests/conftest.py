"""Shared test options and a small made-up copy of the project data."""
from __future__ import annotations

import io
import json
import re
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--sealed", action="store_true", help="also run the tests that read the sealed originals")


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if config.getoption("--sealed"):
        return
    skip = pytest.mark.skip(reason="sealed originals: run with --sealed")
    for item in items:
        if "sealed" in item.keywords:
            item.add_marker(skip)


def pytest_terminal_summary(terminalreporter: pytest.TerminalReporter) -> None:
    n = sum("sealed" in r.keywords for r in terminalreporter.stats.get("skipped", []))
    terminalreporter.write_line(f"sealed tests skipped: {n}")


# page, $Q, $B, $I, $L, words per page. Odd headers copy the kinds of the real file.
PAGES = [
    ("f1r", "A", "1", "T", "A", 12), ("f1v", "A", "1", "H", "A", 30),
    ("f2r", "A", "2", "H", "A", 20), ("f2v", "A", "2", "H", "A", 20),
    ("f3r", "A", "3", "H", "A", 10), ("f3v", "A", "3", "H", "A", 10),
    ("f4r", "A", "4", "H", "A", 15), ("f4v", "A", "4", "H", "A", 15),
    ("f70v2", "J", "1", "Z", "", 9), ("f70v1", "J", "1", "Z", "", 9),
    ("f71r", "K", "1", "Z", "", 5), ("f71v", "K", "1", "Z", "", 5),
    ("f88v", "O", "2", "P", "A", 25), ("f89r1", "O", "2", "P", "A", 10), ("f89r2", "O", "2", "P", "A", 10),
    ("fRos", "N", "1", "C", "B", 40), ("f116v", "T", "1", "S", "B", 6),
]
LABELS = ["[Front cover]", "1r", "1v", "2r", "2v", "3r", "3v", "4r", "4v", "70v (part)", "70v (part)", "71r",
          "71v", "85v and 86r (foldout)", "88v and 89r", "116v", "[Spine]"]


def ivtff(alphabet: str, word: str, absent: tuple[str, ...] = ()) -> str:
    out = [f"#=IVTFF {alphabet} 2.0 M 5", "# made-up test file", "#"]
    for page, q, b, i, lang, n in PAGES:
        if page in absent:
            continue
        tail = f" $L={lang}" if lang else ""
        out.append(f"<{page}>      <! $Q={q} $P=A $B={b} $I={i}{tail} $H=@>")
        out.append(f"# a comment about {page} that must not reach the open view")
        for k in range(0, n, 5):
            ws = [f"{word}{'y' * (j % 3)}" for j in range(k, min(k + 5, n))]
            out.append(f"<{page}.{k // 5 + 1},{'@' if k == 0 else '+'}P0>       {'.'.join(ws)}")
    return "\n".join(out) + "\n"


def jpeg(tail: str) -> bytes:
    """A small valid JPEG file. The text after its end makes each file different."""
    out = io.BytesIO()
    Image.effect_noise((32, 32), 50).save(out, "JPEG")
    return out.getvalue() + tail.encode()


def slug_name(i: int, label: str) -> str:
    return f"{i:03d}_" + re.sub(r"[^0-9A-Za-z]+", "-", label).strip("-") + ".jpg"


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A made-up project folder with originals of every kind, under tmp_path/project."""
    root = tmp_path / "project"
    trans = root / "data" / "transliteration"
    trans.mkdir(parents=True)
    for name, text in {
        "ZL3b-n.txt": ivtff("Eva-", "dain"),
        "IT2a-n.txt": ivtff("EvaT", "chol", absent=("f116v", "fRos")),
        "GC2a-n.txt": ivtff("v101", "8aM", absent=("f116v",)),
        "RF1b-e.txt": ivtff("Eva-", "okar"),
    }.items():
        (trans / name).write_text(text, encoding="utf-8", newline="\n")
    images, pages = root / "data" / "images", root / "data" / "pages"
    images.mkdir()
    pages.mkdir()
    items = []
    for i, label in enumerate(LABELS, 2):
        (images / slug_name(i, label)).write_bytes(jpeg(f"image {i}"))
        (pages / slug_name(i, label).replace(".jpg", ".jpeg")).write_bytes(f"page {i}".encode())
        body = {"id": f"https://example.org/{i}.jpg"}
        items.append({"label": {"none": [label]}, "items": [{"items": [{"body": body}]}]})
    (pages / "index.csv").write_text("pdf_page,label\n", encoding="utf-8")
    (root / "data" / "yale-manifest.json").write_text(json.dumps({"items": items}), encoding="utf-8")
    (root / "owner.pdf").write_bytes(b"not to be moved")
    return root
