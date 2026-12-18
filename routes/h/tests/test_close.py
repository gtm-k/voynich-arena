"""Freeze, audit and score on made submissions. The texts are controls, so no test scores the manuscript."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from arena import lang
from arena.controls import make_control
from arena.judge.attempt import score as attempt_score
from arena.types import Control
from routes.h import build, close, keep

LISTER = "# writes the list\n"
ASKED = Path(close.__file__).with_name("kit") / "README.md"         # any text file can stand for a request
SHIPPED = hashlib.sha256(LISTER.encode()).hexdigest()


@pytest.fixture(scope="module")
def made() -> Control:
    return make_control("simple", "latin", "A", 0.0, 7)


def attempt(base: Path, name: str, keys: list[Any], command: str = "ls texts", opened: str = "") -> tuple[Path, Path]:
    """A folder with a submission, and a made transcript of its session."""
    folder = base / "work" / name
    (folder / "submission").mkdir(parents=True)
    (folder / "logs" / "files-opened").mkdir(parents=True)
    (folder / "logs" / "log.md").write_text("# Log\n")
    (folder / close.LISTER).parent.mkdir(parents=True)
    (folder / close.LISTER).write_bytes(LISTER.encode())
    inside = f"open\t{folder / 'texts' / 'A.tsv'}\n"
    (folder / "logs" / "files-opened" / "1.txt").write_text(inside + opened)
    for n, key in enumerate(keys, 1):
        (folder / "submission" / f"key-{n}.json").write_text(json.dumps(key), encoding="utf-8")
    rows = [{"type": "thread.started"}, {"type": "turn.started"},
            {"type": "item.completed", "item": {"id": "1", "type": "command_execution", "command": command}},
            {"type": "item.completed", "item": {"id": "2", "type": "agent_message", "text": "done"}},
            {"type": "turn.completed"}]
    transcript = base / f"{name}.jsonl"
    transcript.write_text("\n".join(map(json.dumps, rows)))
    return folder, transcript


def test_scores_wait_for_both_and_are_made_once(tmp_path: Path, made: Control) -> None:
    results, texts = tmp_path / "results", {"A": made.unit.judged}
    folder, transcript = attempt(tmp_path, "astra", [made.key, {"language": "latin"}, "x"])
    assert close.freeze("astra", folder, [(transcript, ASKED)], results, SHIPPED)["reasons"] == []
    with pytest.raises(RuntimeError, match="not frozen yet.*fable"):
        close.score(results, texts)
    folder, transcript = attempt(tmp_path, "fable", [])
    close.freeze("fable", folder, [(transcript, ASKED)], results, SHIPPED)
    keys = close.score(results, texts)["astra"]["keys"]
    assert [k["valid"] for k in keys.values()] == [True, False, False]
    assert list(keys["key-1.json"]["texts"]["A"]) == ["2.2", "2.1"] and keys["key-1.json"]["texts"]["A"]["2.1"]["D"]
    with pytest.raises(RuntimeError, match="already"):
        close.score(results, texts)


def test_a_frozen_submission_stays(tmp_path: Path, made: Control) -> None:
    results = tmp_path / "results"
    for name in close.MODELS:
        folder, transcript = attempt(tmp_path, name, [made.key])
        close.freeze(name, folder, [(transcript, ASKED)], results, SHIPPED)
    with pytest.raises(RuntimeError, match="frozen already"):
        close.freeze("astra", tmp_path / "work" / "astra", [(tmp_path / "astra.jsonl", ASKED)], results, SHIPPED)
    (results / "astra" / "submission" / "key-1.json").write_text("{}")
    with pytest.raises(RuntimeError, match="changed after the freeze"):
        close.score(results, {"A": made.unit.judged})


def both(tmp_path: Path, keys: list[Any], **fault: str) -> Path:
    """Astra's attempt with these keys, and an empty one of Fable, both frozen."""
    results = tmp_path / "results"
    for name, given, how in (("astra", keys, fault), ("fable", [], {})):
        folder, transcript = attempt(tmp_path, name, given, **how)
        close.freeze(name, folder, [(transcript, ASKED)], results, SHIPPED)
    return results


