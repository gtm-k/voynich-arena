from __future__ import annotations

import json
from pathlib import Path

import pytest

from arena.__main__ import main


def test_audit_command(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rows = [{"type": "thread.started"}, {"type": "turn.started"},
            {"type": "item.completed", "item": {"type": "agent_message", "text": "x"}}, {"type": "turn.completed"}]
    good, bad = tmp_path / "good.jsonl", tmp_path / "bad.jsonl"
    good.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    bad.write_text("", encoding="utf-8")
    (tmp_path / "request.txt").write_text("do it", encoding="utf-8")
    ask = ["--request", str(tmp_path / "request.txt")]
    assert main(["audit", str(good), "--deny", *ask]) == 0
    assert main(["audit", str(good), "--deny"]) == 1
    assert main(["audit", str(bad), "--allow", str(tmp_path), *ask]) == 1
    assert "empty" in capsys.readouterr().out


def test_verify_command() -> None:
    assert main(["verify"]) == 0


def test_audit_command_without_a_working_folder(tmp_path: Path) -> None:
    item = {"type": "command_execution", "command": "pdftotext *.pdf"}
    rows = [{"type": "thread.started"}, {"type": "turn.started"}, {"type": "item.completed", "item": item},
            {"type": "item.completed", "item": {"type": "agent_message", "text": "x"}}, {"type": "turn.completed"}]
    path = tmp_path / "t.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    assert main(["audit", str(path), "--deny", "--request", str(path)]) == 1
