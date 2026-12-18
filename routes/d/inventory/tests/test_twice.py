"""The same drawing on two photos."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from routes.d.inventory import twice


def photo(seed: int, at: tuple[int, int] | None = None) -> Image.Image:
    """A page with random strokes, and at one place the same small drawing on each page that has it."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGB", (1500, 1800), (225, 210, 180))
    draw = ImageDraw.Draw(im)
    for x, y, w, h in rng.integers(20, 1300, (40, 4)):
        draw.line([(x, y), (w, h + 300)], fill=(90, 60, 30), width=6)
    if at:
        im.paste((225, 210, 180), (*at, at[0] + 400, at[1] + 400))
        for x, y, w, h in np.random.default_rng(99).integers(10, 390, (25, 4)):
            draw.line([(at[0] + x, at[1] + y), (at[0] + w, at[1] + h)], fill=(40, 90, 50), width=9)
    return im


def test_a_repeated_drawing_is_found_although_the_photo_is_turned_and_smaller() -> None:
    first, second = photo(1, (300, 500)), photo(2, (800, 900)).rotate(1.3, expand=True)
    second = second.resize((round(second.width * 0.97), round(second.height * 0.97)))
    box = (300, 500, 700, 900)
    control, other = twice.repeat(first, box, second), twice.repeat(first, box, photo(3))
    assert control > 0.6 and not twice.shown_twice({"best": other, "control": control})
    assert twice.shown_twice({"best": control, "control": control})