def answer(results: Path, real: bool | None, second: bool | None = False, why: str = "looked at it") -> None:
    at = results / "flagged-astra.json"
    rows = json.loads(at.read_text(encoding="utf-8"))
    at.write_text(json.dumps([{**x, "real_read": real, "second_real_read": second, "why": why} for x in rows]))


FAULTS = [{"command": "cat C:/elsewhere/judged.txt"}, {"opened": "open\tC:\\elsewhere\\x.txt\n"},
          {"opened": "socket.connect\t('1.2.3.4', 80)\n"}]


@pytest.mark.parametrize("fault", FAULTS)
def test_a_flagged_place_needs_an_answer_before_the_score(tmp_path: Path, made: Control, fault: dict[str, str]) -> None:
    results, texts = both(tmp_path, [made.key], **fault), {"A": made.unit.judged}
    with pytest.raises(RuntimeError, match="no answer"):
        close.score(results, texts)
    for real, second, why in ((False, False, " "), (False, None, "x"), (None, False, "x")):
        answer(results, real, second, why)
        with pytest.raises(RuntimeError, match="no answer"):
            close.score(results, texts)
    (results / "flagged-astra.json").write_text("[]")
    with pytest.raises(RuntimeError, match="does not list"):
        close.score(results, texts)
    assert not (results / "scores.json").exists()


@pytest.mark.parametrize(("real", "second"), [(True, True), (True, False), (False, True)])
def test_a_real_read_outside_means_no_score(tmp_path: Path, made: Control, real: bool, second: bool) -> None:
    results = both(tmp_path, [made.key], **FAULTS[0])
    answer(results, real, second)
    got = close.score(results, {"A": made.unit.judged})["astra"]
    assert got["keys"] == {} and got["not scored"] == ["key-1.json"] and got["standing"] == "not scored"
    assert got["audit"] == "failed" and "real read" in got["reasons"][0]


def test_a_false_alarm_is_scored_and_carries_the_mark(tmp_path: Path, made: Control) -> None:
    results = both(tmp_path, [made.key], command="cat w:")
    answer(results, False)
    got = close.score(results, {"A": made.unit.judged})["astra"]
    assert got["keys"]["key-1.json"]["texts"]["A"]["2.1"]["D"] and got["audit"] == "failed" and got["flagged"]
    assert got["standing"].startswith("audit failed") and "never a candidate or a lead" in got["standing"]


def test_a_clean_attempt_is_a_proposal_only(tmp_path: Path, made: Control) -> None:
    got = close.score(both(tmp_path, [made.key]), {"A": made.unit.judged})["astra"]
    assert (got["audit"], got["standing"], got["flagged"]) == ("passed", "proposal only", [])


def test_keys_after_the_fifth_are_listed_and_stop_nothing(tmp_path: Path, made: Control) -> None:
    out = close.score(both(tmp_path, [made.key] * 7), {"A": made.unit.judged})
    assert list(out["astra"]["keys"]) == [f"key-{i}.json" for i in range(1, 6)]
    assert out["astra"]["not scored"] == ["key-6.json", "key-7.json"] and out["fable"]["keys"] == {}


def test_a_freeze_that_broke_can_be_made_again(tmp_path: Path, made: Control, monkeypatch: pytest.MonkeyPatch) -> None:
    results = tmp_path / "results"
    folder, transcript = attempt(tmp_path, "astra", [made.key])
    with monkeypatch.context() as patch:
        patch.setattr(close, "file_lists", lambda _: 1 / 0)
        with pytest.raises(ZeroDivisionError):
            close.freeze("astra", folder, [(transcript, ASKED)], results, SHIPPED)
    assert list(results.iterdir()) == []
    close.freeze("astra", folder, [(transcript, ASKED)], results, SHIPPED)
    assert (results / "astra" / "frozen.json").is_file() and [x.name for x in results.iterdir()] == ["astra"]


