"""Which files of its folder did a Claude agent open? Taken from the calls that arena/audit.py finds in a transcript.

Reads inside a REPL script count, because the transcript holds a record of each with its result. A read that failed, or
that gave no picture, does not count.
"""
from __future__ import annotations

import json
import posixpath
import re
from pathlib import Path

from arena.audit import read_transcript
from arena.core.files import sha256
from routes.d.inventory.calls import stored_row

STORE = "fable-reads.json"        # the transcripts are not committed, so their reads are


def _plain(path: str, cwd: str) -> str:
    """One form for C:\\a, /c/a, relative paths and other letter case."""
    p, base = (re.sub(r"^/([a-zA-Z])(?=/)", r"\1:", x.replace("\\", "/")).lower() for x in (path, cwd))
    return posixpath.normpath(p if re.match(r"[a-z]:|/", p) else f"{base}/{p}")


def _image(block: object) -> bool:
    """A Read result carrying image data. A text placeholder gives no evidence of a picture."""
    if not isinstance(block, dict) or block.get("type") != "image":
        return False
    source = block.get("source")
    return isinstance(source, dict) and isinstance(source.get("data"), str) and bool(source["data"].strip())


def _answered(text: str) -> tuple[set[str], int]:
    """Paths of the Read calls that came back with a picture and no error, and the number of pictures handed over."""
    asked: dict[str, str] = {}
    good: set[str] = set()
    pictures = 0
    for row in map(json.loads, filter(str.strip, text.splitlines())):
        content = (row.get("message") or {}).get("content")
        for b in content if isinstance(content, list) else []:
            if b.get("type") == "tool_use" and b.get("name") == "Read":
                asked[b["id"]] = _plain(str((b.get("input") or {}).get("file_path")), str(row.get("cwd") or ""))
            elif b.get("type") == "tool_result":
                inner = b.get("content")
                images = sum(_image(x) for x in inner) if isinstance(inner, list) else 0
                if not row.get("isVirtual"):
                    pictures += images
                result = row.get("toolUseResult")
                verified = (isinstance(result, dict) and result.get("type") == "image"
                            if "toolUseResult" in row else images > 0)
                if b.get("tool_use_id") in asked and not b.get("is_error") and verified:
                    good.add(asked[b["tool_use_id"]])
    return good, pictures


def files_read(transcript: Path, folder: Path) -> set[str]:
    """Names of the files directly in the folder that a Read call opened. A Read that failed does not count."""
    inside = _plain(folder.resolve().as_posix(), "") + "/"
    text = transcript.read_text(encoding="utf-8")
    good, _ = _answered(text)
    paths = {_plain(c.text, c.cwd) for c in read_transcript(text, inside).calls
             if c.tool == "Read" and c.kind == "path"}
    return {p[len(inside):] for p in paths & good if p.startswith(inside) and "/" not in p[len(inside):]}


def pictures_shown(transcript: Path) -> int:
    """Pictures in the results that the model itself got. A script's own records do not count."""
    return _answered(transcript.read_text(encoding="utf-8"))[1]


def of_run(out: Path, run_id: str, folder: Path) -> set[str]:
    """Files that the usable attempt of a run opened. From the transcript if it is here, else from the store."""
    if (row := stored_row(out, run_id)) is None:
        return set()
    store = out / STORE
    kept = json.loads(store.read_text(encoding="utf-8")) if store.exists() else {}
    key, path = row["transcript_sha256"], out / row["transcript"]
    if path.exists() and sha256(path) == key:
        kept[key] = {"run_id": run_id, "files": sorted(files_read(path, folder)),
                     "pictures_shown": pictures_shown(path)}
        store.write_text(json.dumps(kept, indent=0, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    stored = kept.get(key, {})        # it names its call: many calls opened files with the same names
    return set(stored["files"]) if stored.get("run_id") == run_id else set()
