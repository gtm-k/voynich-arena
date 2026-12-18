"""raw.txt of OpenITI to clean.txt: the body after the header, without page marks, tags, line signs and digits.

python data/corpora/arabic/clean.py data/corpora/raw/arabic/*     (each folder holds its raw.txt)

PowerShell gives the * to this script as it is, so the script looks up the folders itself.
"""
from __future__ import annotations

import glob
import re
import sys
from pathlib import Path

HEADER_END = "#META#Header#End#"
SIGNS = re.compile(r"PageV\d+P\d+[A-Z]?|ms\d+|~~|[#|$%@*]|[A-Za-z0-9_]+")


def clean(raw: str) -> str:
    body = SIGNS.sub(" ", raw.split(HEADER_END, 1)[1])
    return "".join(" ".join(x.split()) + "\n" for x in body.splitlines() if x.strip())


def folders(args: list[str]) -> list[Path]:
    """The folders that the arguments name. An argument that names none is an error."""
    out = []
    for arg in args:
        found = sorted(glob.glob(arg))
        if not found:
            raise FileNotFoundError(f"no folder {arg}")
        out += [Path(x) for x in found]
    return out


if __name__ == "__main__":
    for folder in folders(sys.argv[1:]):
        text = clean((folder / "raw.txt").read_text(encoding="utf-8"))
        (folder / "clean.txt").write_text(text, encoding="utf-8", newline="\n")
        print(folder.name, len(text.split()), "words")
