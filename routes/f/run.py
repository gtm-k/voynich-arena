"""Route F: python -m routes.f COMMAND

pilot FOLDER ROUND        two packets on tuning seeds (one control, one negative) for Astra: time and tools
prepare FOLDER            needs committed code; draws the salt, makes the folders and the prompts of both models
astra                     the calls of Astra, 4 at once
astra-2                   the second set: the packets dealt to Fable go to Astra, in results/f/astra-2
fable NUMBER TRANSCRIPT   take in the transcript of one Fable call that somebody else ran
score                     after all calls have ended; a second run compares with the stored report
score-2                   the same for the second set, with a report of its own

When the computer stops between the tries of a packet, "score" waits, and "astra" stops and names the folder. The way
out: rename the folder NN to NN-broken, say so in findings.md, and start the command again. It makes a new call.
"""
from __future__ import annotations

import json
import secrets
import shutil
import subprocess
from collections.abc import Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from typing import Any

from arena.core.files import write_text
from arena.judge.records import differences
from arena.models import CallRecord, codex_call, finish, hash_inputs, now
from routes.f import folders, packets, score

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results" / "f"
CODEX = ((Path.home() / "bin" / "codex.cmd").as_posix(),)     # the first "codex" on the path was an old version
EFFORT = "xhigh"
CAP_S = 20 * 60.0
AT_ONCE = 4
PILOTS = {1: (0, 2), 2: (3, 1), 3: (1, 3)}     # round: the shape of its control and of its negative
FABLE, ASTRA = "claude-fable-5-2", "gpt-6.3-astra"
SECOND = "astra-2"                            # the second set of calls to Astra: the packets that were dealt to Fable
PARKED = {"fable": "Fable did not take part. The provider's safeguards stopped it in Route H. "
                   "Astra received its packets as the second set."}
# Only this exact label from the first report changed. Other differences still fail replay.
OLD_FABLE = {"parked": "parked for the owner, the packets are ready and were not sent: "
                        "the provider's safeguards stopped the same model in Route H"}


def _store(path: Path, value: Any) -> None:
    write_text(path, json.dumps(value, ensure_ascii=False, indent=1) + "\n")


def _read(name: str) -> Any:
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def _commit() -> str:
    state = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", ".", ":(exclude)results"],
                           capture_output=True, text=True, check=True).stdout
    if state.strip():
        raise RuntimeError(f"commit the code first:\n{state}")
    return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True,
                          check=True).stdout.strip()


def ask_astra(run_id: str, folder: Path, out: Path) -> str:
    got = codex_call(run_id, "astra", folder, folders.prompt(folder, "astra"), folders.REPLY, out, effort=EFFORT,
                     cap_seconds=CAP_S, command=CODEX)
    line = f"{run_id}: {got.record.outcome}, {got.record.start[11:19]} to {got.record.end[11:19]} {got.record.faults}"
    print(line, flush=True)
    return line


def pilot(base: Path, number: int) -> None:
    """Tuning seeds only, and no text of the manuscript. Its replies are judged at once, because nothing is at stake."""
    texts = [packets.control(PILOTS[number][0], number), packets.negative(PILOTS[number][1], number)]
    dealt = [packets.packet(n, n - 1, text, 10 * number + n) for n, text in enumerate(texts, 1)]
    for p in dealt:
        folders.make(base / f"{p.number:02d}", p)
    with ThreadPoolExecutor(AT_ONCE) as pool:
        list(pool.map(lambda p: ask_astra(f"pilot-{number}-{p.number:02d}", base / f"{p.number:02d}",
                                          RESULTS / "pilot" / f"{number}-{p.number:02d}"), dealt))
    for text, p in zip(texts, dealt, strict=True):
        got = score.judge(text, p, *score.reply_of(RESULTS / "pilot" / f"{number}-{p.number:02d}"))
        print(json.dumps(got, ensure_ascii=False, indent=1))


