"""Check the released bytes, including tracked files outside the result folders."""

import hashlib
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote_to_bytes

import pytest

from arena.core.seal import SEAL_NAME
from tools import redact_records as redact

ROOT = Path(__file__).resolve().parents[2]
APP = redact.APP
SEAL = b".workflow-state/" + SEAL_NAME.encode()
# Match the actual default at its definition. Never copy a historical entry into a fixture.
PARKED_DIR, = re.findall(redact.PARKED_DIR, (ROOT / "routes/h/close.py").read_bytes())


def test_replacements_preserve_unrelated_bytes_and_are_idempotent() -> None:
    # Assemble private-looking examples so the source itself passes the same scan.
    home = b"Users" + b"/Example"
    homes = [b"C:/" + home, b"/c/" + home, b"c:/" + home.lower(), b"C:\\" + home.replace(b"/", b"\\"),
             b"C:\\\\" + home.replace(b"/", b"\\\\"), b"C%3A%2F" + home.replace(b"/", b"%2F")]
    before = b"\r\n".join(homes) + b"\nfile:///" + homes[0] + b"/a%20b\r\nEXAMPLE \xff\n"
    after, counts = redact.replace(before, b"example")
    assert after == b"\r\n".join([b"HOME"] * len(homes)) + b"\nfile:///HOME/a%20b\r\nUSER \xff\n"
    assert counts["home"] == len(homes) + 1 and counts["user"] == 1
    assert redact.replace(after, b"example") == (after, dict.fromkeys(counts, 0))


def test_private_folders_and_earlier_home_copies() -> None:
    project = b"documents/" + redact.PROJECT_FOLDERS[0] + b"/.claude/worktrees/branch"
    temp = APP + b"/Local/Temp/claude" + b"/s/12345/scratchpad"
    raw = b"HOME/" + temp + b"/route-f\nHOME/" + project + b"/results\nHOME/" + APP + b"/Local/Programs\n"
    for sep in (b"/", b"\\", b"\\\\"):
        result, counts = redact.replace(raw.replace(b"/", sep), b"example")
        assert result == b"HOME/TEMP/route-f\nHOME/PROJECT/results\nHOME/LOCAL/Programs\n".replace(b"/", sep)
        assert counts == {"home": 0, "user": 0, "project": 1, "session": 1, "local": 1, "archive": 0}


@pytest.mark.parametrize("sep", [b"/", b"\\", b"\\\\", b"%2F", b"%5c"])
def test_archive_in_original_and_shortened_paths(sep: bytes) -> None:
    archive = b".workflow-state/" + b"voynich-example-parked"
    session = b"route-h2-astra-session-%d.jsonl" % 782
    raw = (b"C:/Users/" + b"Example/" + archive + b"/" + session + b"\r\nHOME/" + archive.upper()
           + b"/sample-batch/notes.txt\n~/" + SEAL + b"/journal.json\n")
    raw = raw.replace(b"/", sep)
    assert private_path("results/example.txt", raw.lower())
    result, counts = redact.replace(raw, b"example")
    expected = b"HOME/ARCHIVE\r\nHOME/ARCHIVE/notes.txt\n~/ARCHIVE/journal.json\n"
    assert result == expected.replace(b"/", sep)
    assert counts["home"] == 1 and counts["archive"] == 3
    assert not private_path("results/example.txt", result.lower())
    assert redact.replace(result, b"example") == (result, dict.fromkeys(counts, 0))


@pytest.mark.parametrize("sep", [b"/", b"\\", b"\\\\", b"%2F", b"%5c"])
@pytest.mark.parametrize("parent", [b"", b".workflow-state/", b".workflow-state/./"])
def test_archive_from_the_runtime_directory(parent: bytes, sep: bytes) -> None:
    raw = (parent + PARKED_DIR + b"/sample-batch/notes.txt").replace(b"/", sep)
    assert private_path("results/example.txt", raw.lower())
    result, counts = redact.replace(raw, b"tester")
    assert result == b"ARCHIVE" + sep + b"notes.txt"
    assert counts["archive"] == 1


def test_archive_names_in_split_python_literals_are_forbidden() -> None:
    for name in (PARKED_DIR, b"route-h-astra-session-%d.jsonl" % 693):
        left, right = name.rsplit(b"-", 1)
        source = b'item = b"' + left + b'-" + b"' + right + b'"'
        assert private_path("tests/example.py", source)
        assert private_path("tests/example.py", source.replace(b"-", b"%2d"))


def record() -> dict:
    return json.loads((ROOT / "results/redaction.json").read_bytes())


def test_each_released_file_matches_its_record() -> None:
    data = record()
    assert set(data) == {"date", "rules", "files"}
    assert data["rules"] == redact.RULES
    entries = data["files"]
    for name, item in entries.items():
        assert name.startswith("results/") and ".." not in Path(name).parts
        assert item["released_sha256"] == hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), name
        assert item["original_sha256"] != item["released_sha256"]
        assert re.fullmatch("[0-9a-f]{64}", item["original_sha256"])
        assert item["replacements"].keys() == redact.RULES.keys()
    assert len(entries) == 247
    assert sum(bool(sum(x["replacements"].values())) for x in entries.values()) == 243
    assert sum(x["replacements"]["archive"] for x in entries.values()) == 13


