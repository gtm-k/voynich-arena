"""Rebuild the paper from local files, leaving the checkout untouched."""

import base64
import re
import shutil
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper"
SOURCE = re.sub(r"<!--.*?-->", "", (PAPER / "paper.md").read_text(encoding="utf-8"), flags=re.S)
FIGURES = re.findall(r"!\[([^\]]+)\]\(([^)]+)\)", SOURCE)


@pytest.fixture
def copy(tmp_path: Path) -> Path:
    return shutil.copytree(PAPER, tmp_path / "paper", ignore=shutil.ignore_patterns("paper.html", "numbers.json"))


def test_register_matches_the_archive(copy: Path) -> None:
    output = copy / "numbers.json"
    subprocess.run([sys.executable, "-IB", copy / "numbers.py", ROOT], check=True)
    assert output.read_bytes() == (PAPER / "numbers.json").read_bytes()
    assert b"\r" not in output.read_bytes()


def test_all_linked_figures_exist() -> None:
    assert FIGURES
    for alt, name in FIGURES:
        assert alt.strip() and (PAPER / name).is_file(), name


@pytest.mark.skipif(
    find_spec("matplotlib") is None,
    reason="Rebuilding the figures requires Matplotlib. Install the dev or paper extra.",
)
def test_rebuild_figures(copy: Path) -> None:
    for path in (copy / "figures").glob("figure*"):
        if path.suffix in {".png", ".svg"}:
            path.unlink()
    subprocess.run([sys.executable, "-IB", copy / "figures/make_figures.py", ROOT], check=True)
    # Font paths and image metadata vary by Matplotlib version. Compare the canvas
    # and the named data marks. The script itself checks the scores and counts.
    for _, name in FIGURES:
        with Image.open(copy / name) as new, Image.open(PAPER / name) as saved:
            assert new.size == saved.size
            new.verify()
        compare_marks((copy / name).with_suffix(".svg"), (PAPER / name).with_suffix(".svg"))


def marks(path: Path) -> dict[str, list[float]]:
    """Read path vertices and marker positions in points, skipping glyphs and marker definitions."""
    result = {}
    for group in ET.parse(path).findall(".//{*}g[@id]"):
        name = group.attrib["id"]
        if "-" not in name:
            continue
        assert name not in result, name
        coords = []
        for line in group.findall("{*}path"):
            coords.extend(float(t) for t in line.attrib["d"].split() if t not in ("M", "L", "z"))
        for point in group.findall("{*}g/{*}use"):
            coords.extend((float(point.attrib["x"]), float(point.attrib["y"])))
        # Named axes contain other named groups. All leaf marks must have coordinates.
        assert coords or group.find("{*}g[@id]") is not None, name
        result[name] = [round(x, 4) for x in coords]
    return result


def compare_marks(rebuilt: Path, saved: Path) -> None:
    actual, expected = marks(rebuilt), marks(saved)
    assert expected and actual.keys() == expected.keys()
    for name, coordinates in expected.items():
        assert actual[name] == pytest.approx(coordinates, abs=0.001, rel=0), name


def test_reject_swapped_figure2_series(tmp_path: Path) -> None:
    original = PAPER / "figures/figure2.svg"
    changed = tmp_path / original.name
    svg = ET.parse(original)
    # Keep every group id, symbol and row. Exchange the two measured shares.
    for group in svg.findall(".//{*}g[@id]"):
        if group.attrib["id"].startswith("marks-"):
            partner = group.attrib["id"].replace("marks-", "spaces-")
            mark = group.find(".//{*}use")
            space = svg.find(f".//{{*}}g[@id='{partner}']//{{*}}use")
            assert mark is not None and space is not None
            mark.attrib["x"], space.attrib["x"] = space.attrib["x"], mark.attrib["x"]
    svg.write(changed)
    with pytest.raises(AssertionError, match="marks-B3"):
        compare_marks(changed, original)


def test_rebuild_html(copy: Path) -> None:
    output = copy / "paper.html"
    subprocess.run([sys.executable, "-IB", copy / "build_html.py"], check=True)
    assert output.read_bytes() == (PAPER / "paper.html").read_bytes()


def test_html_preserves_headings_captions_and_open_fields() -> None:
    html = (PAPER / "paper.html").read_text(encoding="utf-8")
    page = ET.fromstring(html)
    headings = [h for h in page.iter() if re.fullmatch(r"h[1-6]", h.tag)]
    ids = [element.attrib["id"] for element in page.iter() if "id" in element.attrib]
    assert len(ids) == len(set(ids))
    assert [(h.tag, "".join(h.itertext())) for h in headings] == [
        (f"h{len(level)}", title) for level, title in re.findall(r"^(#+) (.+)$", SOURCE, re.M)
    ]
    anchors = {a.attrib["href"] for a in page.findall(".//nav//a")}
    assert all("#" + h.attrib["id"] in anchors for h in headings if h.tag == "h2")
    captions = re.findall(r"^Table \w+\. .+$", SOURCE, re.M)
    assert ["".join(c.itertext()) for c in page.iter("caption")] == [
        re.sub(r"[*`]", "", caption) for caption in captions
    ]
    assert len(list(page.iter("table"))) == len(captions)
    for table in page.iter("table"):
        assert table.find("caption") is not None
        assert {th.get("scope") for th in table.iter("th")} == {"row", "col"}
    fields = page.findall('.//mark[@class="open-field"]')
    expected = re.findall(r"\{\{.*?\}\}", SOURCE)
    assert expected == ["{{Sentence on the owner's review and approval.}}"]
    assert len(fields) == html.count("{{") == 1
    for value in ("Gowtham Kethineedi", "https://github.com/gtm-k/voynich-arena, version 0.1.0",
                  "Code licence MIT.", "under CC BY 4.0."):
        assert value in SOURCE and value in "".join(page.itertext())
    for mark, value in zip(fields, expected, strict=True):
        assert "".join(mark.itertext()) == "Open field " + value


def test_html_is_self_contained() -> None:
    html = (PAPER / "paper.html").read_text(encoding="utf-8")
    assert "<!--" not in html and "&lt;!--" not in html
    page = ET.fromstring(html)
    assert not any(e.tag in {"script", "link", "iframe", "object", "embed"} for e in page.iter())
    assert "url(" not in page.findtext("head/style", "").lower()
    images = list(page.iter("img"))
    for image, (alt, name) in zip(images, FIGURES, strict=True):
        assert image.attrib["alt"] == alt
        prefix, data = image.attrib["src"].split(",", 1)
        assert prefix == "data:image/png;base64"
        assert base64.b64decode(data, validate=True) == (PAPER / name).read_bytes()
    assert "$" not in "".join(page.itertext())
    assert len(page.findall('.//div[@class="equation"]')) == SOURCE.count("$$") // 2
    formulas = page.findall(".//{http://www.w3.org/1998/Math/MathML}math")
    assert len(formulas) == len(re.findall(r"\${1,2}[^$]+\${1,2}", SOURCE))
    assert [a.get("href") for a in page.iter("a") if not a.get("href", "").startswith("#")] == re.findall(
        r"\]\((https://[^)]+)\)", SOURCE
    )
