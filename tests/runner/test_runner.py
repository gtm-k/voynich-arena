"""Whole runs on made-up texts, in a git repository made for the test."""
from __future__ import annotations

import json
import shutil
import subprocess
import threading
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from arena import runner
from arena.judge import records
from tests.judge import fakes
from tests.runner.test_cell import RAW

FAKES = "tests.judge.fakes"
SIMPLE = "from routes.base.simple import solve\n__all__ = ['solve']\n"
# gives an empty key at once, and prints something that nobody may see in a final run
FAST = '''
import sys
def solve(lines, model, seed, settings):
    print("SCORE of this text: 123", flush=True)
    print("SCORE of this text: 456", file=sys.stderr, flush=True)
    return {"schema_version": 2, "space_mode": "hard", "language": model.name, "units": []}
'''
SLOW = "import time\ndef solve(lines, model, seed, settings):\n    time.sleep(600)\n"
CRASH = "def solve(lines, model, seed, settings):\n    raise RuntimeError('no key today')\n"


TICK = 0.016      # seconds; the monotonic clock can move on Windows in steps of this size (seen with Python 3.11)
WAIT = "import time\ndef solve(lines, model, seed, settings):\n    time.sleep(1.5)\n    return None\n"


def official(report: dict[str, Any]) -> dict[str, Any]:
    """The part of a report under the official rule, which has to come first."""
    part: dict[str, Any] = report["rules"][0]
    assert part["standing"] == "official" and report["status"] == part["status"]
    return part


def stored(folder: Path, kind: str, group: str, number: int = 0) -> str:
    """The file of a run, found by its role. The name of the file does not show it."""
    jobs = records.jobs_of(records.read(folder / "run.json"))
    return f"{kind}/{next(j.id for j in jobs if (j.group, j.number) == (group, number))}.json"


def only_folder(root: Path) -> Path:
    return next(p for p in (root / "results" / "test").iterdir() if p.is_dir())


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True).stdout


def set_up(root: Path, monkeypatch: pytest.MonkeyPatch, solver: str, **cell: Any) -> Path:
    """A repository with a committed cell and solver. Each has its own module name, since Python keeps modules."""
    if not subprocess.run(["git", "config", "user.email"], capture_output=True).stdout.strip():
        pytest.skip("git has no identity on this computer")
    root.mkdir(parents=True)
    name = f"made_solver_{abs(hash(str(root)))}"
    (root / f"{name}.py").write_text(solver, encoding="utf-8")
    (root / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
    (root / "cell.json").write_text(json.dumps({**RAW, "solver": name, "threads": 8, **cell}), encoding="utf-8")
    monkeypatch.syspath_prepend(str(root))
    git(root, "init", "-q")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "test")
    return root / "cell.json"


def few(monkeypatch: pytest.MonkeyPatch, n: int = 4) -> None:
    """Only the manuscript runs, then controls, then negatives, up to n."""
    every = records.final_jobs

    def some(cell: Any, salt: str) -> Any:
        jobs = sorted(every(cell, salt), key=lambda j: (j.group != "manuscript", j.group != "control", j.number))
        return jobs[:n]
    monkeypatch.setattr(records, "final_jobs", some)


def log_of(root: Path) -> list[dict[str, Any]]:
    return [json.loads(x) for x in (root / "results/test/final_runs.jsonl").read_text(encoding="utf-8").splitlines()]


def ended(folder: Path) -> bool:
    return records.finished(folder, records.read(folder / "run.json"))


