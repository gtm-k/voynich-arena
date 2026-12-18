"""data/manifest.json: hashes of the committed data, and source, licence and hash of the originals.

"state" is "pre-build" until tools/prepare.py build has written the open view, then "built".
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from arena.core import openview
from arena.core.files import sha256

REQUIRED = ("data/sheets.csv", "data/yale-manifest.json", "data/image_pages.csv", "data/open/text/ZL3b-n.txt",
            "data/open/text/IT2a-n.txt", "data/open/text/GC2a-n.txt")


def load(root: Path) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((root / "data" / "manifest.json").read_text(encoding="utf-8"))
    return data


def _compare(entry: dict[str, str], places: list[Path]) -> str | None:
    found = [p for p in places if p.is_file()]
    if not found:
        return f"missing: {entry['path']}"
    if any(sha256(p) != entry["sha256"] for p in found):
        return f"changed: {entry['path']}"
    return None


def verify(root: Path, photos: bool = False, originals: Path | None = None) -> list[str]:
    """Faults in the required files; with photos the open photos; with originals every file in that seal folder."""
    data = load(root)
    out = [_compare(e, [root / e["path"]]) for e in data["required"]]
    listed = {e["path"] for e in data["required"]}
    if data.get("state") == "built":
        out += [f"not listed: {p}" for p in REQUIRED if p not in listed]
    elif data.get("state") != "pre-build" or not listed:
        out.append("the manifest has no valid state, or lists no required file")
    if (photos or originals) and not data["optional"]:
        out.append("the manifest lists no original yet: prepare.py build has not run")
    if photos:
        out += openview.check(root)          # finds a photo that is missing or that should not be there
        entries = {e["path"]: e for e in data["optional"]}
        lists = all((root / "data" / x).is_file() for x in ("sheets.csv", "image_pages.csv"))
        for name in sorted(openview.image_files(root)) if lists else []:
            shown, entry = root / "data/open/images" / name, entries.get(f"data/images/{name}")
            if entry is None:
                out.append(f"not listed: data/images/{name}")
            else:
                out.append(_compare(entry, [shown]))     # a folder with that name is "missing"
    if originals:
        out += [_compare(e, [root / e["path"], originals / e["path"]]) for e in data["optional"]]
    return [x for x in out if x]
