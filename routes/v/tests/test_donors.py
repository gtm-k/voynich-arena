"""Measure the actual connected ink on open f1r, independently of the gap key."""

import numpy as np
import pytest
from PIL import Image
from scipy.ndimage import find_objects, label  # type: ignore[import-untyped]

from routes.v import calibration, design, packets, pictures


def contours(card: Image.Image) -> tuple[int, int]:
    """Read the facing edges of the two largest strokes, ignoring detached specks."""
    marks, _ = label(np.asarray(card) < 245, structure=np.ones((3, 3)))
    blobs = find_objects(marks)
    order = np.argsort(np.bincount(marks.ravel())[1:])[-2:]
    left, right = sorted([blobs[i][1] for i in order], key=lambda s: s.start)
    return left.stop - 1, right.start


@pytest.mark.skipif(not (design.PHOTOS / "004_1r.jpg").exists(), reason="needs the open calibration photo")
def test_fourth_t_real_contours() -> None:
    # Pair 4 is the former DTXAWFGBYV. 28 px body, 9/24 + 1 body gives 38 px.
    site, strip = calibration.strips(0, 24)[7]
    card = packets.checked_card(site, strip)
    x, y = contours(card)
    assert (y - x - 1) / 60 == pytest.approx(38 / 28, abs=0.02)


@pytest.mark.skipif(not (design.PHOTOS / "004_1r.jpg").exists(), reason="needs the open calibration photo")
def test_pilot_raster_truth_table() -> None:
    # Source blank columns and body pixels, by strip, from the specified 0, 1, 6, 9, 12 grid.
    # No comparison uses plan gaps, boxes or midpoint as a source of answers.
    steps = [
        (0, 24),
        (32, 32),
        (1, 32),
        (29, 28),
        (6, 24),
        (30, 24),
        (9, 24),
        (38, 28),
        (10, 20),
        (48, 32),
        (0, 28),
        (32, 32),
    ]
    for i, ((site, strip), (width, body)) in enumerate(zip(calibration.strips(0, 24), steps, strict=True)):
        card = packets.checked_card(site, strip)
        if width == 0:
            assert site["truth"]["join"]
            # The same connected stroke reaches both signs. Ignore clipped neighbours.
            marks, _ = label(np.asarray(card) < 245, structure=np.ones((3, 3)))
            assert any(x.start < 510 and x.stop > 680 for _, x in find_objects(marks))
            continue
        x, y = contours(card)
        assert (y - x - 1) / (60 if i < 8 else 96) == pytest.approx(width / body, abs=0.02)


def test_context_controls_use_realistic_pairs(monkeypatch: pytest.MonkeyPatch) -> None:
    from routes.v.tests.test_calibration import donor

    page = donor()
    monkeypatch.setattr(pictures, "photo", lambda name: page)
    pairs = [tuple(x["pair"]) for x, _ in calibration.strips(3)[::2]]
    assert len(pairs) == 64
    primary = pairs[:60]
    assert 37 <= sum(a == "l" for a, _ in primary) <= 44
    assert {("l", "ch"), ("l", "d"), ("l", "o")} <= set(primary)