def prepare(base: Path) -> None:
    if (RESULTS / "run.json").exists():
        raise RuntimeError("the packets are made already")
    commit, salt = _commit(), secrets.token_hex(16)
    made = packets.texts(salt)
    dealt: dict[str, Any] = {}
    for model in packets.MODELS:
        dealt[model] = []
        for p in packets.packets(salt, model, made):
            folder = base / model / f"{p.number:02d}"
            folders.make(folder, p)
            write_text(RESULTS / "prompts" / f"{model}-{p.number:02d}.txt", folders.prompt(folder, model))
            dealt[model].append({"packet": p.number, "text": p.text, "signs": p.back,
                                 "folder": folder.resolve().as_posix(), "input_sha256": hash_inputs(folder)})
    _store(RESULTS / "packets.json", {"texts": [packets.about(t) for t in made], "dealt": dealt})
    _store(RESULTS / "run.json", {"commit": commit, "salt": salt, "made": now(), "astra_effort": EFFORT,
                                  "cap_seconds": CAP_S, "calls_at_once": AT_ONCE})
    print(f"{len(made)} texts, folders below {base}")


def astra(name: str = "astra", dealt_to: str = "astra") -> None:
    """Every call that has not been made. Four at once. codex_call alone decides on a second try."""
    waiting = [x for x in _read("packets.json")["dealt"][dealt_to]
               if not score.ended(score.place(RESULTS, name, x["packet"]))]
    if broken := [str(at) for x in waiting if (at := score.place(RESULTS, name, x["packet"])).exists()]:
        raise RuntimeError(f"interrupted packets: {broken}. Rename each folder to NN-broken, say so in findings.md, "
                           "and start again")
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for call in [pool.submit(ask_astra, f"f-{name}-{x['packet']:02d}-1", Path(x["folder"]),
                                 score.place(RESULTS, name, x["packet"])) for x in waiting]:
            call.result()


def take_fable(number: int, transcript: Path) -> str:
    """Audit and record one call that was run as a Claude agent."""
    row = next(x for x in _read("packets.json")["dealt"]["fable"] if x["packet"] == number)
    folder, out = Path(row["folder"]), score.place(RESULTS, "fable", number)
    if hash_inputs(folder) != row["input_sha256"]:
        raise RuntimeError("the input folder is not as it was made")
    if score.ended(out):
        raise RuntimeError("the tries of this packet have ended")
    attempt = len(score.records(out)) + 1
    out.mkdir(parents=True, exist_ok=True)
    copy = out / f"f-fable-{number:02d}.fable.{attempt}.transcript.jsonl"
    shutil.copyfile(transcript, copy)
    times = [t for x in copy.read_text(encoding="utf-8").splitlines() if x.strip()
             if isinstance(t := json.loads(x).get("timestamp"), str)]
    prompt = (RESULTS / "prompts" / f"fable-{number:02d}.txt").read_text(encoding="utf-8")
    record = CallRecord(f"f-fable-{number:02d}", attempt, "fable", FABLE, sha256(prompt.encode()).hexdigest(),
                        row["input_sha256"], min(times, default=now()), max(times, default=now()))
    got = finish(record, out, copy, None, folders.REPLY, allow=folder, request=prompt)
    return f"{record.run_id}: {got.record.outcome} {got.record.faults}"


def _scored(results: Path, sets: Mapping[str, str],
            parked: Mapping[str, str]) -> tuple[dict[str, Any], dict[str, list[packets.Packet]]]:
    """"sets": the name of each set of calls, and the model that its packets were dealt to."""
    run, stored = (json.loads((results / x).read_text(encoding="utf-8")) for x in ("run.json", "packets.json"))
    made = packets.texts(run["salt"])
    dealt = {name: packets.packets(run["salt"], m, made) for name, m in sets.items()}
    for name, m in sets.items():
        if [p.back for p in dealt[name]] != [x["signs"] for x in stored["dealt"][m]]:
            raise RuntimeError("the packets that the salt gives are not the stored ones")
    return json.loads(json.dumps(score.report(results, made, dealt, parked))), dealt


