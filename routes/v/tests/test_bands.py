"""The band must name the physical row without covering any original ink."""

import numpy as np
from PIL import Image, ImageDraw

from routes.v import packets


def test_bands_keep_page_pixels() -> None:
    from routes.v import bands

    im = Image.new("RGB", (1600, 1000), "white")
    for y in (150, 223, 540):
        for x in range(200, 1200, 15):
            ImageDraw.Draw(im).rectangle((x, y - 6, x + 6, y + 6), fill="black")
    centers = bands.detect(im, 3)
    assert all(abs(y - z) < 6 for y, z in zip(centers, (150, 223, 540), strict=True))
    view = bands.numbered(im, centers, 2)
    assert view.width > im.width
    assert view.crop((bands.MARGIN, 0, bands.MARGIN + 1600, view.height)).getextrema()[0] == (0, 255)
    assert np.min(np.asarray(view.crop((0, 0, bands.MARGIN, view.height)).convert("L"))) < 100
    assert packets.LOCATION_LOAD <= 18


def test_tag_inside_first_band_is_removed_before_both_cuts() -> None:
    from routes.v import bands, pages, pictures

    im = Image.new("RGB", (1000, 1000), "white")
    pen = ImageDraw.Draw(im)
    pen.rectangle((865, 53, 905, 72), fill="black")
    pen.rectangle((800, 53, 848, 72), fill="black")
    pictures.hide_numbers(im, "f108r")
    assert im.getpixel((876, 65)) == (255, 255, 255)
    assert im.getpixel((830, 65)) == (0, 0, 0)
    view = pages.numbered(im, [68])
    assert view.getpixel((pages.SIDE + round(876 * 2.4), 40 + 156)) == (255, 255, 255)
    strip = bands.numbered(im, [68], 1)
    assert strip.getpixel((bands.MARGIN + 876, bands.RADIUS - 3)) == (255, 255, 255)


def test_pilot_folio_is_covered() -> None:
    from routes.v import pictures

    im = Image.new("RGB", (1000, 1000), "black")
    pictures.hide_numbers(im, "f1r")
    assert im.getpixel((833, 70)) == (255, 255, 255)
    assert im.getpixel((833, 125)) == (0, 0, 0)
