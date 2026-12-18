"""Counts of Route F. Nothing is scored before every call has ended and is stored, for each model that was asked.

A reply counts when its transcript passed the audit and names every input file in a call. Every other reply is
"unusable"; it is never counted as an abstention. The single-key form of rule D judges a key on the judged part, which
no packet shows. Both versions of the rule are computed from the same replies, official rule 2.2 first.
"""
from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from arena import lang
from arena.audit import read_transcript
from arena.core.files import sha256
from arena.judge import rule
from arena.judge.decode import decode
from arena.judge.disguise import restore
from arena.judge.keys import parse
from arena.models import check_reply, usable
from routes.f.folders import NEEDED, REPLY
from routes.f.packets import CONTROL, EXTRACT, NEGATIVE, Packet, Text
from routes.h.kit.keyjson import read_key

ABSTAIN = "abstain"
ATTEMPTS = 2
PLAIN_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


class NotReady(RuntimeError):
    """A call has not ended yet, so nothing may be scored."""


def place(results: Path, model: str, number: int) -> Path:
    return results / model / f"{number:02d}"


def records(at: Path) -> list[dict[str, Any]]:
    log = at / "calls.jsonl"
    return [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()] if log.is_file() else []


def ended(at: Path) -> bool:
    """True after the last try that is permitted. The rule is the one of codex_call, which alone makes the tries: one
    second try after a cut or broken reply ("failed"), none after a good reply or a failed audit."""
    rows = records(at)
    return bool(rows) and (rows[-1]["outcome"] != "failed" or len(rows) >= ATTEMPTS)


def waiting(results: Path, models: Sequence[str], numbers: Sequence[int]) -> list[str]:
    return [f"{m}/{n:02d}" for m in models for n in numbers if not ended(place(results, m, n))]


def unread(transcript: Path) -> list[str]:
    """The needed inputs that no call of the transcript names. This finds names only: a call that failed, or that only
    printed the name, counts too."""
    calls = read_transcript(transcript.read_text(encoding="utf-8"), "?").calls
    return [name for name in NEEDED if not any(name in c.text for c in calls if c.kind in ("path", "command"))]


def inside(at: Path, name: object) -> Path:
    """A file that a stored record names. The record can come from a stranger, so the name may not lead out of "at", and
    it may not be a device such as NUL."""
    if isinstance(name, str) and PLAIN_NAME.fullmatch(name):
        path = at / name
        if path.resolve().parent == at.resolve() and path.is_file():
            return path
    raise RuntimeError(f"{at}: the record names {name!r}, and that is not a plain file name in its folder")


def reply_of(at: Path) -> tuple[dict[str, Any] | None, str]:
    """The reply of the try that passed, or None and the reason why there is none. The key is read as the public scorer
    reads it, with every decimal that was written."""
    rows = records(at)
    row = next((x for x in rows if usable(x)), rows[-1])
    if not usable(row):
        return None, f"{row['outcome']}: {'; '.join(row['faults'])[:300]}"
    transcript = inside(at, row["transcript"])
    if sha256(transcript) != row["transcript_sha256"]:
        raise RuntimeError(f"{transcript} is not the transcript that was audited")
    if missing := unread(transcript):
        return None, f"no call of the transcript names these inputs: {missing}"
    text = read_transcript(transcript.read_text(encoding="utf-8"), "?").reply
    data, faults = check_reply(text, REPLY)
    if data is None:
        return None, "; ".join(faults)
    try:
        data["key"] = read_key(text[text.index("{"):text.rindex("}") + 1])["key"]      # without a code fence
    except ValueError as e:
        return None, str(e)
    return data, ""


def true_keys(texts: Sequence[Text]) -> list[dict[str, Any]]:
    """What the rule says of each control when its true key is used."""
    out = []
    for t in texts:
        if t.kind == CONTROL:
            got = {by.name: rule.single(t.key, t.judged, lang.load(t.language), by) for by in rule.RULES}
            out.append({"control": t.name, **{k: {"D": v.d, "F - T": v.over} for k, v in got.items()}})
    return out


