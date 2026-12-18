"""Fetch the full-size Yale photos that the manifest lists, one at a time. Files already present are skipped.

    python tools/fetch_images.py data/yale-manifest.json data/images
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.request
from collections.abc import Callable
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from arena.core.images import image_name, is_jpeg, read_labels  # noqa: E402


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=120) as reply:
        data: bytes = reply.read()
    return data


def fetch_all(manifest: Path, out: Path, get: Callable[[str], bytes] = fetch, pause: float = 1.0) -> list[str]:
    """Fetch what is missing. Returns the labels of the photos that did not arrive as a JPEG file."""
    out.mkdir(parents=True, exist_ok=True)
    items = json.loads(manifest.read_text(encoding="utf-8"))["items"]
    lost = []
    for i, (label, item) in enumerate(zip(read_labels(manifest), items, strict=True), 2):
        path = out / (image_name(i, label) + ".jpg")
        if path.exists() and is_jpeg(path):
            continue
        for attempt in range(4):
            try:
                data = get(item["items"][0]["items"][0]["body"]["id"])
                part = path.with_suffix(".part")
                part.write_bytes(data)
                if not is_jpeg(part):
                    part.unlink()
                    raise OSError("the reply is no whole JPEG file")
                os.replace(part, path)
                break
            except OSError as e:
                print(label, attempt, e, flush=True)
                time.sleep(10 * pause * (attempt + 1))
        else:
            lost.append(label)
        time.sleep(pause)
    return lost


def main() -> int:
    lost = fetch_all(Path(sys.argv[1]), Path(sys.argv[2]))
    print(f"{len(lost)} photos not fetched {lost}")
    return 1 if lost else 0


if __name__ == "__main__":
    sys.exit(main())