def test_tune(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cell = set_up(tmp_path / "r", monkeypatch, SIMPLE)
    folder, report = runner.tune(cell, tmp_path / "r", 2, 1, 5, FAKES, lambda _: None)
    groups, text = official(report)["groups"], runner.render(report)
    assert (groups["control"]["valid"], groups["control"]["hits"]) == (2, 2)
    assert groups["true_key"]["hits"] == 2
    assert "manuscript" not in text and "tuning, no status" in text
    assert report["solver_seconds"]["runs"] == 6 and 0 < report["solver_seconds"]["median"]
    assert f"longest {report['solver_seconds']['longest']:.1f} s" in text
    assert runner.recheck(folder)[1] == []
    assert not (tmp_path / "r/results/test/final_runs.jsonl").exists()


def test_a_whole_final_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]) -> None:
    root, said = tmp_path / "r", []
    cell = set_up(root, monkeypatch, SIMPLE)
    folder, report = runner.final(cell, root, FAKES, said.append)
    part = official(report)
    assert part["status"] == "not detected", report
    assert part["groups"]["control"]["hits"] == 20
    assert all(c["valid"] == c["required"] for c in part["groups"].values())
    assert runner.render(report).startswith("=== Rule 2.2 (official) ===")
    assert log_of(root)[-1]["status_rule"] == report["status_rule"] == "2.2"
    assert "Solver time of 102 runs: median " in runner.render(report)
    assert len(said) == 102 and said[-1].startswith("102 of 102 runs ended")
    assert capfd.readouterr() == ("", "")
    run = records.read(folder / "run.json")
    assert run["commit"] == git(root, "rev-parse", "HEAD").strip() and len(run["salt"]) == 32
    assert [x["event"] for x in log_of(root)] == ["started", "complete", "finished"]
    assert log_of(root)[0]["salt"] == run["salt"]

    assert {p.stem for p in (folder / "inputs").iterdir()} == {f"r{i:03d}" for i in range(102)}
    one = records.read(folder / stored(folder, "runs", "control", 3))
    assert {"keys", "output_sha256", "solving_sha256", "seconds_by_language", "seconds"} <= set(one)
    assert runner.recheck(folder) == (json.loads(json.dumps(report)), [])