def judge(text: Text, packet: Packet, reply: Mapping[str, Any] | None, why: str = "") -> dict[str, Any]:
    """One reply: how it ended, and for a key the verdict of both versions."""
    row: dict[str, Any] = {"packet": packet.number, "kind": text.kind, "name": text.name}
    if reply is None:
        return row | {"answer": "unusable", "why": why}
    row |= {"says_voynich": reply["is_voynich"], "note": reply["note"]}
    if reply["language"] == ABSTAIN:
        return row | {"answer": ABSTAIN}
    key, model = restore(reply["key"], packet.back), lang.load(reply["language"])
    verdicts = {by.name: rule.single(key, text.judged, model, by) for by in rule.RULES}
    first = verdicts[rule.OFFICIAL.name]
    if not first.valid:
        return row | {"answer": "invalid key", "why": "; ".join(first.faults[:5])}
    row |= {"answer": "key", "language": model.name, "rules": {
        name: {"D": v.d, "F - T": v.over, "failed": [c for c, good in v.parts[0].conditions.items() if not good]}
        for name, v in verdicts.items()}}
    if text.kind == CONTROL:
        got = decode(parse(key, model), text.judged).text
        row["edit_distance_share"] = rule.edit_distance(got, text.plain) / len(text.plain)
        close = model.name == text.language and rule.close_enough(got, text.plain)
        for name, v in verdicts.items():
            row["rules"][name]["read"] = bool(v.d) and close
    return row


def tries(results: Path, model: str, numbers: Sequence[int]) -> dict[str, Any]:
    """How the calls themselves ended, so that a reader sees what was lost before any scoring, and why."""
    every = [(n, row) for n in numbers for row in records(place(results, model, n))]
    lost = [{"packet": n, "try": i, "outcome": row["outcome"], "reasons": row["audit"]["reasons"] or row["faults"]}
            for n in numbers for i, row in enumerate(records(place(results, model, n)), 1) if row["outcome"] != "ok"]
    ends = [row["outcome"] for _, row in every]
    return {"calls": len(ends), **{x: ends.count(x) for x in ("ok", "audit-failed", "failed")}, "lost calls": lost}


def counts(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Counts for one model. No rate: there are four texts of each kind."""
    out: dict[str, Any] = {}
    for kind in (CONTROL, NEGATIVE, EXTRACT):
        here = [r for r in rows if r["kind"] == kind]
        out[kind] = {"packets": len(here), **{a: sum(r["answer"] == a for r in here)
                                              for a in ("key", ABSTAIN, "invalid key", "unusable")}}
        for by in rule.RULES:
            keys = [r["rules"][by.name] for r in here if r["answer"] == "key"]
            out[kind][f"D true, rule {by.name}"] = sum(bool(k["D"]) for k in keys)
            if kind == CONTROL:
                out[kind][f"read, rule {by.name}"] = sum(bool(k["read"]) for k in keys)
    out["guess"] = guesses(rows)
    return out


def guesses(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Not blind: at least 3 extracts and at most 2 others called Voynich. When missing guesses could change that,
    "blind" is "undetermined"."""
    sides = [r for r in rows if r["kind"] == EXTRACT], [r for r in rows if r["kind"] != EXTRACT]
    right, wrong = (sum(bool(r.get("says_voynich")) for r in side) for side in sides)
    gone = [sum("says_voynich" not in r for r in side) for side in sides]
    sure, possible = right >= 3 and wrong + gone[1] <= 2, right + gone[0] >= 3 and wrong <= 2
    return {"extracts called Voynich": right, "other packets called Voynich": wrong,
            "blind": not sure if sure == possible else "undetermined",
            **({"missing guesses": {"extracts": gone[0], "others": gone[1]}} if any(gone) else {})}


def report(results: Path, texts: Sequence[Text], dealt: Mapping[str, Sequence[Packet]],
           parked: Mapping[str, str]) -> dict[str, Any]:
    """Everything at once, and only when all calls have ended. "parked": the models that were not asked, and why."""
    if called := [m for m in parked for p in dealt[m] if records(place(results, m, p.number))]:
        raise RuntimeError(f"parked, but there are calls: {called}")
    if open_calls := waiting(results, [m for m in dealt if m not in parked], range(1, len(texts) + 1)):
        raise NotReady(f"nothing is scored before these calls have ended: {open_calls}")
    out: dict[str, Any] = {"true keys of the controls": true_keys(texts), "models": {}}
    for model in dealt:
        if model in parked:
            out["models"][model] = {"parked": parked[model]}
            continue
        rows = [judge(texts[p.text], p, *reply_of(place(results, model, p.number))) for p in dealt[model]]
        numbers = [p.number for p in dealt[model]]
        out["models"][model] = {"counts": counts(rows), "tries": tries(results, model, numbers), "packets": rows}
    return out