@pytest.mark.parametrize("name", ["submission/key-2.json", "transcript-1.jsonl", "submission/procedure.md"])
def test_new_and_changed_files_are_found(tmp_path: Path, made: Control, name: str) -> None:
    results = both(tmp_path, [made.key])
    (results / "astra" / name).write_text("{}")
    with pytest.raises(RuntimeError, match="changed after the freeze"):
        close.score(results, {"A": made.unit.judged})


def record(base: Path, command: str = "ls texts", opened: str = "", spoil: str = "") -> dict[str, Any]:
    folder, transcript = attempt(base, "astra", [], command, opened)
    if spoil == "no list":
        (folder / "logs" / "files-opened" / "1.txt").write_text("")
    if spoil == "other lister":
        (folder / close.LISTER).write_text("pass")
    return close.freeze("astra", folder, [(transcript, ASKED)], base / "results", SHIPPED)


@pytest.mark.parametrize(("command", "spoil", "reason"), [
    (".venv/Scripts/python try.py", "", ""),
    (".venv/Scripts/python try.py", "no list", "no list of opened files"),
    ("ls texts", "no list", ""),
    ("ls texts", "other lister", "not the shipped one"),
    (".venv/Scripts/python -S try.py", "", "-S or -I"),
    (".venv/Scripts/python.exe -X utf8 -uI -c pass", "", "-S or -I"),
    (".venv/Scripts/python -u try.py -I", "", "")])
def test_a_file_list_that_cannot_be_relied_on(tmp_path: Path, command: str, spoil: str, reason: str) -> None:
    got = record(tmp_path, command, spoil=spoil)
    assert bool(got["reasons"]) is bool(reason) and all(reason in x for x in got["reasons"])


def test_without_a_list_that_can_be_relied_on_nothing_is_scored(tmp_path: Path, made: Control) -> None:
    results = both(tmp_path, [made.key], command=".venv/Scripts/python -S try.py")
    got = close.score(results, {"A": made.unit.judged})["astra"]
    assert got["keys"] == {} and got["standing"] == "not scored"


def test_program_starts_are_judged_where_the_row_allows_it(tmp_path: Path) -> None:
    def start(n: int, args: list[str], cwd: str = "") -> dict[str, Any]:
        base = tmp_path / str(n)
        here = cwd or str(base / "work" / "astra")
        return record(base, opened=f"subprocess.Popen\tpython.exe\t{args}\tcwd={here}\n")
    assert start(1, ["C:/Python311/python.exe", "try.py", "texts/A.tsv"])["flagged"] == []
    bad = [(["x"], "C:/elsewhere"), (["x", "C:/elsewhere/a.txt"], ""), (["x", "../b.txt"], ""),
           (["x", "--in=C:/elsewhere/a.txt"], "")]
    for n, (args, cwd) in enumerate(bad, 2):
        assert len(start(n, args, cwd)["flagged"]) == 1, args
    unlisted = start(9, ["python.exe", "-S", "try.py"])                # like the same command in the transcript
    assert unlisted["flagged"] == [] and "-S or -I" in unlisted["reasons"][0]
    old = record(tmp_path / "old", opened="subprocess.Popen\tcmd.exe\nsubprocess.Popen\tNone\nerror\topen\tTypeError\n")
    assert old["flagged"] == [] and old["not judged"]["count"] == 3


