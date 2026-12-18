"""The two languages that this route adds."""
from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path
from types import ModuleType

import pytest

from arena.lang import FOLDER
from arena.lang.build import check_works
from arena.lang.fold import Folding


def folding(name: str) -> Folding:
    return Folding.from_config(json.loads((FOLDER / name / "config.json").read_text(encoding="utf-8")))


def test_hebrew_folds_to_22_letters_and_keeps_an_abbreviation_whole() -> None:
    f = folding("hebrew")
    assert len(f.alphabet) == 22
    assert f.words('בְּרֵאשִׁית רמב"ם ז״ל, שלום abc') == ["בראשית", "רמבמ", "זל", "שלומ"]


def test_arabic_folds_to_28_letters_without_vowel_signs_or_hamza() -> None:
    f = folding("arabic")
    assert len(f.alphabet) == 28
    assert f.words("أُولى آخر سؤال شيء مدينة ١٢ كتـاب") == ["اولي", "اخر", "سوال", "شي", "مدينه", "كتاب"]


def test_the_roles_are_disjoint() -> None:
    for name in ("hebrew", "arabic"):
        check_works(json.loads((FOLDER / name / "config.json").read_text(encoding="utf-8"))["works"])


def test_git_ignores_every_file_made_from_the_arabic_texts() -> None:
    root = FOLDER.parents[1]
    files = ["data/corpora/arabic/model.npz", "data/corpora/arabic/controls.npz", "data/corpora/arabic/frozen.json",
             "data/corpora/raw/arabic/x/clean.txt", "results/c/x-nomenclator-arabic-5-y/inputs/r000.json",
             "results/c/x-nomenclator-arabic-5-y/runs/r000.json",
             "results/c/x-nomenclator-arabic-5-y/pending/r000.json",
             "results/c/x-nomenclator-arabic-5-y/pending/r000.json.tmp",
             "results/c/tune-x-nomenclator-arabic-5-y/pending/r000.json"]
    done = subprocess.run(["git", "-C", str(root), "check-ignore", *files], capture_output=True, text=True)
    assert done.stdout.split() == files


def cleaner() -> ModuleType:
    spec = importlib.util.spec_from_file_location("clean", FOLDER / "arabic" / "clean.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_cleaner_keeps_the_body_without_its_marks() -> None:
    raw = "#META# title :: كتاب\n#META#Header#End#\n\n# PageV01P002 قال ms012 ابن\n~~سينا 12\n"
    assert cleaner().clean(raw) == "قال ابن\nسينا\n"


def test_the_cleaner_looks_up_a_star_itself_and_refuses_a_pattern_without_a_folder(tmp_path: Path) -> None:
    for name in ("b", "a"):
        (tmp_path / name).mkdir()
    assert cleaner().folders([str(tmp_path / "*")]) == [tmp_path / "a", tmp_path / "b"]
    with pytest.raises(FileNotFoundError, match="no folder"):
        cleaner().folders([str(tmp_path / "x*")])