def _set_at(folder: Path) -> tuple[Path, dict[str, str], dict[str, str]]:
    """The folder of the packets, the sets and the parked models of the report that stands in "folder"."""
    return (folder.parent, {SECOND: "fable"}, {}) if folder.name == SECOND else (
        folder, {m: m for m in packets.MODELS}, PARKED)


def replay(folder: Path) -> tuple[dict[str, Any], list[str]]:
    """The counts from the stored replies, and every difference from the stored report or from what was to be asked."""
    results, sets, parked = _set_at(folder)
    found, _ = _scored(results, sets, parked)
    stored = json.loads((folder / "report.json").read_text(encoding="utf-8"))
    if "fable" in parked and stored.get("models", {}).get("fable") == OLD_FABLE:
        stored["models"]["fable"] = {"parked": parked["fable"]}
    wrong = differences(stored, found)
    return found, wrong + other_calls(results, {k: m for k, m in sets.items() if k not in parked}, folder)


def other_calls(results: Path, sets: Mapping[str, str], to: Path) -> list[str]:
    """Calls that are not about their packet, or that a rule of the tries does not allow. Scores do not show them.

    Each call has to have the name, the model, the question and the input files of its packet. A failed audit ends the
    packet, so no try may come after it. calls.jsonl of the set holds the same records."""
    dealt = json.loads((results / "packets.json").read_text(encoding="utf-8"))["dealt"]
    out, every = [], []
    for name, m in sets.items():
        for x in dealt[m]:
            n = x["packet"]
            rows = score.records(score.place(results, name, n))
            every += rows
            asked = sha256(folders.prompt_at(x["folder"], "astra").encode()).hexdigest()
            # The call log records the actual question. Only the release copy can be rebuilt here.
            if "astra_brief" in x:
                brief = x["astra_brief"]
                request = score.place(results, name, n) / f"f-{name}-{n:02d}-1.astra.1.request.txt"
                if (brief["released_sha256"] != asked or request.is_symlink() or not request.is_file()
                        or sha256(request.read_bytes()).hexdigest() != asked):
                    out.append(f"{name}, packet {n}: released brief_sha256 does not match the packet and request")
                asked = brief["original_sha256"]
            wanted = {"run_id": f"f-{name}-{n:02d}-1", "role": "astra", "model": ASTRA, "brief_sha256": asked,
                      "input_sha256": x["input_sha256"]}
            out += [f"{name}, packet {n}: {k} is not the one of the packet" for k, v in wanted.items()
                    if any(row.get(k) != v for row in rows)]
            if any(row["outcome"] != "failed" for row in rows[:-1]) or len(rows) > score.ATTEMPTS:
                out.append(f"{name}, packet {n}: a try that the rule does not allow")
    copy = [json.loads(x) for x in (to / "calls.jsonl").read_text(encoding="utf-8").splitlines()]
    return out + ([] if copy == every else ["calls.jsonl does not hold the records of the packets"])


def score_all(to: Path) -> int:
    """A stored report is compared and never written over; 1 when the numbers differ from it."""
    at = to / "report.json"
    if at.exists():
        changed = replay(to)[1]
        print("\n".join(changed) or "the same as the stored report")
        return 1 if changed else 0
    results, sets, parked = _set_at(to)
    found, dealt = _scored(results, sets, parked)
    calls = [x for m in sets for p in dealt[m] for x in score.records(score.place(results, m, p.number))]
    write_text(to / "calls.jsonl", "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in calls))
    _store(at, found)
    print(json.dumps({m: x.get("counts", x) for m, x in found["models"].items()}, indent=1))
    return 0


def main(args: Sequence[str]) -> int:
    match list(args):
        case ["pilot", base, number]:
            pilot(Path(base) / number, int(number))
        case ["prepare", base]:
            prepare(Path(base))
        case ["astra"]:
            astra()
        case ["astra-2"]:
            astra(SECOND, "fable")
        case ["fable", number, transcript]:
            print(take_fable(int(number), Path(transcript)))
        case ["score"]:
            return score_all(RESULTS)
        case ["score-2"]:
            return score_all(RESULTS / SECOND)
        case _:
            print(__doc__)
            return 2
    return 0

