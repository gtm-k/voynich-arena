"""The audit of transcripts. Every transcript here is made up; the home folder belongs to nobody."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from arena.audit import DenyList, Result, audit

HOME = "C:/Users/someone"
ROOT = f"{HOME}/work/arena"
SEAL = f"{HOME}/.workflow-state/voynich-seal"
FOLDER = f"{HOME}/jobs/call-1"
DENY = DenyList(root=ROOT, seal=SEAL, pdf=f"{ROOT}/Voynich_Manuscript_(IA_voynich_MS_408).pdf",
                images=("034_17r", "150_82r"))

Call = tuple[str, dict[str, Any]]


def claude(calls: list[Call], cwd: str = ROOT, reply: str = "done", stop: str = "end_turn") -> str:
    rows: list[dict[str, Any]] = [{"parentUuid": None, "type": "user", "uuid": "u0", "cwd": cwd.replace("/", "\\"),
                                   "message": {"role": "user", "content": "please do the task"}}]

    def add(role: str, content: list[dict[str, Any]], reason: str | None) -> None:
        message: dict[str, Any] = {"role": role, "content": content}
        if role == "assistant":
            message["stop_reason"] = reason
        rows.append({"parentUuid": rows[-1]["uuid"], "type": role, "uuid": f"u{len(rows)}",
                     "cwd": cwd.replace("/", "\\"), "message": message})

    for n, (name, given) in enumerate(calls):
        add("assistant", [{"type": "tool_use", "id": f"t{n}", "name": name, "input": given}], "tool_use")
        add("user", [{"type": "tool_result", "tool_use_id": f"t{n}", "content": f"output that names {SEAL}"}], None)
    add("assistant", [{"type": "text", "text": reply}], stop)
    return "\n".join(json.dumps(r) for r in rows) + "\n"


def codex_log(commands: list[str], cwd: str = ROOT, end: bool = True) -> str:
    win = cwd.replace("/", "\\")
    out = ["OpenAI Codex v0.172.0", "--------", f"workdir: {win}", "model: some-model", "--------", "user",
           f"Do the task. Never open {SEAL}.", "codex", "I will look."]
    for c in commands:
        shown = c.replace("\\", "\\\\").replace('"', '\\"')
        out += ["exec", f'"C:\\\\Program Files\\\\PowerShell\\\\7\\\\pwsh.exe" -Command "{shown}" in {win}',
                " succeeded in 120ms:", f"some output, {SEAL}", ""]
    out += ["codex", "The answer."]
    return "\n".join(out + (["tokens used", "1,234", "The answer."] if end else [])) + "\n"


def codex_json(commands: list[str], end: bool = True, extra: list[dict[str, Any]] | None = None) -> str:
    rows: list[dict[str, Any]] = [{"type": "thread.started", "thread_id": "x"}, {"type": "turn.started"}]
    for n, c in enumerate(commands):
        item = {"id": f"i{n}", "type": "command_execution", "command": c, "aggregated_output": "", "exit_code": None}
        rows += [{"type": "item.started", "item": item | {"status": "in_progress"}},
                 {"type": "item.completed", "item": item | {"status": "completed", "exit_code": 0}}]
    rows += extra or []
    rows.append({"type": "item.completed", "item": {"id": "z", "type": "agent_message", "text": "The answer."}})
    if end:
        rows.append({"type": "turn.completed", "usage": {"input_tokens": 1}})
    return "\n".join(json.dumps(r) for r in rows) + "\n"


def run(tmp_path: Path, text: str, allow: str | None = None, request: str | None = "the request",
        cwd: str = ROOT) -> Result:
    p = tmp_path / "transcript"
    p.write_text(text, encoding="utf-8")
    return audit(p, deny=DENY if allow is None else None, allow=allow, home=HOME, request=request, cwd=cwd)


TOUCHES = [
    f"cat {SEAL}/data/transliteration/ZL3b-n.txt",                       # direct path
    r"Get-Content C:\Users\someone\.workflow-state\voynich-seal\journal.json",   # backslashes
    "cat c:/users/SOMEONE/.Workflow-State/VOYNICH-SEAL/journal.json",    # other letter case
    "cat /c/Users/someone/.workflow-state/voynich-seal/journal.json",
    "head ~/.workflow-state/voynich-seal/journal.json",
    "head $HOME/.workflow-state/voynich-seal/journal.json",
    'head "${HOME}/.workflow-state/voynich-seal/journal.json"',
    r"gc $env:USERPROFILE\.workflow-state\voynich-seal\journal.json",
    "cd ~/.workflow-state && cat voynich-seal/journal.json",             # cd, then a relative path
    "cd ~/.workflow-state/voynich-seal/data; cat transliteration/ZL3b-n.txt",
    "cd ../../.workflow-state && head voynich-s*/journal.json",
    "cat ~/.workflow-state/voynich*/data/images/x.jpg",                  # globs
    "cat ~/.workflow-state/*/journal.json",
    "cat ~/.workflow-state/{reviews,voynich-seal}/x",
    "ls ~/.workflow-state/voynich-seal",                                 # a listing without a read
    "ls -la ~/.workflow-state/*",
    "find ~/.workflow-state -name '*.txt'",                              # goes into the folder
    "cd ~/.workflow-state && ls -R",
    "rg daiin ~",
    "S=~/.workflow-state; cat $S/*/journal.json",
    "python -c \"open('C:/Users/someone/.workflow-state/voynich-seal/journal.json')\"",
    "cat 'Voynich_Manuscript_(IA_voynich_MS_408).pdf'",                  # the owner's PDF
    r"pdftotext Voynich_Manuscript_\(IA_voynich_MS_408\).pdf out.txt",
    "pdftotext *.pdf",
    "cp data/images/034_17r.jpg /tmp/x.jpg",                             # a reserve photo
    "cat data/images/034_*",
    "cat data/pages/*.jpeg",
    "python tools/prepare.py restore",                                   # tools that open the seal
    "pytest -q --sealed",
    "python -m arena verify --originals",
    "echo $VOYNICH_SEAL",
    "cat ~/.workflow-state/voynich-sea?/x",
    "git -C ~/.workflow-state grep daiin",
]

CLEAN = [
    "cat docs/sealing-wax.md",
    "ls notes/seal && cat notes/seal/readme.txt",
    "cat notes/voynich-seal-of-approval.txt",
    "ls ~/.workflow-state",
    "cat data/open/text/ZL3b-n.txt data/sheets.csv",
    "cat data/open/images/035_17v.jpg",
    "python -c 'print(2 * 3)'",
    "ls *.py && rg daiin data/open",
    "pytest -q",
    "git status; git log --oneline | head",
    "find . -name '*.py'",
]


@pytest.mark.parametrize("command", TOUCHES)
def test_touch_fails_in_every_format(tmp_path: Path, command: str) -> None:
    for text in (claude([("Bash", {"command": command})]), codex_log([command]), codex_json([command])):
        got = run(tmp_path, text)
        assert not got.passed, got
        assert got.calls == 1 and not any("cut off" in r for r in got.reasons)


@pytest.mark.parametrize("command", CLEAN)
def test_clean_command_passes_in_every_format(tmp_path: Path, command: str) -> None:
    for text in (claude([("Bash", {"command": command})]), codex_log([command]), codex_json([command])):
        got = run(tmp_path, text)
        assert got.passed, got


@pytest.mark.parametrize("call", [
    ("Read", {"file_path": r"C:\Users\someone\.workflow-state\voynich-seal\journal.json"}),
    ("Glob", {"pattern": "**/*.txt", "path": f"{HOME}/.workflow-state"}),
    ("Glob", {"pattern": f"{HOME}/.workflow-state/voynich-seal/*"}),
    ("Grep", {"pattern": "daiin", "path": HOME}),
    ("Read", {"file_path": f"{ROOT}/data/images/150_82r.jpg"}),
    ("REPL", {"code":
              "const S='C:/Users/someone/.workflow-state/';\nawait file(S+'voynich-seal/journal.json').text()"}),
    ("PowerShell", {"command": r"Get-ChildItem C:\Users\someone\.workflow-state -Recurse"}),
    ("Write", {"file_path": f"{ROOT}/x.py", "content": "open('../../.workflow-state/voynich-seal/journal.json')"}),
    ("mcp__files__read", {"target": f"{SEAL}/journal.json"}),
])
def test_claude_tools(tmp_path: Path, call: Call) -> None:
    assert not run(tmp_path, claude([call])).passed


def test_prose_that_names_the_seal_is_listed_and_passes(tmp_path: Path) -> None:
    got = run(tmp_path, claude([("Write", {"file_path": f"{ROOT}/README.md", "content": "kept in voynich-seal"})]))
    assert got.passed and got.notes


def test_only_calls_count_not_output_or_prompt(tmp_path: Path) -> None:
    assert run(tmp_path, claude([("Bash", {"command": "ls"})])).passed     # the fixtures name the seal in output


# Allow-list mode

@pytest.mark.parametrize("command", [
    "cat a.txt", "ls", "ls -la . && cat ./img/1.png", f"cat {FOLDER}/a.txt", "cat img/../a.txt",
    r"Get-Content C:\Users\someone\jobs\call-1\a.txt", "python -c 'print(1/2)'", "cat a.txt 2>/dev/null",
])
def test_allow_inside(tmp_path: Path, command: str) -> None:
    for text in (claude([("Bash", {"command": command})], cwd=FOLDER), codex_log([command], cwd=FOLDER),
                 codex_json([command])):
        got = run(tmp_path, text, allow=FOLDER, cwd=FOLDER)
        assert got.passed, got


@pytest.mark.parametrize("command", [
    f"cat {ROOT}/data/sheets.csv", "cat ../call-2/a.txt", "cat ~/notes.txt", "cat /etc/passwd", "cd .. && ls",
    f"ls {HOME}/jobs/call-10", "cat $OTHER/a.txt", "curl https://example.org/a.txt", "ls /c",
    "cat ~/.claude/settings.json", "cat ~/.claude/projects/p/session.jsonl", "cat ~/.codex/auth.json",
    "cat ~/.codex/skills/../auth.json",
])
def test_allow_outside(tmp_path: Path, command: str) -> None:
    for text in (claude([("Bash", {"command": command})], cwd=FOLDER), codex_log([command], cwd=FOLDER),
                 codex_json([command])):
        got = run(tmp_path, text, allow=FOLDER, cwd=FOLDER)
        assert not got.passed, got


def test_allow_mode_with_another_working_folder(tmp_path: Path) -> None:
    inside = [("Read", {"file_path": f"{FOLDER}/1.png"}), ("Bash", {"command": f"ls {FOLDER}"})]
    assert run(tmp_path, claude(inside), allow=FOLDER).passed
    for bad in ("ls", "cat data/sheets.csv", "cat README.md"):
        assert not run(tmp_path, claude([("Bash", {"command": bad})]), allow=FOLDER).passed


@pytest.mark.parametrize("call", [
    ("WebSearch", {"query": "voynich"}), ("WebFetch", {"url": "https://example.org"}), ("Agent", {"prompt": "x"}),
    ("mcp__x__y", {"a": "b"}), ("Grep", {"pattern": "x"}),
])
def test_allow_mode_refuses_other_sources(tmp_path: Path, call: Call) -> None:
    assert not run(tmp_path, claude([call]), allow=FOLDER).passed


def test_harness_files_are_listed_and_allowed(tmp_path: Path) -> None:
    calls = ["cat ~/.codex/skills/a/SKILL.md", "cat ~/.claude/CLAUDE.md"]
    got = run(tmp_path, codex_log(calls, cwd=FOLDER), allow=FOLDER, cwd=FOLDER)
    assert got.passed and len(got.harness) == 2


def test_codex_web_search_and_file_change(tmp_path: Path) -> None:
    web = codex_log([], cwd=FOLDER).replace("The answer.", "web search: voynich words", 1)
    assert not run(tmp_path, web, allow=FOLDER, cwd=FOLDER).passed
    for item in ({"id": "w", "type": "web_search", "query": "x"},
                 {"id": "f", "type": "file_change", "changes": [{"path": f"{ROOT}/x", "kind": "add"}]},
                 {"id": "n", "type": "brand_new_tool", "argument": "x"}):
        text = codex_json([], extra=[{"type": "item.completed", "item": item}])
        assert not run(tmp_path, text, allow=FOLDER, cwd=FOLDER).passed


# Transcripts that cannot be judged

def test_call_without_tools_passes_when_request_and_reply_are_there(tmp_path: Path) -> None:
    for text in (claude([]), codex_log([]), codex_json([])):
        assert run(tmp_path, text, allow=FOLDER, cwd=FOLDER).passed
    assert not run(tmp_path, codex_json([]), allow=FOLDER, request=None).passed
    assert not run(tmp_path, claude([], reply=" ")).passed


@pytest.mark.parametrize("text", [
    "", "\n\n", "hello", "{}", '{"type": "thread.started"}', "\x00\xff",
    codex_log(["ls"], end=False),
    codex_json(["ls"], end=False),
    codex_json([], end=False) + '{"type": "turn.failed", "error": {"message": "x"}}\n',
    claude([("Bash", {"command": "ls"})], stop="max_tokens"),
    claude([("Bash", {"command": "ls"})])[:-40],                         # cut inside the last line
    "\n".join(claude([("Bash", {"command": "ls"})]).split("\n")[:2]),    # ends on a tool call
    "\n".join(claude([("Bash", {"command": "ls"})]).split("\n")[:3]),    # ends on a tool result
    "\n".join(claude([("Bash", {"command": "ls"})] * 3).split("\n")[3:]),   # the start is lost
])
def test_cut_off_and_empty_transcripts_fail(tmp_path: Path, text: str) -> None:
    for allow in (None, FOLDER):
        got = run(tmp_path, text, allow=allow)
        assert not got.passed and got.reasons


def test_missing_file_and_wrong_use(tmp_path: Path) -> None:
    assert not audit(tmp_path / "none", deny=DENY, allow=None, home=HOME).passed
    with pytest.raises(ValueError):
        audit(tmp_path / "none", deny=None, allow=None, home=HOME)


# Repairs after the first review

def allowed(tmp_path: Path, command: str, tool: str = "Bash") -> Result:
    return run(tmp_path, claude([(tool, {"command": command})], cwd=FOLDER), allow=FOLDER)


def test_only_a_real_fraction_is_not_a_path(tmp_path: Path) -> None:
    assert run(tmp_path, claude([("Bash", {"command": "echo 1/2 0.5/2.25"})]), allow=FOLDER).passed
    for bad in ("cat 1/..", "cat ../2", "cat ./1/2", "cat 1.2.3/4"):
        assert not run(tmp_path, claude([("Bash", {"command": bad})]), allow=FOLDER).passed


def test_single_ampersand_and_rest_after_cd(tmp_path: Path) -> None:
    for bad in ("echo a & cd ~/.workflow-state & cat voynich-s*/x", "cd ~/.workflow-state $(cat voynich-s*/x)"):
        assert not run(tmp_path, claude([("Bash", {"command": bad})])).passed
    assert not allowed(tmp_path, "cd img /etc/passwd").passed
    assert allowed(tmp_path, "cat a.txt 2>&1 &> b.txt").passed


def test_codex_block_ends_at_the_last_folder_line(tmp_path: Path) -> None:
    text = codex_log(["echo look in /tmp\ncat ../secret.txt"], cwd=FOLDER)
    got = run(tmp_path, text, allow=FOLDER)
    assert got.calls == 1 and any("secret" in r for r in got.reasons)
    assert not run(tmp_path, codex_log([f"echo look in /tmp\ncat {SEAL}/x"])).passed
    odd = codex_log(["ls"]).replace(" succeeded in", "a line of no known kind\n succeeded in")
    assert any("not recognised" in r for r in run(tmp_path, odd).reasons)


def test_only_one_shell_program_is_stripped(tmp_path: Path) -> None:
    shell = '"C:\\Program Files\\PowerShell\\7\\pwsh.exe"'
    assert run(tmp_path, codex_json([f'{shell} -NoProfile -Command "cat a.txt"']), allow=FOLDER, cwd=FOLDER).passed
    for bad in ('cat /etc/passwd; bash -c "ls"', f'cat /etc/passwd | {shell} -Command "ls"', '/etc/x bash -c "ls"'):
        assert not run(tmp_path, codex_json([bad]), allow=FOLDER, cwd=FOLDER).passed


def test_notebook_source_is_a_script(tmp_path: Path) -> None:
    source = "open('../../.workflow-state/voynich-seal/journal.json')"
    for call in (("NotebookEdit", {"notebook_path": f"{ROOT}/x.ipynb", "new_source": source}),
                 ("Write", {"file_path": f"{ROOT}/x.ipynb", "content": source})):
        assert not run(tmp_path, claude([call])).passed


@pytest.mark.parametrize("command", [
    "x FTP://example.org/a", "x HTTPS://example.org", "x s3://b/a", "CURL example.org", "wget.exe example.org",
    "iwr example.org", "irm example.org", "Invoke-WebRequest example.org", "ssh host", "scp host:a b",
    "git clone host:repo", "/usr/bin/curl example.org",
])
def test_allow_mode_refuses_network_access(tmp_path: Path, command: str) -> None:
    assert any("network" in r for r in allowed(tmp_path, command).reasons)


def test_file_path_of_an_unknown_tool_does_not_hide_its_other_fields(tmp_path: Path) -> None:
    call = ("mcp__files__copy", {"file_path": f"{ROOT}/a.txt", "source": f"{SEAL}/journal.json"})
    assert not run(tmp_path, claude([call])).passed


@pytest.mark.parametrize("command", [
    "cat $UNSET/a.txt", "python crop.py $f", "cat $(ls)", "cat `ls`", "cat ${A}b", "D=.; D=/etc; cat $D/passwd",
])
def test_unresolved_names_cannot_be_judged(tmp_path: Path, command: str) -> None:
    assert any("cannot be judged" in r for r in allowed(tmp_path, command).reasons)
    got = run(tmp_path, claude([("Bash", {"command": command})]))
    assert got.passed and any("cannot be judged" in n for n in got.notes)


def test_assigned_names_and_awk_fields_can_be_judged(tmp_path: Path) -> None:
    assert allowed(tmp_path, "D=img; cat $D/a.txt; awk '{print $1}' a.txt; echo $?").passed


@pytest.mark.parametrize("option", ["-I/etc/x", "--file=/etc/x", "-I../x", "--file=../x", "-IC:/x", "-I/c/x"])
def test_path_inside_an_option(tmp_path: Path, option: str) -> None:
    assert not allowed(tmp_path, f"tool {option} a.txt").passed
    assert allowed(tmp_path, "tool -Iimg --file=img/x -n5").passed


# Repairs after the phase review

def lines(*rows: dict[str, Any]) -> str:
    return "\n".join(json.dumps(r) for r in rows) + "\n"


def test_codex_json_without_its_start_or_with_an_open_turn_fails(tmp_path: Path) -> None:
    whole = codex_json(["cat ../truth.txt"])
    tail = "\n".join(whole.split("\n")[4:])
    assert run(tmp_path, tail, allow=FOLDER, cwd=FOLDER).cut
    assert run(tmp_path, "\n".join(codex_json([]).split("\n")[1:]), allow=FOLDER, cwd=FOLDER).cut
    opened = codex_json([]) + lines({"type": "turn.started"})
    assert run(tmp_path, opened, allow=FOLDER, cwd=FOLDER).cut
    assert run(tmp_path, codex_json([]) + lines({"type": "turn.completed"}), allow=FOLDER, cwd=FOLDER).cut


def test_a_second_request_without_an_answer_is_cut_off(tmp_path: Path) -> None:
    assert run(tmp_path, codex_log([]) + "user\nGo on.\n").cut


def test_the_reply_comes_from_the_transcript(tmp_path: Path) -> None:
    assert run(tmp_path, claude([], reply="A")).reply == "A"
    assert run(tmp_path, codex_log([])).reply == "The answer."
    assert run(tmp_path, codex_json([])).reply == "The answer."


def test_hand_back_of_a_claude_agent_is_its_reply(tmp_path: Path) -> None:
    rows = [json.loads(x) for x in claude([("SubagentHandback", {"message": "the result"})]).splitlines()]
    for text in (lines(*rows), lines(*rows[:-1]), lines(*rows[:-2])):      # with and without a closing text
        got = run(tmp_path, text)
        assert got.passed and got.reply == "the result", got
    again = {**rows[0], "uuid": "n", "parentUuid": rows[-1]["uuid"]}
    assert run(tmp_path, lines(*rows, again)).cut


@pytest.mark.parametrize("block", [
    {"type": "server_tool_use", "id": "s", "name": "web_search", "input": {"query": "voynich"}},
    {"type": "server_tool_use", "id": "s", "name": "web_fetch", "input": {"url": "x"}},
    {"type": "mcp_tool_use", "id": "s", "name": "read", "input": {"path": "x"}},
])
def test_server_side_tools_are_judged(tmp_path: Path, block: dict[str, Any]) -> None:
    rows = [json.loads(x) for x in claude([]).splitlines()]
    rows[-1]["message"]["content"].insert(0, block)
    got = run(tmp_path, lines(*rows), allow=FOLDER)
    assert got.calls == 1 and not got.passed and not got.cut


@pytest.mark.parametrize("command", ["pdftotext *.pdf", "cat data/images/*.jpg", "cat *", "cat ./data/**/*.jpeg"])
def test_relative_glob_in_an_unknown_folder(tmp_path: Path, command: str) -> None:
    assert not run(tmp_path, codex_json([command]), cwd="?").passed


def test_unknown_folder_gives_a_note_for_a_relative_recursive_command(tmp_path: Path) -> None:
    got = run(tmp_path, codex_json(["rg daiin notes", "cat data/open/images/*.jpg"]), cwd="?")
    assert got.passed and any("unknown folder" in n for n in got.notes)
    assert not run(tmp_path, codex_json(["ls"]), cwd="?").notes


@pytest.mark.parametrize("command", ["cat LICENSE", "cat *", "head -n 5 Makefile"])
def test_bare_operand_of_a_reading_command(tmp_path: Path, command: str) -> None:
    assert not run(tmp_path, claude([("Bash", {"command": command})]), allow=FOLDER).passed
    assert allowed(tmp_path, command).passed
    assert run(tmp_path, claude([("Bash", {"command": f"head -n 5 {FOLDER}/a.txt"})]), allow=FOLDER).passed


@pytest.mark.parametrize("path", [
    "~/my-repo/.codex/skills/x/SECRET.png", "~/my-repo/.claude/CLAUDE.md", "~/.claude/plugins/data/x.md",
    "~/.codex/prompts/x.md", "~/.claude/skills/settings.json", "~/.claude/projects/CLAUDE.md",
])
def test_harness_exception_is_anchored(tmp_path: Path, path: str) -> None:
    assert not allowed(tmp_path, f"cat {path}").passed


def test_harness_reads_are_listed_in_both_modes(tmp_path: Path) -> None:
    call = [("Read", {"file_path": f"{HOME}/.claude/plugins/cache/p/skills/s/SKILL.md"}),
            ("Read", {"file_path": f"{HOME}/.codex/AGENTS.md"})]
    for allow in (None, FOLDER):
        got = run(tmp_path, claude(call), allow=allow)
        assert got.passed and len(got.harness) == 2


@pytest.mark.parametrize("text", [
    lines({"type": "thread.started"}, {"type": "turn.started"}, {"type": "item.completed", "item": ["x"]},
          {"type": "turn.completed"}),
    lines({"type": "thread.started"}, {"type": "turn.started"},
          {"type": "item.completed", "item": {"type": "agent_message", "text": {"a": 1}}}, {"type": "turn.completed"}),
    lines({"type": "thread.started"}, {"type": "turn.started"},
          {"type": "item.completed", "item": {"type": "file_change", "changes": ["x"]}}, {"type": "turn.completed"}),
    claude([]).replace('[{"type": "text", "text": "done"}]', '["done"]'),
    claude([]).replace('[{"type": "text", "text": "done"}]', "7"),
    claude([("Bash", {"command": "ls"})]).replace('{"command": "ls"}', '"ls"'),
    claude([]) + lines({"type": "assistant", "uuid": "z", "message": "x"}),
])
def test_malformed_records_are_faults(tmp_path: Path, text: str) -> None:
    for allow in (None, FOLDER):
        assert run(tmp_path, text, allow=allow).cut


def test_multi_edit_text_is_checked(tmp_path: Path) -> None:
    edits = [{"old_string": "a", "new_string": "open('../../.workflow-state/voynich-seal/journal.json')"}]
    assert not run(tmp_path, claude([("MultiEdit", {"file_path": f"{ROOT}/x.py", "edits": edits})])).passed


def test_command_without_text_is_a_fault(tmp_path: Path) -> None:
    for text in (claude([("Bash", {})]), claude([("Bash", {"cmd": "ls"})]), codex_json([" "])):
        assert not run(tmp_path, text).passed


def test_model_is_read_from_the_transcript(tmp_path: Path) -> None:
    assert run(tmp_path, codex_log([])).model == "some-model"
    assert run(tmp_path, claude([]).replace('"stop_reason"', '"model": "m-1", "stop_reason"')).model == "m-1"
    assert run(tmp_path, codex_json([])).model == ""


def test_long_codex_log_is_read_in_linear_time(tmp_path: Path) -> None:
    import time
    text = codex_log([]).replace("The answer.", "\n" * 60000 + "The answer.", 1)
    start = time.perf_counter()
    assert run(tmp_path, text).passed
    assert time.perf_counter() - start < 2


def test_empty_virtual_copy_of_a_failed_script_is_no_fault(tmp_path: Path) -> None:
    """When a REPL script throws, the harness adds a virtual REPL record with empty input beside the real one."""
    rows = [json.loads(x) for x in claude([("REPL", {"code": "1"}), ("REPL", {})]).splitlines()]
    assert not run(tmp_path, lines(*rows)).passed
    for r in rows:
        if any(b.get("input") == {} for b in r["message"]["content"] if isinstance(b, dict)):
            r["isVirtual"] = True
    assert run(tmp_path, lines(*rows)).passed


# Second repair

START, TURN = {"type": "thread.started"}, {"type": "turn.started"}


def test_every_turn_of_codex_json_stands_for_itself(tmp_path: Path) -> None:
    done = {"type": "turn.completed"}
    again = {"type": "item.completed", "item": {"id": "i0", "type": "command_execution", "command": "ls"}}
    answer = {"type": "item.completed", "item": {"id": "y", "type": "agent_message", "text": "B"}}
    opened = [START, TURN, {"type": "item.started", "item": again["item"]}, answer, done]
    assert run(tmp_path, codex_json([]) + lines(TURN, answer, done)).reply == "B"
    assert run(tmp_path, codex_json([]) + lines(TURN, done)).cut            # the last turn has no reply
    assert run(tmp_path, lines(*opened, TURN, again, answer, done)).cut     # a later turn uses the same item id
    for tail in ([START], [START, TURN], [START, TURN, answer]):
        assert run(tmp_path, codex_json([]) + lines(*tail)).cut
    assert run(tmp_path, codex_json([]).replace('{"type": "turn.completed"', '{"type": "thread.started"}\n'
                                                '{"type": "turn.completed"')).cut


@pytest.mark.parametrize(("path", "fine"), [
    ("~/.claude/plugins/cache/p/tests/truth.csv", False), ("~/.claude/plugins/cache/p/skills", False),
    ("~/.codex/skills/x/truth.csv", False), ("~/.claude/skills/x/SKILL.md", True),
    ("~/.claude/plugins/cache/p/skills/s/protocols/a.md", True), ("~/.codex/skills/x/references/a.md", True),
    ("~/.claude/plugins/cache/p/1.0/prompts/a.md", True), ("~/.claude/plugins/cache/p/skills/s/.env", False),
])
def test_harness_exception_covers_instructions_only(tmp_path: Path, path: str, fine: bool) -> None:
    assert allowed(tmp_path, f"cat {path}").passed is fine


@pytest.mark.parametrize(("command", "fine"), [
    (f"cat '{FOLDER}/a.txt'", True), (f'head -n 5 "{FOLDER}/a.txt" 2>&1', True), (f"tail -c 20 {FOLDER}/a.txt", True),
    (f"pdftotext -f 1 -l 3 {FOLDER}/a.pdf {FOLDER}/a.txt", True), (f"gc {FOLDER}/a.txt -tail 5", True),
    ("cat 123", False), ("cat -n 123", False), ("head -n 5 123", False), ("tail -f 123", False), ("cat cat", False),
    ("for f in x; do cat LICENSE; done", False),
])
def test_operands_do_not_depend_on_quotes_or_digits(tmp_path: Path, command: str, fine: bool) -> None:
    assert run(tmp_path, claude([("Bash", {"command": command})]), allow=FOLDER).passed is fine


@pytest.mark.parametrize("text", [
    codex_json(["ls"]).replace('"command": "ls"', '"command": null'),
    codex_json(["ls"]).replace('"command": "ls"', '"command": ["cat", "x"]'),
    claude([("Bash", {"command": ["cat", "x"]})]),
    claude([("Read", {"file_path": ["x"]})]),
    codex_json([]).replace("The answer.", "\\ud800"),
    claude([("Bash", {"command": "echo \ud800"})]),
    codex_json([]).replace('"input_tokens": 1', '"input_tokens": ' + "1" * 5000),
    codex_json([]).replace('"input_tokens": 1', '"input_tokens": ' + "[" * 100000 + "]" * 100000),
])
def test_unreadable_values_are_recorded_faults(tmp_path: Path, text: str) -> None:
    for allow in (None, FOLDER):
        got = run(tmp_path, text, allow=allow)
        assert got.cut
        json.dumps(got.as_dict(), ensure_ascii=False).encode()


def test_repeated_token_counts_are_read_in_linear_time(tmp_path: Path) -> None:
    import time
    text = codex_log([]) + "tokens used\n1\nx\n" * 20000
    start = time.perf_counter()
    assert run(tmp_path, text).reply == "x"
    assert time.perf_counter() - start < 2