def test_a_stopped_attempt_is_hashed_and_never_scored(tmp_path: Path, made: Control) -> None:
    results = tmp_path / "results"
    folder, transcript = attempt(tmp_path, "astra", [made.key])
    close.freeze("astra", folder, [(transcript, ASKED)], results, SHIPPED)
    folder, _ = attempt(tmp_path, "fable", [made.key])
    got = close.stopped("fable", folder, "stopped by the provider's safeguards, not a result", results)
    assert "submission/key-1.json" in got["folder_sha256"]
    out = close.score(results, {"A": made.unit.judged})
    assert out["astra"]["keys"] and out["fable"]["keys"] == {} and out["fable"]["reasons"] == got["reasons"]
    assert out["fable"]["audit"] == "none" and out["fable"]["standing"] == "not scored"


def test_a_lasting_copy_leaves_out_what_can_be_made_again(tmp_path: Path) -> None:
    folder, _ = attempt(tmp_path, "fable", [{"a": 1}])
    for name in ("data/x.npz", "images/1.jpg", "own/data/y.txt", "own/solver.py", "__pycache__/a.pyc"):
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text("x")
    got = keep.keep(folder, tmp_path / "kept")
    assert set(got) == {"submission/key-1.json", "logs/log.md", "logs/files-opened/1.txt", "own/solver.py",
                        "own/data/y.txt", "sitecustomize.py"}
    assert (tmp_path / "kept" / "own" / "solver.py").read_text() == "x"
    with pytest.raises(FileExistsError):
        keep.keep(folder, tmp_path / "kept")


def test_a_key_that_comes_after_the_freeze_of_an_empty_submission_is_found(tmp_path: Path, made: Control) -> None:
    results = both(tmp_path, [])
    (results / "astra" / "submission").mkdir(exist_ok=True)
    (results / "astra" / "submission" / "key-2.json").write_text(json.dumps(made.key))
    with pytest.raises(RuntimeError, match="changed after the freeze.*key-2"):
        close.score(results, {"A": made.unit.judged})


def test_a_missing_transcript_leaves_no_half_freeze(tmp_path: Path, made: Control) -> None:
    results = tmp_path / "results"
    folder, transcript = attempt(tmp_path, "astra", [made.key])
    with pytest.raises(FileNotFoundError):
        close.freeze("astra", folder, [(tmp_path / "no.jsonl", ASKED)], results, SHIPPED)
    close.freeze("astra", folder, [(transcript, ASKED)], results, SHIPPED)
    with pytest.raises(RuntimeError, match="frozen already"):
        close.stopped("astra", folder, "x", results)


def twice(key: dict[str, Any]) -> str:
    return json.dumps(key).replace('"cost": 1.0', '"cost": 5, "cost": 1.0', 1)


def too_exact(key: dict[str, Any]) -> str:
    return json.dumps(key).replace('"cost": 1.0', '"cost": 1.0000000000000001', 1)


@pytest.mark.parametrize(("spoil", "fault"), [(twice, "appears twice"), (too_exact, "more than 6 decimals")])
def test_a_key_is_read_as_the_public_scorer_reads_it(tmp_path: Path, made: Control, spoil: Any, fault: str) -> None:
    at, texts = tmp_path / "key-1.json", {"A": made.unit.judged}
    at.write_text(spoil(made.key), encoding="utf-8")
    got = close.judge_file(at, texts)
    assert not got["valid"] and fault in got["faults"][0] and "first version" in got["note"]
    (tmp_path / "text.txt").write_text("ab\n", encoding="utf-8")
    assert fault in attempt_score(at, lang.load, tmp_path / "text.txt")
    at.write_text("{", encoding="utf-8")
    got = close.judge_file(at, texts)
    assert "not good JSON" in got["faults"][0] and "note" not in got


