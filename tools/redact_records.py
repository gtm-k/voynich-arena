"""Make or check the 2026-12-18 release copies with python tools/redact_records.py.

Generate only at the root of a clean, disposable checkout of the original records.
Generation overwrites tracked result files in place and writes the manifest last.
If interrupted, start again from clean originals. The account comes from the
original packet paths. Nothing is read from the paths named in the records.

With the manifest present, check mode verifies only the recorded snapshot.
It does not detect new records or replace the original hashes.
"""

import hashlib
import json
import re
import subprocess
from pathlib import Path

RECORD = Path("results/redaction.json")
RULES = {
    "home": "Replace the user's home by HOME, ignoring case. Include drive and Git Bash forms, "
            "slashes, escaped backslashes and URL separators. Keep the URL scheme.",
    "user": "Replace the remaining account name by USER, ignoring case.",
    "project": "Replace the project path under Documents or a local Git worktree directory by PROJECT.",
    "session": "Replace the local temporary path through the numbered Claude session and scratchpad by TEMP.",
    "local": "Replace the remaining local application data folder through Local by LOCAL.",
    "archive": "Replace the private archive and its entry, a session filename or the seal folder by ARCHIVE.",
}
SEP = rb"(?:[\\/]|%2f|%5c)+"
HOME = rb"(?:[a-z](?::|%3a)|/c)?" + SEP + rb"users" + SEP
APP = b"app" + b"data"
LOCAL = APP + SEP + b"local"
SESSION = SEP.join([LOCAL, b"temp", b"claude", b"s", rb"\d+", b"scratchpad"])
WORKTREE = SEP.join([rb"\.claude", b"worktrees", rb"[\w.-]+"])
PROJECT_FOLDERS = (b"manuscript", b"prd")
PROJECT = rb"documents" + SEP + rb"(?:" + b"|".join(PROJECT_FOLDERS) + rb")(?:" + SEP + WORKTREE + rb")?"

GIT_WORKTREE = SEP.join([rb"\.git", b"worktrees", rb"[\w.-]+"])
STATE = rb"\.workflow-state" + SEP + rb"(?:\." + SEP + rb")?"
PARKED_DIR = rb"voynich-\w+-parked"
# Without the parent, require a path separator so a directory declaration alone is not a path.
PARKED_PATH = (rb"(?:" + STATE + PARKED_DIR + rb"|\b" + PARKED_DIR + rb"(?=" + SEP + rb"))\b"
               rb"(?:" + SEP + rb"[\w.-]+\b)?")
SEAL_PATH = STATE + rb"\w+-seal\b"
SESSION_FILE = rb"route-h2?-(?:astra-session-\d+|\w+-reader)\.jsonl\b"
ARCHIVE = b"|".join((PARKED_PATH, SEAL_PATH, SESSION_FILE))

# In order: changing one link changes the bytes covered by the next.
D2_LINKS = (
    ("results/d2/map.json", ("sources", "results/d1/calls.jsonl"), "results/d1/calls.jsonl"),
    ("results/d2/pre_join.json", ("sha256", "map.json"), "results/d2/map.json"),
    ("results/d2/power.json", ("pre_join_sha256",), "results/d2/pre_join.json"),
    ("results/d2/join-start.json", ("power_sha256",), "results/d2/power.json"),
)


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def replace(raw: bytes, user: bytes) -> tuple[bytes, dict[str, int]]:
    """Only the matched bytes change. The separator after each folder stays as written."""
    name = re.escape(user)
    patterns = {
        "home": HOME + name + rb"(?![\w.-])",
        "user": name,
        "project": PROJECT + b"|" + GIT_WORKTREE,
        "session": SESSION,
        "local": LOCAL,
        "archive": ARCHIVE,
    }
    counts = {}
    for rule, pattern in patterns.items():
        label = "TEMP" if rule == "session" else rule.upper()
        raw, counts[rule] = re.subn(pattern, label.encode(), raw, flags=re.I)
    return raw, counts


def encode(data: dict, indent: int | None = 1) -> bytes:
    return (json.dumps(data, ensure_ascii=False, indent=indent) + "\n").encode()


