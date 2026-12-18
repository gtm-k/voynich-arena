"""The folder of an open attempt: nothing of the judged parts, equal copies, and tools that work."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from arena.core.units import LAYOUTS, count, manuscript_unit
from routes.h import build, check

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture(scope="module")
def folder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    target = tmp_path_factory.mktemp("kit") / "one"
    build.fill(target, None, None)
    return target


@pytest.fixture
def copy(folder: Path, tmp_path: Path) -> Path:
    return Path(shutil.copytree(folder, tmp_path / "copy"))


def judged_line(least: int = 4) -> str:
    return next(" ".join(x.words) for x in manuscript_unit("B").judged if len(x.words) >= least)


def test_no_judged_line_is_in_the_folder(folder: Path) -> None:
    assert check.leaks(folder) == []


def test_the_folder_has_the_four_languages_of_the_route(folder: Path) -> None:
    found = sorted(x.name for x in (folder / "data" / "corpora").iterdir())
    assert found == ["german", "italian", "latin", "latin_abbr"]


def test_the_solving_parts_are_whole(folder: Path) -> None:
    for layout in LAYOUTS:
        rows = (folder / "texts" / f"{layout}.tsv").read_text(encoding="utf-8").splitlines()[1:]
        assert [r.split("\t")[-1] for r in rows] == [" ".join(x.words) for x in manuscript_unit(layout).solving]


@pytest.mark.parametrize("name", ["README.md", "texts/A.tsv", "arena/types.py", "submission/extra.json"])
def test_a_planted_judged_line_is_found(copy: Path, name: str) -> None:
    with (copy / name).open("a", encoding="utf-8") as f:
        f.write(json.dumps([judged_line()], ensure_ascii=False) + "\n")
    assert any("judged part" in x for x in check.leaks(copy))


def test_a_planted_short_line_and_a_raw_line_are_found(copy: Path) -> None:
    solving = {" ".join(x.words) for u in LAYOUTS for x in manuscript_unit(u).solving}
    short = next(" ".join(x.words) for x in manuscript_unit("A").judged
                 if len(x.words) == 1 and x.words[0] not in solving)
    with (copy / "texts" / "B.tsv").open("a", encoding="utf-8") as f:
        f.write(f"x\tL0\tx\tx\t{short}\n")
    assert any("is a judged line" in x for x in check.leaks(copy))
    page = manuscript_unit("A").judged[0].page
    raw = next(x for x in (ROOT / "data/open/text/IT2a-n.txt").read_text(encoding="utf-8").splitlines()
               if x.startswith(f"<{page}.") and x.count(".") > 5)
    (copy / "texts" / "B.tsv").write_text(raw.split(">", 1)[1], encoding="utf-8")
    assert any("judged part" in x for x in check.leaks(copy))


def test_planted_names_are_found(copy: Path) -> None:
    page = manuscript_unit("A").judged[0].page
    project = "/".join(("C:", "Users", "x", "Documents", "manuscript", "README.md"))
    (copy / "logs" / "log.md").write_text(f"see {page}\nsee {project}\n")
    found = check.leaks(copy)
    assert any("names a page" in x for x in found) and any("names a place" in x for x in found)
    (copy / "images" / f"020_{page[1:]}.jpg").write_bytes(b"")
    assert any(x.startswith("images/") for x in check.leaks(copy))


def test_every_photo_shows_pages_of_the_solving_parts_only() -> None:
    mine, judged = build.solving_pages(), {x.page for u in LAYOUTS for x in manuscript_unit(u).judged}
    shown = [p for _, pages in build.picture_rows() for p in pages.removeprefix("one or more of: ").split()]
    assert shown and set(shown) <= mine and not set(shown) & judged


def run(folder: Path, code: str) -> str:
    done = subprocess.run([sys.executable, "-c", code], cwd=folder, capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    return done.stdout


def test_the_tools_use_the_copy_and_read_a_control_with_its_key(folder: Path) -> None:
    out = run(folder, "import arena, json, kit, pathlib\n"
                      "assert pathlib.Path(arena.__file__).resolve().is_relative_to(pathlib.Path.cwd().resolve())\n"
                      "c = kit.control('verbose_free', 'italian', 'B', 0.0, 3)\n"
                      "assert kit.check_key(c.key) == []\n"
                      "words = sum(len(x.words) for x in c.unit.solving)\n"
                      "print(json.dumps([kit.judge(c, {'italian': c.key}), words]))")
    report, words = json.loads(out)
    assert words == count(manuscript_unit("B").solving)
    assert list(report) == ["rule 2.2", "rule 2.1"]
    assert all(r["read"] and r["edit distance share"] == 0 for r in report.values())


def test_negatives_of_the_kit(folder: Path) -> None:
    run(folder, "import kit\n"
                "for f in kit.NEGATIVES:\n"
                "    n = kit.negative(f, 'simple', 'latin', 'A', 0.0, 1)\n"
                "    assert sum(len(x.words) for x in n.unit.judged) >= 1500, f\n"
                "s = kit.negative('scrambled', 'simple', 'latin', 'A', 0.0, 1).unit\n"
                "assert not {x.sheet for x in s.solving} & {x.sheet for x in s.judged}\n")


def test_the_kit_judges_no_text_of_the_manuscript(folder: Path) -> None:
    run(folder, "import kit\n"
                "try:\n    kit.judge(kit.text('A'), {})\nexcept TypeError:\n    pass\nelse:\n    raise SystemExit(1)")


def test_the_file_list_names_what_a_program_opens_and_starts(tmp_path: Path) -> None:
    (tmp_path / "data.txt").write_text("x")
    start = (f"import os, subprocess, sys; sys.prefix = {str(tmp_path / '.venv')!r}\n"
             f"exec(open({str(build.OWN / 'sitecustomize.py')!r}, encoding='utf-8').read())\n"
             f"open('data.txt').read(); open('data.txt').read()\n"
             f"os.rename('data.txt', 'new.txt')\n"
             f"for _ in range(2): subprocess.run([sys.executable, '-c', 'pass # a mark'], cwd='logs')\n")
    run(tmp_path, start)
    rows = [x.split("\t") for x in
            next((tmp_path / "logs" / "files-opened").iterdir()).read_text(encoding="utf-8").splitlines()]
    old, new = str(tmp_path / "data.txt"), str(tmp_path / "new.txt")
    assert [r[1] for r in rows if r[0] == "open"].count(old) == 1
    renamed = next(r for r in rows if r[0] == "os.rename")
    assert len(renamed) == 5 and renamed[1] == old and renamed[3] == new      # each path as given, then the real one
    started = [r for r in rows if r[0] == "subprocess.Popen"]
    assert len(started) == 2 and all("pass # a mark" in r[2] and r[3] == f"cwd={tmp_path / 'logs'}" for r in started)
    assert not [r for r in rows if r[0] == "error"]


def test_the_check_of_the_kit_reads_json_strictly(folder: Path, tmp_path: Path) -> None:
    good = ('{"schema_version": 2, "space_mode": "hard", "language": "latin", '
            '"units": [{"glyphs": "Q", "out": "a", "cost": 1, "pos": "any"}]}')
    for text, word in ((good, "valid"), (good.replace('"cost": 1', '"cost": 2, "cost": 1'), "appears twice"),
                       (good.replace('"cost": 1', '"cost": 1.0000000000000001'), "6 decimals"), ("{", "not good JSON")):
        (tmp_path / "key.json").write_text(text, encoding="utf-8")
        done = subprocess.run([sys.executable, "kit.py", "check", str(tmp_path / "key.json")], cwd=folder,
                              capture_output=True, text=True)
        assert word in done.stdout and done.returncode == (0 if word == "valid" else 1), done.stderr


def test_the_whole_line_check_covers_texts_only(copy: Path) -> None:
    solving = {" ".join(x.words) for u in LAYOUTS for x in manuscript_unit(u).solving}
    short = next(" ".join(x.words) for x in manuscript_unit("A").judged
                 if len(x.words) == 3 and " ".join(x.words) not in solving)
    with (copy / "README.md").open("a", encoding="utf-8") as f:
        f.write(short + "\n")
    assert check.leaks(copy) == []                           # the documented limit
    with (copy / "texts" / "A.tsv").open("a", encoding="utf-8") as f:
        f.write(f"x\tL0\tx\tx\t{short}\n")
    assert any("is a judged line" in x for x in check.leaks(copy))


def test_the_route_runs_as_a_module() -> None:
    for route, word in (("routes.h", "freeze"), ("routes.f", "prepare")):
        done = subprocess.run([sys.executable, "-m", route], cwd=ROOT, capture_output=True, text=True)
        assert done.returncode == 2 and word in done.stdout