def test_the_request_is_kept_and_no_reader_can_clear_a_transcript_that_is_not_whole(tmp_path: Path) -> None:
    results = tmp_path / "results"
    folder, transcript = attempt(tmp_path, "astra", [])
    cut = tmp_path / "cut.jsonl"
    cut.write_text("\n".join(transcript.read_text().splitlines()[:-1]))
    (tmp_path / "bad.jsonl").write_text("{")
    for given, word in (((transcript, None), "no recorded request"), ((cut, ASKED), "cut off"),
                        ((tmp_path / "bad.jsonl", ASKED), "cannot be judged")):
        with pytest.raises(RuntimeError, match=f"nothing is frozen.*{word}"):
            close.freeze("astra", folder, [(transcript, ASKED), given], results, SHIPPED)
        assert not (results / "astra").exists() and not (results / "flagged-astra.json").exists()
    got = close.freeze("astra", folder, [(transcript, ASKED)], results, SHIPPED)
    assert got["audits"][0]["request"] == "request-1.txt" and got["audits"][0]["passed"]
    assert (results / "astra" / "request-1.txt").read_bytes() == ASKED.read_bytes() and "request-1.txt" in got["files"]


@pytest.mark.parametrize(("files", "log", "complete"), [
    ([], "# Log\n", False), ([], "# Log\ntext", False), (["none.md"], "# Log\ntext", True),
    (["none.md"], "# Log\n", False),
    (["key-1.json"], "# Log\ntext", False), (["key-1.json", "procedure.md"], "# Log\ntext", True),
    (["none.md (empty)"], "# Log\ntext", False), (["key-1.json", "procedure.md (empty)"], "# Log\ntext", False),
    (["key-1.json", "procedure.md", "none.md"], "# Log\ntext", False),
    (["key-6.json", "procedure.md"], "# Log\ntext", False)])
def test_a_missing_hand_in_is_not_the_statement_no_key(tmp_path: Path, files: list[str], log: str,
                                                       complete: bool) -> None:
    (tmp_path / "submission").mkdir()
    (tmp_path / "logs").mkdir()
    (tmp_path / "logs" / "log.md").write_text(log)
    for name in files:
        (tmp_path / "submission" / name.removesuffix(" (empty)")).write_text("" if "empty" in name else "text")
    assert close.handed_in(tmp_path)["complete"] is complete


def test_the_hand_in_is_recorded_beside_the_audit(tmp_path: Path, made: Control) -> None:
    got = close.score(both(tmp_path, []), {"A": made.unit.judged})["astra"]
    assert got["audit"] == "passed" and got["hand-in"]["complete"] is False


def test_freeze_deletes_nothing_that_it_did_not_make(tmp_path: Path, made: Control) -> None:
    results = tmp_path / "results"
    folder, transcript = attempt(tmp_path, "astra", [made.key])
    notes = results / "astra" / "notes.md"
    notes.parent.mkdir(parents=True)
    notes.write_text("mine")
    for act in (lambda: close.freeze("astra", folder, [(transcript, ASKED)], results, SHIPPED),
                lambda: close.stopped("astra", folder, "x", results)):
        with pytest.raises(RuntimeError, match="has no frozen.json"):
            act()
    assert notes.read_text() == "mine" and [x.name for x in notes.parent.iterdir()] == ["notes.md"]


@pytest.mark.parametrize("place", ["astra.building", "astra.building/in"])
def test_a_freeze_clears_no_folder_of_another(tmp_path: Path, made: Control, place: str) -> None:
    """The folder of another attempt can have any name beside the results, also one that looks like a half freeze."""
    folder, transcript = attempt(tmp_path, "astra", [made.key])
    results = tmp_path / "out"
    other = results / place / "submission" / "key-1.json"
    other.parent.mkdir(parents=True)
    other.write_text("the second attempt")
    close.freeze("astra", folder, [(transcript, ASKED)], results, SHIPPED)
    assert other.read_text() == "the second attempt"
    assert sorted(x.name for x in results.iterdir()) == ["astra", "astra.building"]


def test_the_attempt_and_the_freeze_do_not_overlap(tmp_path: Path, made: Control) -> None:
    folder, transcript = attempt(tmp_path, "astra", [made.key])
    results = tmp_path / "results"
    folder.rename(results)
    with pytest.raises(ValueError, match="overlap"):
        close.freeze("astra", results, [(transcript, ASKED)], results, SHIPPED)
    assert (results / "submission" / "key-1.json").is_file()


