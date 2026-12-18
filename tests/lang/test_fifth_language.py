"""A later phase adds languages, some with a short corpus. The tests must hold then too, with the old snapshots."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

from arena.core.files import sha256
from arena.core.units import ROOT
from arena.lang.build import build

NAME = "toyhebrew"
ALPHABET = "אבגדהוזחטיכלמנסעפצקרשת"
WORDS = {"model": 60_000, "calibration": 20_000, "controls": 8_000}


def made_up_corpus(raw: Path) -> dict[str, list[dict[str, str]]]:
    """Text of 400 random words, some much more frequent than others, in a script without upper and lower case."""
    rng = np.random.default_rng(1)
    vocabulary = ["".join(rng.choice(list(ALPHABET), size)) for size in rng.integers(2, 8, size=400)]
    share = 1 / np.arange(1, 401)
    works = {}
    for role, n in WORDS.items():
        path = raw / NAME / role / "clean.txt"
        path.parent.mkdir(parents=True)
        path.write_text(" ".join(rng.choice(vocabulary, n, p=share / share.sum())), encoding="utf-8")
        works[role] = [{"path": f"{NAME}/{role}", "work": role, "sha256": sha256(path)}]
    return works


def test_the_tests_hold_with_a_fifth_language_of_8000_control_words(tmp_path: Path) -> None:
    """Runs, in a copy of the project, the tests of the fifth language and those that name all languages."""
    copy = tmp_path / "project"
    for part in ("arena", "tests", "data/open/text", "data/corpora", "results/p2"):
        shutil.copytree(ROOT / part, copy / part, ignore=shutil.ignore_patterns("raw", "__pycache__"))
    for part in ("pyproject.toml", "data/sheets.csv"):
        shutil.copyfile(ROOT / part, copy / part)
    folder = copy / "data/corpora" / NAME
    folder.mkdir()
    config = {"name": NAME, "alphabet": ALPHABET, "marks": [], "letters": [], "works": made_up_corpus(tmp_path / "raw")}
    (folder / "config.json").write_text(json.dumps(config), encoding="utf-8")
    assert build(folder, tmp_path / "raw")["words_by_role"]["controls"] == {"controls": 8000}
    chosen = f"{NAME} or committed or phase_2 or rank_separates"
    command = [sys.executable, "-m", "pytest", "-q", "-k", chosen, "tests/lang", "tests/controls"]
    done = subprocess.run(command, cwd=copy, capture_output=True, encoding="utf-8", errors="replace")
    assert done.returncode == 0, done.stdout[-6000:]
    assert NAME not in json.loads((copy / "results/p2/overlap.json").read_text(encoding="utf-8"))["windows"]
    passed = int(done.stdout.split(" passed")[0].split()[-1])
    assert passed >= 30         # the fifth language really took part
