"""The session file that Codex keeps of its own, in the form of "codex exec --json", which the shared audit can read.

The session file holds pictures, all output and marks of the account, so it is not stored in the project. What stays:
every command with its folder, every changed file, every picture that was looked at, the messages, and the start and end
of the turns. Output and reasoning are left out.

A row, an item or a tool that this module does not know stops the conversion, with a list and counts. So does a script
of the tool "exec" that leaves no trace in the items, and input that is typed into a running program.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from typing import Any
from urllib.parse import unquote

# Rows without an access of their own. The output of a tool and the world state are what the model got, not what it did.
LEFT_OUT = {
    "token_usage_record", "world_state", "turn_context", "compacted",
    "event_msg token_count", "event_msg thread_settings_applied",
    "response_item reasoning", "response_item message", "response_item additional_tools",
}
CALLS = {"response_item custom_tool_call", "response_item function_call"}
OUTPUTS = {"response_item custom_tool_call_output", "response_item function_call_output"}
TOOLS = {"exec", "wait"}                     # what they did stands in the items
TURNS = {"event_msg task_started": "turn.started", "event_msg task_complete": "turn.completed",
         "event_msg turn_aborted": "turn.failed"}
SILENT_ITEMS = {"Reasoning", "ContextCompaction"}
# A look at a running program: empty input, or the sign that stops it. And a look at a stored helper.
LOOKS = re.compile(r"""tools\.write_stdin\(\{[^{}]*?chars:(?:""|"\\u0003")[^{}]*\}\)|load\(["']\w+["']\)""")


def is_session(text: str) -> bool:
    try:
        return bool(json.loads(text.split("\n", 1)[0]).get("type") == "session_meta")
    except (ValueError, AttributeError):
        return False


def convert(text: str) -> str:
    """The rows in the other form. ValueError with a list and counts when there is anything that it does not know."""
    out: list[dict[str, Any]] = []
    unknown: Counter[str] = Counter()
    open_calls: set[str] = set()
    scripts: list[tuple[str, list[dict[str, Any]]]] = []          # each script, and the items until the next one
    items: list[dict[str, Any]] = []
    for row in (json.loads(x) for x in text.split("\n") if x.strip()):
        load = row.get("payload") or {}
        kind = f"{row['type']} {load.get('type')}" if row["type"] in ("event_msg", "response_item") else row["type"]
        if kind == "session_meta":
            out.append({"type": "thread.started", "cwd": load["cwd"], "session": load["id"]})
        elif kind in TURNS:
            out.append({"type": TURNS[kind]})
        elif kind in CALLS:
            if load["name"] not in TOOLS:
                unknown[f"tool {load['name']}"] += 1
            if load["name"] == "exec":
                scripts.append((load["input"], []))
            open_calls.add(load["call_id"])
        elif kind in OUTPUTS:
            open_calls.discard(load["call_id"])
        elif kind == "event_msg item_completed":
            made = _item(load["item"])
            if made is None:
                unknown[f"item {load['item']['type']}"] += 1
            out += made or []
            if made and load["item"]["type"] not in ("UserMessage", "AgentMessage"):
                items.append(made[0]["item"])
                if scripts:
                    scripts[-1][1].append(made[0]["item"])
        elif kind not in LEFT_OUT:
            unknown[f"row {kind}"] += 1
    if open_calls:
        unknown["tool calls without an output"] = len(open_calls)
    names = {x for x in map(_squash, map(_name, items)) if x}
    unknown.update(x for script, seen in scripts for x in _untraced(script, bool(seen), names))
    if unknown:
        raise ValueError(f"the session file cannot be converted: {dict(unknown)}")
    return "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out)


def _item(item: dict[str, Any]) -> list[dict[str, Any]] | None:
    """The rows of one item, or None when its kind is not known."""
    def row(**fields: Any) -> list[dict[str, Any]]:
        return [{"type": "item.completed", "item": {"id": item.get("id"), **fields}}]
    match item["type"]:
        case kind if kind in SILENT_ITEMS:
            return []
        case "UserMessage":
            return [{"type": "request", "text": _text(item)}]
        case "AgentMessage":
            return row(type="agent_message", text=_text(item))
        case "CommandExecution":
            words = item["command"]
            command = words[2] if len(words) == 3 and words[1] in ("-Command", "-c", "-lc", "/c") else " ".join(words)
            return row(type="command_execution", command=command, cwd=_path(item["cwd"]), status=item.get("status"))
        case "FileChange":
            paths = [p for at, how in item["changes"].items() for p in (at, how.get("move_path")) if p]
            return row(type="file_change", changes=[{"path": p} for p in paths])
        case "ImageView":                    # in the other form only a file change has a path
            return row(type="file_change", looked_at=True, changes=[{"path": _path(item["path"])}])
    return None


def _untraced(script: str, seen: bool, names: set[str]) -> list[str]:
    """What a script did that no item shows. An item comes when a program ends, so it can stand after later scripts.
    Then its command or file name must stand in the script."""
    rest, out = LOOKS.sub("", script), []
    if "write_stdin" in rest:
        out.append("input typed into a running program")
    if not seen and ("tools." in rest or "eval(" in rest) and not any(x in _squash(script) for x in names):
        out.append("a script without an item")
    return out


def _name(item: dict[str, Any]) -> str:
    return str(item["command"]) if "command" in item else re.split(r"[\\/]", item["changes"][0]["path"])[-1]


def _squash(text: str) -> str:
    """Letters and digits only, so that the quoting of a script makes no difference."""
    return re.sub(r"[\W_]", "", text)


def _text(item: dict[str, Any]) -> str:
    return "".join(x.get("text", "") for x in item["content"])


def _path(text: str) -> str:
    return unquote(text.removeprefix("file:///")) if text.startswith("file:///") else text


def request(converted: str) -> str:
    """What the session was asked: the messages of the user."""
    return "\n".join(x["text"] for x in map(json.loads, converted.splitlines()) if x["type"] == "request")
