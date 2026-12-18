"""Row centres on a 1,000-high page. Geometry only, independent of word boundaries."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from routes.v.design import ROOT

MARGIN = 70
RADIUS = 190
TABLE = ROOT / "results/v/bands.json"


def detect(page: Image.Image, count: int) -> list[int]:
    """Suggest peaks of short horizontal dark strokes. Check the suggestions before use."""
    gray = page.convert("L").resize((900, 1000))
    pixels = np.asarray(gray, dtype=float)[:, 70:840]
    blur = np.asarray(gray.filter(ImageFilter.GaussianBlur(3)), dtype=float)[:, 70:840]
    profile = np.clip(blur - pixels - 4, 0, 50).mean(axis=1)
    score = np.convolve(profile, np.ones(6), "same") - 0.18 * np.convolve(profile, np.ones(22), "same")
    score[:53] = score[922:] = -np.inf
    peaks = []
    for _ in range(count):
        y = int(score.argmax())
        peaks.append(y)
        score[y - 11 : y + 12] = -np.inf
    return sorted(peaks)


def table(path: Path = TABLE) -> dict[str, list[int]]:
    rows: dict[str, list[int]] = json.loads(path.read_bytes())
    if any(v != sorted(set(v)) or not v or min(v) <= 0 or max(v) >= 1000 for v in rows.values()):
        raise ValueError("invalid band table")
    return rows


def numbered(page: Image.Image, centers: list[int], line: int) -> Image.Image:
    """One full-width strip per address. Put the numbers on new gutters only."""
    y = round(centers[line - 1] * page.height / 1000)
    strip = page.crop((0, y - RADIUS, page.width, y + RADIUS)).convert("RGB")
    out = Image.new("RGB", (strip.width + 2 * MARGIN, strip.height), "white")
    out.paste(strip, (MARGIN, 0))
    draw = ImageDraw.Draw(out)
    for i, c in enumerate(centers, 1):
        u = round(c * page.height / 1000) - y + RADIUS
        if not 0 <= u < out.height:
            continue
        for x in [0, out.width - MARGIN]:
            color = "black" if i == line else "#686868"
            draw.text((x + MARGIN // 2, u), str(i), color, ImageFont.load_default(size=28), anchor="mm")
            if i == line:
                draw.rectangle((x + 2, u - 20, x + MARGIN - 3, u + 20), outline=color, width=3)
    return out
