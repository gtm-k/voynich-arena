"""Make the folder of one open attempt: python -m routes.h build TARGET [TARGET2] --images FOLDER --raw FOLDER
[--results FOLDER]. The last one takes kit.json; a kit.json that is there is never written over.

Two folders get the same files. The text comes from the solving parts of A and B only; nothing of the judged parts
goes in, also not their size. routes/h/check.py looks at the finished folder with code of its own.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
from collections.abc import Iterator, Sequence
from pathlib import Path

from arena.core import images, ivtff
from arena.core.files import csv_text, sha256, write_text
from arena.core.units import LAYOUTS, PRIVATE, SIGNS, glyph_words, manuscript_unit
from arena.lang import FOLDER
from arena.lang.build import read_works

ROOT = Path(__file__).resolve().parents[2]
OWN = Path(__file__).resolve().parent / "kit"
ARENA = ("__init__.py", "types.py", "core/__init__.py", "core/files.py", "lang/__init__.py", "lang/model.py",
         "judge/__init__.py", "judge/attempt.py", "judge/decode.py", "judge/keys.py", "judge/rule.py",
         "controls/__init__.py", "controls/ciphers.py", "controls/draw.py", "controls/make.py", "controls/negatives.py")
LANGUAGES = ("german", "italian", "latin", "latin_abbr")     # of Route H, also when the project gets more
LANGUAGE_FILES = ("frozen.json", "model.npz", "controls.npz")
PACKAGES = ("numpy>=2.4,<2.5", "scipy>=1.11", "pillow>=10", "numba>=0.68")
PYTHON = "3.11"


def solving_pages() -> set[str]:
    return {x.page for layout in LAYOUTS for x in manuscript_unit(layout).solving}


def text_rows(layout: str) -> list[tuple[str, str, str, str, str]]:
    """locus, kind, sheet, page and words of each line of the solving part."""
    pages = {p.name: p for p in ivtff.read_pages(ROOT / "data/open/text/ZL3b-n.txt")}
    lines = manuscript_unit(layout).solving
    loci = [x for name in dict.fromkeys(x.page for x in lines) for x in pages[name].lines if glyph_words(x.raw)]
    out = []
    for a, b in zip(lines, loci, strict=True):
        if a.page != b.page or a.words != glyph_words(b.raw):
            raise ValueError(f"line {b.page}.{b.num} does not fit the text unit")
        out.append((f"{b.page}.{b.num}", b.kind, a.sheet, a.page, " ".join(a.words)))
    return out


def glyph_rows() -> list[tuple[str, str]]:
    """What each sign of the solving parts stands for."""
    long = {sign: eva for eva, sign in SIGNS}
    signs = sorted({g for layout in LAYOUTS for x in manuscript_unit(layout).solving for w in x.words for g in w})

    def name(g: str) -> str:
        if g == "?":
            return "a sign that nobody could read"
        return long.get(g) or (f"rare sign number {ord(g) - PRIVATE}" if ord(g) >= PRIVATE else g)
    return [(g, name(g)) for g in signs]


def picture_rows() -> list[tuple[str, str]]:
    """File name and pages of each photo whose every page, sure or possible, belongs to the solving parts."""
    rows, mine = images.read_rows(ROOT / "data" / "image_pages.csv"), solving_pages()
    fine = images.open_images(rows, mine)
    return [(f"{r.image}.jpg", r.pages or f"one or more of: {r.candidates}") for r in rows if r.image in fine]


def _tsv(header: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    return "".join("\t".join(r) + "\n" for r in [header, *rows])


def fill(folder: Path, pictures: Path | None, raw: Path | None) -> None:
    """Everything but the Python environment. Without "pictures" or "raw" these parts stay out (for tests)."""
    folder.mkdir(parents=True)
    for name in ARENA:
        (folder / "arena" / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "arena" / name, folder / "arena" / name)
    shutil.copyfile(OWN / "units.py", folder / "arena" / "core" / "units.py")
    for name in ("README.md", "kit.py", "keyjson.py"):
        shutil.copyfile(OWN / name, folder / name)
    for layout in LAYOUTS:
        write_text(folder / "texts" / f"{layout}.tsv",
                   _tsv(("locus", "kind", "sheet", "page", "words"), text_rows(layout)))
    write_text(folder / "texts" / "glyphs.tsv", _tsv(("sign", "eva"), glyph_rows()))
    for language in LANGUAGES:
        to = folder / "data" / "corpora" / language
        to.mkdir(parents=True)
        for name in LANGUAGE_FILES:
            shutil.copyfile(FOLDER / language / name, to / name)
        if raw:
            config = json.loads((FOLDER / language / "config.json").read_text(encoding="utf-8"))
            works = read_works(config, raw)["model"]
            write_text(to / "model_words.txt", "".join(" ".join(words) + "\n" for words in works.values()))
    shown = picture_rows()
    write_text(folder / "images" / "pages.csv", csv_text(("image", "pages"), shown))
    for image, _ in shown if pictures else []:
        assert pictures is not None
        shutil.copyfile(pictures / image, folder / "images" / image)
    write_text(folder / "logs" / "log.md", "# Log\n")
    (folder / "submission").mkdir()


def add_python(folder: Path) -> None:
    """An environment of its own, so that no program has to leave the folder. Packages are copied, not linked."""
    env = folder / ".venv"
    subprocess.run(["uv", "venv", "--python", PYTHON, "--no-project", str(env)], check=True, cwd=folder)
    subprocess.run(["uv", "pip", "install", "--python", str(env / "Scripts" / "python.exe"), "--link-mode", "copy",
                    *PACKAGES], check=True, cwd=folder)
    shutil.copyfile(OWN / "sitecustomize.py", env / "Lib" / "site-packages" / "sitecustomize.py")


def shipped(folder: Path) -> Iterator[Path]:
    """The files that this module put in, without the environment and without what programs leave behind."""
    for path in sorted(folder.rglob("*")):
        parts = path.relative_to(folder).parts
        left = parts[0] == ".venv" or "__pycache__" in parts or parts[:2] == ("logs", "files-opened")
        if path.is_file() and not left:
            yield path


def hashes(folder: Path) -> dict[str, str]:
    return {p.relative_to(folder).as_posix(): sha256(p) for p in shipped(folder)}


def by_name(folders: Sequence[Path]) -> dict[str, Path]:
    """The attempts by the name of their folder. Windows takes "Astra" and "astra" for one name, so we do too."""
    names = [x.name.lower() for x in folders]
    if twice := sorted({x for x in names if names.count(x) > 1}):
        raise SystemExit(f"two attempts have the same name, and the name is all that tells them apart: {twice}")
    return {x.name: x for x in folders}


def main(args: Sequence[str]) -> None:
    from routes.h.check import leaks
    ask = argparse.ArgumentParser(prog="python -m routes.h build")
    ask.add_argument("targets", nargs="+", type=Path)
    ask.add_argument("--images", type=Path, required=True)
    ask.add_argument("--raw", type=Path, required=True)
    ask.add_argument("--results", type=Path, default=ROOT / "results" / "h")
    given = ask.parse_args(args)
    if (given.results / "kit.json").exists():
        raise SystemExit(f"{given.results} has its folders already. Give another --results")
    by_name([x.resolve() for x in given.targets])
    found = []
    for folder in given.targets:
        fill(folder, given.images, given.raw)
        add_python(folder)
        if bad := leaks(folder):
            raise SystemExit("\n".join(bad))
        found.append(hashes(folder))
    if any(x != found[0] for x in found):
        raise SystemExit("the folders are not equal")
    tree = hashlib.sha256(json.dumps(found[0], sort_keys=True).encode()).hexdigest()
    about = {"folders": [x.resolve().as_posix() for x in given.targets], "tree_sha256": tree,
             "sitecustomize_sha256": sha256(OWN / "sitecustomize.py"), "files": found[0]}
    write_text(given.results / "kit.json", json.dumps(about, indent=1) + "\n")
    print(f"{len(found)} equal folders, {len(found[0])} files each, tree {tree}")