def link_hashes(original: dict[str, bytes], copies: dict[str, bytes]) -> None:
    """Add paired hashes to the evidence that points at a changed file."""
    def pair(path: str, expected: str) -> dict[str, str]:
        if digest(original[path]) != expected:
            raise ValueError(f"{path} does not match its original hash")
        return {"original_sha256": expected, "released_sha256": digest(copies[path])}

    def read(path: str, indent: int | None = 1) -> dict:
        data = json.loads(copies[path])
        if encode(data, indent) != copies[path]:
            raise ValueError(f"unexpected JSON formatting in {path}")
        return data

    for path, keys, source in D2_LINKS:
        indent = None if path.endswith("join-start.json") else 1
        obj = at = read(path, indent)
        for key in keys[:-1]:
            at = at[key]
        at[keys[-1]] = pair(source, at[keys[-1]])
        copies[path] = encode(obj, indent)

    path = "results/f/packets.json"
    packets = read(path)
    for model, group in (("astra", "astra"), ("fable", "astra-2")):
        for packet in packets["dealt"][model]:
            number = f"{packet['packet']:02d}"
            folder = f"results/f/{group}/{number}"
            call = json.loads(original[f"{folder}/calls.jsonl"])
            request = f"{folder}/f-{group}-{number}-1.astra.1.request.txt"
            packet["astra_brief"] = pair(request, call["brief_sha256"])
    copies[path] = encode(packets)

    path = "results/h/astra/frozen.json"
    frozen = read(path)
    for name, old in frozen["files"].items():
        source = f"results/h/astra/{name}"
        if source in copies:
            frozen["files"][name] = pair(source, old)
    for audit in frozen["audits"]:
        audit.update(pair("results/h/astra/" + audit["transcript"], audit.pop("sha256")))
    copies[path] = encode(frozen)

    path = "results/h2/closing.json"
    closing = read(path)
    for name, row in closing["files"].items():
        source = "results/h2/" + (name[3:] if name.startswith("../") else "astra/" + name)
        if source in copies:
            row["released_sha256"] = pair(source, row["copy_sha256"])["released_sha256"]
    copies[path] = encode(closing)


def release(tracked: set[str]) -> None:
    if RECORD.exists():
        record = json.loads(RECORD.read_bytes())
        for path, entry in record["files"].items():
            if path not in tracked or digest(Path(path).read_bytes()) != entry["released_sha256"]:
                raise ValueError(f"missing or changed release copy: {path}")
        print(f"Checked {len(record['files'])} release copies. No changes.")
        return

    found = re.findall(HOME + rb"([\w.-]+)", Path("results/f/packets.json").read_bytes().lower())
    if len(set(found)) != 1:
        raise ValueError("expected one account in the original packet paths")
    user = found[0]
    original, copies, counts = {}, {}, {}
    manifests = {path for path, _, _ in D2_LINKS} | {"results/h2/closing.json"}
    for path in sorted(tracked):
        raw = Path(path).read_bytes()
        lower = raw.lower()
        if path.startswith("results/f/") and path.endswith("/calls.jsonl"):
            original[path] = raw
        if path in manifests or any(token in lower for token in (user, APP, b"documents", b".workflow-state",
                                                                 b"-parked", b".git", b"route-h")):
            changed, hits = replace(raw, user)
            if raw != changed or path in manifests:
                original[path], copies[path], counts[path] = raw, changed, hits
    link_hashes(original, copies)
    entries = {path: {"original_sha256": digest(original[path]), "released_sha256": digest(copies[path]),
                      "replacements": counts[path]} for path in sorted(copies)}
    record = {"date": "2026-12-18", "rules": RULES, "files": entries}
    for path, data in copies.items():
        Path(path).write_bytes(data)
    RECORD.write_bytes(encode(record))
    print(f"Wrote {len(entries)} release copies and {RECORD.as_posix()}.")


if __name__ == "__main__":
    files = subprocess.check_output(["git", "ls-files", "-z", "--", "results"]).decode()
    release(set(files.rstrip("\0").split("\0")))