def test_identifier_inventory() -> None:
    threads, sessions = set(), set()
    for path in (ROOT / "results").rglob("*transcript*.jsonl"):
        with path.open(encoding="utf-8") as lines:
            row = json.loads(next(lines))
        assert row["type"] == "thread.started"
        if "thread_id" in row:
            threads.add(row["thread_id"])
        else:
            sessions.add(row["session"])
    assert len(threads) == 179 and len(sessions) == 1
    details = (ROOT / "results/README.md").read_text(encoding="utf-8")
    assert f"{len(threads)} distinct thread identifiers and one session identifier" in details


def test_all_f_requests_match_the_original_call_and_the_release() -> None:
    entries = record()["files"]
    requests = list((ROOT / "results/f").rglob("*.request.txt"))
    assert len(requests) == 30
    for request in requests:
        row = json.loads((request.parent / "calls.jsonl").read_bytes())
        assert row["brief_sha256"] == entries[request.relative_to(ROOT).as_posix()]["original_sha256"]


def test_d2_release_chain() -> None:
    from routes.d.match import pipeline

    base = ROOT / "results/d2"
    assert pipeline.sources(base)
    entries = record()["files"]
    for parent, keys, target in redact.D2_LINKS:
        value = json.loads((ROOT / parent).read_bytes())
        for key in keys:
            value = value[key]
        assert value == {k: entries[target][k] for k in ("original_sha256", "released_sha256")}


def test_f_replay_rejects_a_changed_request(tmp_path: Path) -> None:
    import shutil

    from routes.f import run

    folder = tmp_path / "f"
    shutil.copytree(run.RESULTS, folder)
    next((folder / "astra/01").glob("*.request.txt")).write_bytes(b"other request")
    assert any("packet 1" in fault for fault in run.other_calls(folder, {"astra": "astra"}, folder))


def test_h_checks_the_release_hash() -> None:
    entries = record()["files"]
    for route, file in (("h", "astra/frozen.json"), ("h2", "closing.json")):
        folder = ROOT / "results" / route
        frozen = json.loads((folder / file).read_bytes())
        for name, hashes in frozen["files"].items():
            path = (folder / "astra" / name).resolve().relative_to(ROOT).as_posix()
            if path in entries:
                assert hashes["released_sha256"] == entries[path]["released_sha256"]
                assert hashes["copy_sha256" if route == "h2" else "original_sha256"] == entries[path]["original_sha256"]
        if route == "h":
            for audit in frozen["audits"]:
                for key in ("original_sha256", "released_sha256"):
                    assert audit[key] == frozen["files"][audit["transcript"]][key]
            parked = json.loads((folder / "parked-astra.json").read_bytes())["files"]
            for name, value in frozen["files"].items():
                if name in parked and isinstance(value, dict):
                    assert parked[name] == value["original_sha256"]


HOME_PATH = re.compile(rb"users(?:[\\/]|%2f|%5c)+([\w.-]+)")
PRIVATE = re.compile(b"|".join((redact.PROJECT, rb"claude[\\/]+s[\\/]+\d+[\\/]+scratchpad", redact.GIT_WORKTREE,
                               redact.PARKED_PATH, redact.SESSION_FILE, APP)))
SEAL_PATH = re.compile(redact.SEAL_PATH)


def private_path(path: str, lower: bytes) -> bool:
    # Only the audit fixtures intentionally name a made-up home and seal.
    examples = path == "tests/audit/test_audit.py"
    if PRIVATE.search(lower) or (not examples and SEAL_PATH.search(lower)):
        return True
    if path.endswith(".py"):
        # Also check adjacent and plus-joined literals, without executing the source.
        joined = re.sub(rb"""["']\s*\+?\s*[br]*["']""", b"", unquote_to_bytes(lower).lower())
        if path == "routes/h/close.py":
            joined = joined.replace(PARKED_DIR, b"", 1)  # The runtime default itself.
        if PARKED_DIR in joined or re.search(redact.SESSION_FILE, joined):
            return True
    return any(not examples or m[1] != b"someone" for m in HOME_PATH.finditer(lower))


@pytest.mark.parametrize("raw", [b"USERS" + b"/someone", b"users" + b"%5Ctester", APP,
                                 b"documents\\" + redact.PROJECT_FOLDERS[1]])
def test_private_paths_are_forbidden_even_in_tests(raw: bytes) -> None:
    assert private_path("tests/example.py", raw.lower())


@pytest.mark.parametrize("item", [
    b"HOME/.workflow-state/" + b"voynich-example-parked",
    b"~/" + SEAL,
    b".git/" + b"worktrees/example/index.lock",
    b"route-h-%s-reader.jsonl" % b"sample",
    b"route-h-astra-session-%d.jsonl" % 693,
    b"route-h2-astra-session-%d.jsonl" % 782,
])
def test_private_archive_names_are_forbidden(item: bytes) -> None:
    assert private_path("results/example.json", item)
    assert not private_path("results/example.json", redact.replace(item, b"tester")[0])


def test_no_private_traces_in_tracked_files() -> None:
    names = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().rstrip("\0").split("\0")
    bad = [name for name in names if private_path(name, (ROOT / name).read_bytes().lower())]
    assert not bad, bad