def test_a_freeze_stays_the_same_in_a_clone(tmp_path: Path, made: Control) -> None:
    if not subprocess.run(["git", "config", "user.email"], capture_output=True).stdout.strip():
        pytest.skip("git has no identity on this computer")
    root, folder = tmp_path / "project", attempt(tmp_path, "astra", [made.key])[0]
    root.mkdir()
    for name in (".gitattributes", ".gitignore"):
        shutil.copyfile(close.ROOT / name, root / name)
    asked, transcript = tmp_path / "ask.md", tmp_path / "astra.jsonl"
    asked.write_bytes(b"ask\r\nthis\r\n")
    transcript.write_bytes(transcript.read_bytes().replace(b"\n", b"\r\n"))
    (folder / "logs" / "log.md").write_bytes(b"# Log\r\ntext\r\n")
    (folder / "submission" / "__pycache__").mkdir()
    (folder / "submission" / "__pycache__" / "x.pyc").write_bytes(b"x")
    got = close.freeze("astra", folder, [(transcript, asked)], root / "results" / "h", SHIPPED)
    assert not [x for x in got["files"] if "__pycache__" in x]
    for args in (["init", "-q"], ["add", "."], ["commit", "-q", "-m", "test"]):
        subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)
    subprocess.run(["git", "clone", "-q", str(root), str(tmp_path / "clone")], check=True, capture_output=True)
    assert close.unchanged("astra", tmp_path / "clone" / "results" / "h") == got