def test_recheck_finds_every_change(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "r"
    few(monkeypatch, 3)
    cell = set_up(root, monkeypatch, SIMPLE)
    folder, report = runner.final(cell, root, FAKES, lambda _: None)
    assert runner.recheck(folder) == (json.loads(json.dumps(report)), [])
    number = next(j.number for j in records.jobs_of(records.read(folder / "run.json")) if j.group == "control")
    key, given = (stored(folder, kind, "control", number) for kind in ("runs", "inputs"))

    def changed(name: str, edit: Any) -> list[str]:
        """Change one stored file in a copy of the results and look at the recheck."""
        copy = tmp_path / "copy"
        shutil.rmtree(copy, ignore_errors=True)
        shutil.copytree(root / "results", copy)
        at = copy / "test" / folder.name / name
        value = records.read(at)
        edit(value)
        at.write_text(json.dumps(value), encoding="utf-8")
        return runner.recheck(copy / "test" / folder.name)[1]

    assert any("/status" in x for x in changed("status.json", lambda v: v.update(status="candidate")))
    for name, edit in [
        (key, lambda v: v["keys"]["tala"]["units"].pop()), (key, lambda v: v.pop("input_sha256")),
        (key, lambda v: v.pop("solver_seed")), (given, lambda v: v["judged"].pop()),
        (given, lambda v: v["plain"].pop()), (given, lambda v: v["key"]["units"].pop()),
        (given, lambda v: v.update(group="twin")), (given, lambda v: v.update(seed=5)),
    ]:
        assert "/rules/2.2/groups/control/unaudited: stored 0, computed 1" in changed(name, edit)

    def both(edit: Any) -> list[str]:
        """Change an input and its hash together: only the text made again from the seed shows it."""
        before, value = (folder / given).read_bytes(), records.read(folder / given)
        edit(value)
        (folder / given).write_text(json.dumps(value), encoding="utf-8")
        try:
            return changed(key, lambda v: v.update(input_sha256=records.digest(value)))
        finally:
            (folder / given).write_bytes(before)

    assert any("the input made from the seed" in x for x in both(lambda v: v["plain"].pop()))
    cut = changed(key, lambda v: v.update(solving_sha256="cut"))
    assert any("the solving part made from the seed" in x for x in cut)
    for field, edit in [("salt", lambda v: v.update(salt="0" * 32)), ("commit", lambda v: v.update(commit="0" * 40)),
                        ("cell_sha256", lambda v: v["cell"].update(error=0.5))]:
        assert any(x.startswith(f"{field}: ") for x in changed("run.json", edit))


def test_manuscript_results_are_shown_only_after_the_run_is_complete(tmp_path: Path,
                                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    """All run files are there, but the line "complete" is not."""
    root = tmp_path / "r"
    few(monkeypatch, 2)
    folder, report = runner.final(set_up(root, monkeypatch, FAST), root, FAKES, lambda _: None)
    assert set(official(report)["manuscript"]) == {"A", "B"}
    log = root / "results/test/final_runs.jsonl"
    log.write_text(log.read_text(encoding="utf-8").splitlines()[0] + "\n", encoding="utf-8")
    (folder / "status.json").unlink()
    early, found = runner.recheck(folder)
    assert ended(folder) and not records.complete(folder)
    assert official(early)["manuscript"] == {} and early["status"] == "incomplete" and "not finished" in found[0]
    log.write_text("", encoding="utf-8")
    assert any("has 0 started lines" in x for x in runner.recheck(folder)[1])


def test_a_call_that_ends_while_the_runner_reads_the_clock_is_counted_once(monkeypatch: pytest.MonkeyPatch) -> None:
    now, cells, over = [100.0], [0.0] * runner._Clock.size(2), threading.Event()
    monkeypatch.setattr(runner, "time", SimpleNamespace(monotonic=lambda: now[0]))
    started = threading.Event()
    worker = threading.Thread(target=lambda: runner._Clock(cells).call(lambda: (started.set(), over.wait())))
    worker.start()
    started.wait()
    now[0] += 6

    class Sly:
        """The worker ends its call right after the first value has been read."""
        def __len__(self) -> int:
            return len(cells)

        def __getitem__(self, i: int) -> float:
            value = cells[i]
            over.set()
            worker.join()
            return value
    assert runner._Clock(Sly()).spent() == pytest.approx(6)
    assert runner._Clock(cells).spent() == pytest.approx(6)
    runner._Clock(cells).call(lambda: now.__setitem__(0, now[0] + 3))
    assert runner._Clock(cells).spent() == pytest.approx(9)


def test_the_whole_time_is_stored(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    few(monkeypatch, 1)
    cell = set_up(tmp_path / "r", monkeypatch, WAIT.replace("1.5", "0.1"))
    folder, _ = runner.final(cell, tmp_path / "r", FAKES, lambda _: None)
    seconds = records.read(folder / stored(folder, "runs", "manuscript"))["seconds"]
    assert 0.2 - 2 * TICK <= seconds < 5 and seconds != round(seconds, 3)


@pytest.mark.parametrize("moment", ["while the queue runs", "while the judge works"])
def test_a_cell_that_changes_before_the_status_is_written(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                          moment: str) -> None:
    root = tmp_path / "r"
    few(monkeypatch, 2)
    cell, real = set_up(root, monkeypatch, FAST), records.judge_folder

    def change(*_: Any) -> None:
        at = only_folder(root) / "run.json"
        run = records.read(at)
        run["cell"]["languages"] = ["mira", "tala"]
        at.write_text(json.dumps(run), encoding="utf-8")

    def judge_late(*args: Any, **kwargs: Any) -> dict[str, Any]:
        report = real(*args, **kwargs)
        change()
        return report
    if moment == "while the judge works":
        monkeypatch.setattr(records, "judge_folder", judge_late)
    with pytest.raises(RuntimeError, match="run.json"):
        runner.final(cell, root, FAKES, change if moment == "while the queue runs" else lambda _: None)
    folder = only_folder(root)
    assert not (folder / "status.json").exists()
    assert "finished" not in [x["event"] for x in log_of(root)]


def test_recheck_compares_the_finished_line_and_names_a_status_that_was_not_stored(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "r"
    few(monkeypatch, 2)
    folder, report = runner.final(set_up(root, monkeypatch, FAST), root, FAKES, lambda _: None)
    log = root / "results/test/final_runs.jsonl"
    rows = log_of(root)
    for change in ({"status": "candidate"}, {"by_rule": {"2.1": report["status"], "2.2": "candidate"}}):
        bad = [x | change if x["event"] == "finished" else x for x in rows]
        log.write_text("".join(json.dumps(x) + "\n" for x in bad), "utf-8")
        assert any("finished" in x and "candidate" in x for x in runner.recheck(folder)[1])
    log.write_text("".join(json.dumps(x) + "\n" for x in rows if x["event"] != "finished"), "utf-8")
    assert any("finished" in x for x in runner.recheck(folder)[1])

    runner.resume(folder, root, lambda _: None)                              # stopped before "finished"
    assert runner.recheck(folder)[1] == []

    rows = [x for x in log_of(root) if x["event"] != "finished"]
    log.write_text("".join(json.dumps(x) + "\n" for x in rows), "utf-8")
    (folder / "status.json").unlink()                                       # stopped after "complete"
    again, found = runner.recheck(folder)
    assert set(official(again)["manuscript"]) == {"A", "B"}
    assert found[0] == "the run is complete, but its status was not stored; use --resume"
    runner.resume(folder, root, lambda _: None)
    assert runner.recheck(folder)[1] == []
    assert [x["event"] for x in log_of(root)].count("finished") == 1


def test_a_worker_that_gives_a_key_and_does_not_end_is_a_time_out(tmp_path: Path,
                                                                  monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner, "EXIT_LIMIT_S", 1)
    few(monkeypatch, 1)
    stays = FAST.replace("import sys\n", "import sys, threading, time\n").replace(
        "    return {", "    threading.Thread(target=time.sleep, args=(600,)).start()\n    return {")
    folder, report = runner.final(set_up(tmp_path / "r", monkeypatch, stays), tmp_path / "r", FAKES, lambda _: None)
    got = records.read(folder / stored(folder, "runs", "manuscript"))
    assert got["outcome"] == "time-out" and "keys" not in got
    assert official(report)["manuscript"]["A"]["outcome"] == "missing"
    assert not (folder / "pending").exists()


def test_a_result_of_changed_code_is_thrown_away_and_made_again(tmp_path: Path,
                                                                monkeypatch: pytest.MonkeyPatch) -> None:
    """The code changes while the solver works, and the solver still returns a key."""
    root, flag = tmp_path / "r", tmp_path / "flag"
    flag.write_text("x", encoding="utf-8")
    few(monkeypatch, 1)
    names = f"import os, sys\nFLAG, CODE = {str(flag)!r}, {str(root / 'helper.py')!r}\n"
    sly = FAST.replace("import sys\n", names).replace(
        "    return {", "    if os.path.exists(FLAG):\n        open(CODE, 'w').write('changed')\n    return {")
    cell = set_up(root, monkeypatch, sly)
    with pytest.raises(RuntimeError, match="not the code of commit"):
        runner.final(cell, root, FAKES, lambda _: None)
    folder = only_folder(root)
    assert not list(folder.glob("runs/*")) and not list(folder.glob("inputs/*")) and not (folder / "pending").exists()
    (root / "helper.py").unlink()
    flag.unlink()
    assert official(runner.resume(folder, root, lambda _: None)[0][1])["manuscript"]["A"]["outcome"] == "valid"


def test_resume_refuses_a_changed_cell(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "r"
    few(monkeypatch, 3)

    def stop(_: str) -> None:
        raise KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):
        runner.final(set_up(root, monkeypatch, FAST, threads=1), root, FAKES, stop)
    folder = only_folder(root)
    good = records.read(folder / "run.json")
    changed = {**good["cell"], "settings": {"restarts": 1}}
    for bad, why in (({"cell": changed}, "committed cell"), ({"salt": "0" * 32}, "log of final runs"),
                     ({"cell": changed, "cell_sha256": records.digest(changed)}, "committed cell")):
        (folder / "run.json").write_text(json.dumps({**good, **bad}), encoding="utf-8")
        with pytest.raises(RuntimeError, match=why):
            runner.resume(folder, root, lambda _: None)


def test_a_cell_and_a_solver_under_results_are_guarded_too(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "r"
    set_up(root, monkeypatch, FAST)
    place = root / "results" / "mine"
    place.mkdir(parents=True)
    (place / "deep_solver.py").write_text(FAST, encoding="utf-8")
    raw = {**json.loads((root / "cell.json").read_text(encoding="utf-8")), "solver": "deep_solver"}
    (place / "cell.json").write_text(json.dumps(raw), encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "deep")
    monkeypatch.syspath_prepend(str(place))
    run = {"commit": git(root, "rev-parse", "HEAD").strip(), "cell": raw, "cell_path": "results/mine/cell.json"}
    check = runner._guard(root, run)
    check()
    for name in ("deep_solver.py", "cell.json", "new_helper.py"):
        at = place / name
        before = at.read_bytes() if at.exists() else None
        at.write_text("changed", encoding="utf-8")
        with pytest.raises(RuntimeError, match="not the code of commit"):
            check()
        at.unlink() if before is None else at.write_bytes(before)
    check()


def set_up_pair(root: Path, monkeypatch: pytest.MonkeyPatch, **cell: Any) -> list[Path]:
    first = set_up(root, monkeypatch, FAST, **cell)
    raw = json.loads(first.read_text(encoding="utf-8"))
    second = root / "cell2.json"
    second.write_text(json.dumps({**raw, "name": "u", "settings": {"space_mode": "free"}}), encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "second")
    return [first, second]


def test_a_cell_of_a_pair_is_not_judged_before_its_partner_has_ended(tmp_path: Path,
                                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    root, said = tmp_path / "r", []
    few(monkeypatch, 2)
    cells = set_up_pair(root, monkeypatch, threads=1)

    def stop(_: str) -> None:
        raise KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):
        runner.finals(cells, root, FAKES, stop)
    started = {x["cell"]: root / "results/test" / x["run"] for x in log_of(root)}
    a, b = started["t"], started["u"]
    [(folder, report)] = runner.resume(a, root, said.append)
    assert folder == a and ended(a) and not records.complete(a)
    assert official(report)["manuscript"] == {} and not (a / "status.json").exists()
    assert official(runner.recheck(a)[0])["manuscript"] == {}
    assert said[-1].startswith(f"waiting for {b.name}")

    both = dict(runner.resume(b, root, said.append))
    assert set(both) == {a, b}
    for folder in (a, b):
        assert set(official(both[folder])["manuscript"]) == {"A", "B"}
        assert runner.recheck(folder)[1] == []
    assert [(x["event"], x["run"]) for x in log_of(root)[-4:]] == [
        ("complete", b.name), ("finished", b.name), ("complete", a.name), ("finished", a.name)]


def name_strange_sources(root: Path, folder: Path) -> Path:
    """The run folder names a module that leaves a mark when it is imported. Returns the place of the mark."""
    mark = root.parent / "was-imported"
    (root.parent / "strange_sources.py").write_text(f"open({str(mark)!r}, 'w').close()\n", encoding="utf-8")
    run = records.read(folder / "run.json")
    (folder / "run.json").write_text(json.dumps(run | {"sources": "strange_sources"}), encoding="utf-8")
    return mark


def test_no_command_imports_the_module_that_a_run_folder_names(tmp_path: Path,
                                                               monkeypatch: pytest.MonkeyPatch) -> None:
    """recheck and --resume, also for the partner of a pair. A run folder can come from a stranger."""
    root = tmp_path / "r"
    few(monkeypatch, 2)
    cells = set_up_pair(root, monkeypatch, threads=1)
    monkeypatch.syspath_prepend(str(tmp_path))

    def stop(_: str) -> None:
        raise KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):
        runner.finals(cells, root, FAKES, stop)
    started = {x["cell"]: root / "results/test" / x["run"] for x in log_of(root)}
    a, b = started["t"], started["u"]
    good = (a / "run.json").read_text(encoding="utf-8")
    mark = name_strange_sources(root, a)
    for command in (lambda: runner.resume(a, root, lambda _: None), lambda: runner.recheck(a)):
        with pytest.raises(RuntimeError, match="strange_sources"):
            command()
        assert not mark.exists()
    (a / "run.json").write_text(good, encoding="utf-8")
    runner.resume(a, root, lambda _: None)
    name_strange_sources(root, a)
    with pytest.raises(RuntimeError, match="strange_sources"):      # b goes on, and a is its partner
        runner.resume(b, root, lambda _: None)
    assert not mark.exists() and not (a / "status.json").exists()


def test_every_stored_run_names_known_sources(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.undo()                                  # the names of the runner itself, not the one for tests
    folders = list((Path(__file__).resolve().parents[2] / "results").glob("*/*/run.json"))
    names = {str(records.read(p)["sources"]) for p in folders}
    assert "arena.runner" in names and len(folders) > 22
    for name in names:
        assert runner._sources(name).load


def test_strange_sources_start_no_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "r"
    cell = set_up(root, monkeypatch, FAST)
    for start in (lambda: runner.final(cell, root, "strange"), lambda: runner.tune(cell, root, 1, 1, 1, "strange")):
        with pytest.raises(RuntimeError, match="strange"):
            start()
    assert not (root / "results").exists()


def test_the_sources_have_to_lie_in_the_code_of_the_repository(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner, "KNOWN_SOURCES", ("json", "no.such.module", "arena.runner"))
    monkeypatch.setattr(runner, "SOURCE_PLACES", ("arena", "routes"))
    assert runner._sources("arena.runner") is runner
    for name in ("json", "no.such.module", "os", None, ["arena.runner"]):
        with pytest.raises(RuntimeError, match="sources"):
            runner._sources(name)


def test_a_pair_of_cells_gets_the_same_inputs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "r"
    few(monkeypatch, 4)
    first, second = set_up_pair(root, monkeypatch)
    (a, _), (b, _) = runner.finals([first, second], root, FAKES, lambda _: None)
    assert a != b
    for i in range(102):
        one, two = (records.record_of(x / "runs" / f"r{i:03d}.json") for x in (a, b))
        assert [one.get(k) for k in ("input_sha256", "solving_sha256", "signs", "solver_seed")] == \
            [two.get(k) for k in ("input_sha256", "solving_sha256", "signs", "solver_seed")]
    assert len(list((a / "runs").iterdir())) == 4
    log = log_of(root)
    assert [(x["event"], x["run"]) for x in log[:2]] == [("started", a.name), ("started", b.name)]
    assert log[0]["pair"] == [b.name] and log[1]["pair"] == [a.name] and log[0]["salt"] == log[1]["salt"]
    assert [records.start_number(x) for x in (a, b)] == [1, 2]
    assert runner.recheck(b)[1] == []


def test_the_printed_text_of_a_solver_is_thrown_away(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                     capfd: pytest.CaptureFixture[str]) -> None:
    few(monkeypatch)
    cell = set_up(tmp_path / "r", monkeypatch, FAST)
    folder, _ = runner.final(cell, tmp_path / "r", FAKES)
    out, err = capfd.readouterr()
    assert "SCORE" not in out + err
    assert all(x.split(",")[0].endswith("runs ended") for x in out.splitlines())
    for path in (folder / "runs").iterdir():
        assert not {"d", "f", "over", "margin", "verdict"} & set(records.read(path))


def test_the_solver_gets_no_original_sign_or_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    spy = '''
def solve(lines, model, seed, settings):
    signs = sorted({g for x in lines for w in x.words for g in w})
    assert signs == list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:len(signs)]), signs
    assert {(x.sheet, x.page) for x in lines} == {("s1", "p1")}
    units = [{"glyphs": g, "out": "a", "cost": 1, "pos": "any"} for g in signs]
    return {"schema_version": 2, "space_mode": "hard", "language": model.name, "units": units}
'''
    cell = set_up(tmp_path / "r", monkeypatch, spy)
    folder, report = runner.tune(cell, tmp_path / "r", 1, 1, 1, FAKES, lambda _: None)
    assert all(c["valid"] == 1 for c in official(report)["groups"].values()), report
    got = records.read(folder / stored(folder, "runs", "control"))
    glyphs = [u["glyphs"] for u in got["keys"]["tala"]["units"]]
    assert glyphs == list(got["signs"].values()) and glyphs != sorted(glyphs)


def test_a_stopped_run_goes_on_with_the_same_salt(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "r"
    few(monkeypatch, 6)
    cell = set_up(root, monkeypatch, FAST, threads=1)

    def stop(text: str) -> None:
        if text.startswith("3 of"):
            raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        runner.final(cell, root, FAKES, stop)
    folder = only_folder(root)
    assert [x["event"] for x in log_of(root)] == ["started"]
    report, found = runner.recheck(folder)
    assert report["status"] == "incomplete" and official(report)["manuscript"] == {}
    assert "not finished" in found[0]
    before = {p.name: p.read_bytes() for p in (folder / "runs").iterdir()}
    salt = records.read(folder / "run.json")["salt"]
    assert len(before) == 3

    (root / "new.py").write_text("x = 1\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="not the code of commit"):
        runner.resume(folder, root, lambda _: None)
    (root / "new.py").unlink()
    done = runner.resume(folder, root, lambda _: None)[0][1]
    assert set(official(done)["manuscript"]) == {"A", "B"}
    assert records.read(folder / "run.json")["salt"] == salt
    assert len(list((folder / "runs").iterdir())) == 6
    assert all((folder / "runs" / n).read_bytes() == b for n, b in before.items())
    assert [x["event"] for x in log_of(root)] == ["started", "resumed", "resumed", "complete", "finished"]
    with pytest.raises(ValueError, match="recheck"):
        runner.resume(folder, root)


def test_code_that_changes_during_a_run_stops_it(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "r"
    few(monkeypatch, 6)
    cell = set_up(root, monkeypatch, FAST, threads=1)
    with pytest.raises(RuntimeError, match="not the code of commit"):
        runner.final(cell, root, FAKES, lambda _: cell.write_text("{}", encoding="utf-8") and None)


@pytest.mark.parametrize("solver, limit, outcome, why", [
    (SLOW, 1, "time-out", "over the time limit"), (CRASH, 60, "failed", "no key today")])
def test_a_run_without_a_key_is_missing_for_good(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, solver: str,
                                                 limit: float, outcome: str, why: str) -> None:
    few(monkeypatch, 3)
    cell = set_up(tmp_path / "r", monkeypatch, solver, time_limit_s=limit)
    folder, report = runner.final(cell, tmp_path / "r", FAKES, lambda _: None)
    assert report["status"] == "incomplete"
    for i, layout in enumerate("AB"):
        got = official(report)["manuscript"][layout]
        assert (got["outcome"], got["d"]) == ("missing", None) and why in got["why"]
        assert records.read(folder / stored(folder, "runs", "manuscript", i))["outcome"] == outcome
    assert ended(folder)
    with pytest.raises(ValueError, match="recheck"):
        runner.resume(folder, tmp_path / "r")


def test_the_time_limit_counts_the_solver_calls_only(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The solver waits 1.5 s for each of two languages. The start of a process takes longer than what is left."""
    few(monkeypatch, 2)
    cell = set_up(tmp_path / "r", monkeypatch, WAIT, time_limit_s=3.3)
    folder, _ = runner.final(cell, tmp_path / "r", FAKES, lambda _: None)
    for i in (0, 1):
        got = records.read(folder / stored(folder, "runs", "manuscript", i))
        assert got["outcome"] == "done" and 3 - 2 * TICK <= got["seconds"] < 3.3


def test_a_failure_outside_the_solver_runs_again(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The process dies as long as a file is there. No status is stored, and the manuscript is not judged."""
    root, flag = tmp_path / "r", tmp_path / "flag"
    few(monkeypatch, 3)
    flag.write_text("x", encoding="utf-8")
    cell = set_up(root, monkeypatch, f"import os\nif os.path.exists({str(flag)!r}):\n    os._exit(7)\n" + FAST)
    folder, report = runner.final(cell, root, FAKES, lambda _: None)
    assert report["status"] == "incomplete" and official(report)["manuscript"] == {}
    got = records.read(folder / stored(folder, "runs", "manuscript"))
    assert (got["outcome"], got["why"]) == ("outside", "the process ended with code 7")
    assert not (folder / "status.json").exists()
    flag.unlink()
    again = runner.resume(folder, root, lambda _: None)[0][1]
    assert official(again)["manuscript"]["A"]["outcome"] == "valid"
    assert [x["event"] for x in log_of(root)] == ["started", "stopped", "resumed", "complete", "finished"]


def test_nothing_about_an_input_is_written_before_its_solver_returns(tmp_path: Path,
                                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "r"
    look = f'''
from pathlib import Path
def solve(lines, model, seed, settings):
    found = sorted(p.name for p in Path({str(root / "results")!r}).rglob("*.json"))
    assert found == ["run.json"], found
    return {{"schema_version": 2, "space_mode": "hard", "language": model.name, "units": []}}
'''
    few(monkeypatch, 1)
    cell = set_up(root, monkeypatch, look)
    folder, _ = runner.final(cell, root, FAKES, lambda _: None)
    assert records.read(folder / stored(folder, "runs", "manuscript"))["outcome"] == "done"
    assert records.read(folder / stored(folder, "inputs", "manuscript"))["group"] == "manuscript"


def test_a_final_run_needs_committed_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "r"
    cell = set_up(root, monkeypatch, FAST)
    few(monkeypatch, 1)
    (root / "other.txt").write_text("new", encoding="utf-8")
    with pytest.raises(RuntimeError, match="clean git tree"):
        runner.final(cell, root, FAKES)
    (root / "other.txt").unlink()
    with (root / ".gitignore").open("a", encoding="utf-8") as f:
        f.write("cell.json\nhidden.json\n")
    git(root, "commit", "-q", "-a", "-m", "ignore")
    shutil.copy(cell, root / "hidden.json")
    with pytest.raises(RuntimeError, match="committed: hidden.json"):
        runner.final(root / "hidden.json", root, FAKES)
    shutil.copy(cell, tmp_path / "outside.json")
    with pytest.raises(RuntimeError, match="committed: outside.json"):
        runner.final(tmp_path / "outside.json", root, FAKES)
    assert not (root / "results").exists()                                    # no run was started, so none is logged
    (root / "results").mkdir()
    (root / "results" / "old.json").write_text("{}", encoding="utf-8")         # results of other runs are no hindrance
    runner.final(cell, root, FAKES, lambda _: None)
    assert fakes.load("tala").name == "tala"
