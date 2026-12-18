"""Run two artificial sessions from masked stand-ins to a result in a temp folder."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from arena.core.files import sha256, write_text
from arena.core.ivtff import Line, Page
from arena.models import CallRecord, finish, hash_inputs, now
from routes.d.inventory import calls, steps
from routes.d.match import cards, mapping, pipeline, report, session, stats
from routes.d.match.common import load, save


def fake_call(job: calls.Job, out: Path, inputs: Path, forbidden: bool = False) -> None:
    folder = inputs / job.run_id
    folder.mkdir(parents=True)
    images = job.fill(folder)
    who = job.run_id.split("-")[1]
    m = load(out / f"{who}.json")
    call = next(c for c in m["calls"] if c["run"] == job.run_id)
    aliases = m["aliases"]

    def chosen(x: str, y: str) -> bool:
        return {aliases[x], aliases[y]} in ({"aa0", "bb0"}, {"pp0", "tt0"})

    rows = [{"x": x, "matches": [y for y in ys if chosen(x, y)]} for x, ys in call["allowed"].items()]
    reply = json.dumps({"rows": rows, "complete": True})
    stem = f"{job.run_id}.{job.role}.1"
    log = out / f"{stem}.transcript.jsonl"
    events: list[dict[str, Any]] = [{"type": "thread.started", "thread_id": job.run_id}, {"type": "turn.started"}]
    if forbidden:
        events.append({"type": "item.completed", "item": {"type": "command_execution", "command": "cat ../x.txt"}})
    events += [{"type": "item.completed", "item": {"type": "agent_message", "text": reply}},
               {"type": "turn.completed"}]
    write_text(log, "".join(json.dumps(e) + "\n" for e in events))
    write_text(out / f"{stem}.request.txt", job.prompt)
    write_text(out / f"{stem}.reply.txt", reply)
    record = CallRecord(job.run_id, 1, job.role, calls.MODEL, steps.digest(job.prompt), hash_inputs(folder), now(),
                        now(), attachments=images, reply=f"{stem}.reply.txt")
    finish(record, out, log, reply, job.schema, allow=folder, request=job.prompt, cwd=str(folder))


def setup(tmp: Path, monkeypatch: pytest.MonkeyPatch, forbidden: bool = False) -> Path:
    out = tmp / "d2"
    out.mkdir()
    rows: dict[str, Any] = {}
    pages = []
    usable = {}
    for prefix, kind, section, size in [("aa", "figure", "Z", 5), ("bb", "figure", "Z", 5),
                                        ("cc", "figure", "Z", 5), ("pp", "plant_part", "P", 5),
                                        ("tt", "plant", "H", 2)]:
        page = Page(prefix, {"H": "1", "I": section})
        pages.append(page)
        for j in range(size):
            k = prefix + str(j)
            name = f"{k}.png"
            Image.new("RGB", (100, 160), (0, j, 120)).save(tmp / name)
            usable[k] = {"file": name, "sha256": sha256(tmp / name), "kind": kind}
            rows[k] = {"kind": kind, "page": prefix, "object": k, "sheet": prefix, "section": section, "hand": "1",
                       "locus": None if section == "H" else f"{prefix}.{j}", "label_issue": None,
                       "page_words": 2, "sign": prefix if kind == "figure" else None,
                       "state": "no label" if section == "H" else "labelled"}
            page.lines.append(Line(prefix, str(j), "@", {"Z": "Lz", "P": "Lf", "H": "P0"}[section], chr(97 + j) * 4))
    pages += [Page("donor", {"H": "2"}, [Line("donor", str(i), "@", "Lf", chr(107 + i) * 4) for i in range(9)]),
              Page("other", {"H": "2"}, [Line("other", "1", "@", "P0", "xxxx.kkkk")])]
    monkeypatch.setattr(mapping, "catalog", lambda: (pages, {p.name: p.name for p in pages}))
    monkeypatch.setattr(pipeline, "committed", lambda *_: None)
    save(out / "map.json", {"crops": rows, "counts": {}})
    offered = mapping.offer(rows)
    save(out / "offered.json", offered)
    write_text(out / "README.md", "Artificial exercise.\n")
    for who in ("m1", "m2"):
        m = cards.prepare(who, tmp / who, rows, offered, tmp, usable)
        save(out / f"{who}.json", m)
        for job in session.jobs(tmp, who, m):
            fake_call(job, out, tmp / "jobs", forbidden)
    return out


def test_failed_audit_voids_the_session(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = setup(tmp_path, monkeypatch, True)
    with pytest.raises(ValueError, match="audit"):
        pipeline.collect(out, tmp_path)
    assert not (out / "matches-m1.json").exists()


@pytest.mark.parametrize(("pairs", "count"), [
    ([], 0), ([("a", "b")], 0), ([("a", "c"), ("c", "b")], 1), ([("c", "d")], 2),
])
def test_unclear_objects_in_shared_pairs(pairs: list[tuple[str, str]], count: int) -> None:
    rows = {x: {"state": "unclear" if x in "cd" else "labelled"} for x in "abcd"}
    groups = {"M1": stats.Groups([], []), "M2": stats.Groups([], [])}
    result = stats.evaluate({}, groups, {}, {}, 7)
    result.update(matches=pairs, counts={}, votes={"M1": {}, "M2": {}})
    text = report.findings(result, {"M1": [], "M2": []}, rows)
    assert f"Both sessions named {len(pairs)} pairs." in text
    assert f"Distinct unclear objects in these pairs — {count}." in text
    assert ("None." in text) == (not pairs)


def check_limits(text: str) -> None:
    assert "same model (Astra)" in text and "same pictures" in text
    assert "other names" in text and "another order" in text
    assert "chance" in text and "shared error" in text
    assert "Astra also built the code" in text and "Codex reviewer" in text
    assert "named by neither session" in text and "judged different" in text
    assert "share a sign" in text and "not independent" in text
    assert "cuts of one drawing" in text and "across drawings" in text


def test_report_shows_one_assignment_mean_and_no_p() -> None:
    rows = {"a": {"page": "a", "section": "P", "hand": "1", "state": "labelled"},
            "b": {"page": "b", "state": "no label"}, "c": {"page": "c", "state": "no label"}}
    groups = {"M1": stats.Groups([], []), "M2": stats.Groups([("a", "b")], [("a", "c")])}
    result = stats.evaluate(rows, groups, {"a": "abcd"}, {"b": ["abcd"], "c": ["zzzz"]}, 7)
    result.update(matches=[("a", "b")], counts={}, votes={"M1": {}, "M2": {}})
    text = report.findings(result, {"M1": [], "M2": []}, rows)
    assert "Difference 1. Null mean 1." in text and "Corrected p =" not in text


def test_chain_and_lock(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = setup(tmp_path, monkeypatch)
    pipeline.collect(out, tmp_path)
    path = out / "matches-m1.json"
    assert load(path)["pairs"] == [["aa0", "bb0"], ["pp0", "tt0"]]
    with pytest.raises(ValueError, match="pre_join"):
        pipeline.join(out)
    pipeline.freeze(out, tmp_path)
    lock = out / "pre_join.json"
    frozen = lock.read_bytes()
    save(lock, {**load(lock), "seed_sha256": "wrong"})
    with pytest.raises(ValueError, match="seeds"):
        pipeline.simulate(out)
    lock.write_bytes(frozen)
    with pytest.raises(ValueError, match="power"):
        pipeline.join(out)
    pipeline.simulate(out)
    power = load(out / "power.json")
    for m in ("M1", "M2"):
        assert [r["wanted"] for r in power[m]] == [0, 10, 25, 50]
        assert all(r["runs"] == 200 for r in power[m])
    original = path.read_bytes()
    save(path, {"pairs": []})
    with pytest.raises(ValueError, match="matches-m1"):
        pipeline.join(out)
    assert not (out / "findings.md").exists()
    path.write_bytes(original)
    pipeline.join(out)
    text = (out / "findings.md").read_text(encoding="utf-8")
    check_limits(text)
    assert "Least" in text and "Mean" in text and "Most" in text
    assert "100.00%" in text
    assert load(out / "test.json")["M1"]["assignments"] == 120 ** 3
    assert load(out / "test.json")["votes"]["M1"]["both"] == 1
    with pytest.raises((ValueError, FileExistsError)):
        pipeline.join(out)


def test_no_pairs_in_both_measures(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = setup(tmp_path, monkeypatch)
    doc = load(out / "map.json")
    for r in doc["crops"].values():
        r.update(locus=None, state="unclear")
    save(out / "map.json", doc)
    pipeline.collect(out, tmp_path)
    pipeline.freeze(out, tmp_path)
    pipeline.simulate(out)
    pipeline.join(out)
    assert load(out / "test.json")["result"] == "too few pairs"
    text = (out / "findings.md").read_text(encoding="utf-8")
    check_limits(text)
    assert "not possible" in text
    assert load(out / "power.json")["M2"][0]["untestable"] == 200