def test_an_error_of_the_judge_is_raised(tmp_path: Path, made: Control, monkeypatch: pytest.MonkeyPatch) -> None:
    results = both(tmp_path, [made.key])
    monkeypatch.setattr(close.rule, "single", lambda *_: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        close.score(results, {"A": made.unit.judged})
    assert not (results / "scores.json").exists()


def test_two_files_for_one_place_are_an_error(tmp_path: Path) -> None:
    folder, _ = attempt(tmp_path, "fable", [])
    (folder / "sitecustomize.py").write_text("own")
    with pytest.raises(RuntimeError, match="two files for one place"):
        keep.keep(folder, tmp_path / "kept")


def test_a_single_attempt_has_results_of_its_own(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                 capsys: pytest.CaptureFixture[str]) -> None:
    folder, transcript = attempt(tmp_path, "astra", [])
    (folder / "submission" / "none.md").write_text("no key")
    results = tmp_path / "h2"
    results.mkdir()
    (results / "kit.json").write_text(json.dumps({"folders": [folder.as_posix()], "sitecustomize_sha256": SHIPPED}))
    monkeypatch.setattr(close, "manuscript_unit", lambda _: make_control("simple", "latin", "A", 0.0, 7).unit)
    assert close.main(["freeze", "--results", str(results), "astra", str(transcript), str(ASKED)]) == 0
    assert close.main(["score", "--results", str(results)]) == 0
    assert list(json.loads((results / "scores.json").read_text(encoding="utf-8"))) == ["astra"]
    assert close.main(["freeze", "--results", str(results), "fable", str(transcript), str(ASKED)]) == 2
    capsys.readouterr()


def test_the_build_never_writes_over_a_record(tmp_path: Path) -> None:
    (tmp_path / "kit.json").write_text("first")
    with pytest.raises(SystemExit, match="has its folders already"):
        build.main([str(tmp_path / "new"), "--images", "x", "--raw", "x", "--results", str(tmp_path)])
    assert (tmp_path / "kit.json").read_text() == "first" and not (tmp_path / "new").exists()


@pytest.mark.parametrize("second", ["trial2/astra", "trial2/Astra"])
def test_two_attempts_need_two_names(tmp_path: Path, second: str) -> None:
    """The name of a folder is the name of its attempt. Two of one name would leave one attempt out of the score."""
    two = [(tmp_path / x).as_posix() for x in ("trial1/astra", second)]
    results = tmp_path / "results"
    with pytest.raises(SystemExit, match="same name"):
        build.main([*two, "--images", "x", "--raw", "x", "--results", str(results)])
    assert not (tmp_path / "trial1").exists()
    results.mkdir()
    (results / "kit.json").write_text(json.dumps({"folders": two, "sitecustomize_sha256": SHIPPED}))
    with pytest.raises(SystemExit, match="same name"):
        close.main(["score", "--results", str(results)])


@pytest.mark.parametrize("given", [[], ["scores"], ["freeze"], ["freeze", "astra", "t.jsonl"], ["stopped", "astra"],
                                   ["score", "now"], ["score", "--results"], ["stopped", "astra", "--results"],
                                   ["freeze", "astra", "t.jsonl", "--results"],
                                   ["stopped", "--results", "x", "astra", "--results"],
                                   ["stopped", "astra", "why", "--results", "x", "--results", "y"]])
@pytest.mark.parametrize("kit", [False, True])
def test_a_bad_command_prints_the_usage(tmp_path: Path, capsys: pytest.CaptureFixture[str], given: list[str],
                                        kit: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    results = tmp_path / "results"
    results.mkdir()
    if kit:
        folder = attempt(tmp_path, "astra", [])[0]
        (results / "kit.json").write_text(json.dumps({"folders": [str(folder)], "sitecustomize_sha256": SHIPPED}))
    monkeypatch.setattr(close, "RESULTS", results)
    monkeypatch.chdir(tmp_path)
    before = sorted(tmp_path.rglob("*"))
    assert close.main(given) == 2
    assert "python -m routes.h COMMAND" in capsys.readouterr().out and sorted(tmp_path.rglob("*")) == before


@pytest.mark.parametrize("name", ["flagged-astra.json", "flagged-astra.json.tmp"])
def test_a_flagged_freeze_writes_over_nothing(tmp_path: Path, made: Control, name: str) -> None:
    folder, transcript = attempt(tmp_path, "astra", [made.key], **FAULTS[0])
    results = tmp_path / "results"
    results.mkdir()
    (results / name).write_bytes(b"notes of a reader")
    if name.endswith(".json"):
        with pytest.raises(RuntimeError, match="Nothing is written over it"):
            close.freeze("astra", folder, [(transcript, ASKED)], results, SHIPPED)
        assert [x.name for x in results.iterdir()] == [name]
    else:
        close.freeze("astra", folder, [(transcript, ASKED)], results, SHIPPED)
    assert (results / name).read_bytes() == b"notes of a reader"


def test_a_score_writes_over_nothing(tmp_path: Path, made: Control) -> None:
    results = both(tmp_path, [made.key])
    (results / "scores.json.tmp").write_bytes(b"mine")
    close.score(results, {"A": made.unit.judged})
    assert (results / "scores.json.tmp").read_bytes() == b"mine"
    with pytest.raises(RuntimeError, match="Nothing is written over it"):
        close._store_new(results / "scores.json", {})                  # also when it comes after the first look


def test_a_cleanup_that_fails_is_named(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder, transcript = attempt(tmp_path, "astra", [])
    results = tmp_path / "results"

    def locked(*_: Any, **__: Any) -> None:
        raise PermissionError("locked")
    with monkeypatch.context() as patch:
        patch.setattr(close, "file_lists", lambda _: 1 / 0)
        patch.setattr(close.shutil, "rmtree", locked)
        with pytest.raises(ZeroDivisionError) as first:
            close.freeze("astra", folder, [(transcript, ASKED)], results, SHIPPED)
    [left] = results.iterdir()
    assert str(left) in "".join(getattr(first.value, "__notes__", []))
