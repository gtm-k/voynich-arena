"""Copies of parked work in a lasting place: python -m routes.h keep TARGET FROM

Copies the folder FROM to TARGET without what can be made again (environment, corpora, photos, caches), keeps the lister
of opened files, and prints the hash of every copied file as JSON. It never writes over a file.
"""
from __future__ import annotations

import json
import shutil
from collections.abc import Sequence
from pathlib import Path

from arena.core.files import sha256

LEFT_OUT = {".venv", "data", "images"}             # at the top of the folder only
LISTER = ".venv/Lib/site-packages/sitecustomize.py"


def keep(source: Path, target: Path) -> dict[str, str]:
    """The copied files and their hashes, checked against the source."""
    files = [p for p in sorted(source.rglob("*")) if p.is_file() and "__pycache__" not in p.parts
             and p.relative_to(source).parts[0] not in LEFT_OUT]
    if (source / LISTER).is_file():
        files.append(source / LISTER)
    target.mkdir(parents=True)                      # an error when it is there
    out = {}
    for path in files:
        name = "sitecustomize.py" if path == source / LISTER else path.relative_to(source).as_posix()
        if name in out:
            raise RuntimeError(f"two files for one place: {name}")
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target / name)
        out[name] = sha256(target / name)
        if out[name] != sha256(path):
            raise RuntimeError(f"the copy of {name} is not equal")
    return out


def main(args: Sequence[str]) -> None:
    print(json.dumps(keep(Path(args[1]), Path(args[0])), indent=1))
