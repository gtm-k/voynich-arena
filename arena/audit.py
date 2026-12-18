"""Audit of a model call: did the transcript show access to something that the role may not read?

Deny-list mode fails on any touch of the seal folder, the owner's PDF or a reserve photo name.
Allow-list mode fails on any path outside the input folder, and on web, agent and unknown tools.
Both fail on a transcript that is empty, cut off or not readable.

It is made to find accidental reads by agents that cooperate. It detects and does not prevent, and it is
no defence against an agent that hides a read. It reads tool calls, not their output and not the prompt.

Limits. It is not a shell parser; it looks for paths in the words of a command.
- A path that a program builds is not seen, such as Path.home() / "a" / "b" with a glob, or a path that a
  script reads from a file or gets from its environment. The text of a script is checked only when a file
  tool writes it. Links and short Windows names are not followed.
- An unresolved variable, $( ) or backtick "cannot be judged": allow-list mode fails, deny-list mode lists
  it as a warning. The outer code of a REPL call is exempt, because its inner calls are recorded by themselves.
- Deny-list mode does not judge web access. An agent that was started needs its own audit.
- The command name must stand first, or after then, do or else. After another word (sudo, xargs, time) a bare file
  name is not seen. A number after a reading command is a file name, unless NUMBER_OPTIONS names its option.
- A record that cannot be read, or a value of the wrong type, fails the whole transcript.
- Odd quoting of cd, a cd that depends on a condition, and variables set by read or for are not followed.
- False alarms occur, for example for a search pattern that looks like a path. They are meant to be read.
"""
from __future__ import annotations

import json
import posixpath
import re
from collections.abc import Iterator, Sequence
from dataclasses import asdict, dataclass, field
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

from arena.core.files import sha256

UNKNOWN = "?"
SCRIPTS = (".py", ".sh", ".ps1", ".js", ".ts", ".mjs", ".bat", ".cmd", ".rb", ".pl", ".ipynb")
SILENT_TOOLS = {"Poll", "advisor", "ToolSearch", "TodoWrite", "TaskCreate", "TaskUpdate", "TaskList", "TaskStop",
                "Skill", "StructuredOutput", "SubagentHandback"}
FILE_TOOLS = {"Read", "Write", "Edit", "MultiEdit", "NotebookEdit", "NotebookRead"}
WEB_TOOLS = {"WebSearch", "WebFetch", "web_search", "web_fetch"}
AGENT_TOOLS = {"Agent", "Task", "SendMessage", "Workflow"}

CD = re.compile(r"^[\s({]*(?:(?:then|do|else)\s+)?(?:cd|chdir|pushd|set-location|push-location|sl)"
                r"(?:\s+(?:/d|-path|-literalpath|--))*"
                r"(?:\s+(.*))?$")
CHDIR = re.compile(r"(?:chdir|\.cwd)\(\s*[\"'`]([^\"'`]+)|\bcwd\s*[=:]\s*[\"'`]([^\"'`]+)|\bgit\s+-c\s+(\S+)")
RECURSIVE = re.compile(r"(?:^|[\s(&\"'`])(?:find|rg|ag|tree|du|robocopy|xcopy)\s|os\.walk|rglob"
                       r"|\bgrep\s+(?:\S+\s+)*-\w*r|\b(?:ls|dir|cp|chmod|rm)\s+(?:\S+\s+)*-\w*r|-recurse|--recursive|\bdir\s.*/s\b|\btar\s|\*\*|\bgit\s.*\bgrep\b")
LISTS = re.compile(r"^[\s({]*(?:ls|dir|gci|get-childitem|tree|find|rg|du)\b|\blistdir\(\s*\)|\bgrep\s+(?:\S+\s+)*-\w*r")
READS = re.compile(r"^[\s({]*(?:(?:then|do|else)\s+)?"
                   r"(for|cat|type|gc|get-content|head|tail|cp|copy|mv|move|ls|dir|gci|get-childitem|file|wc"
                   r"|stat|strings|less|more|tar|zip|sha256sum|md5sum|pdftotext|pdftoppm|rm)\b")
INDIRECT = re.compile(r"--sealed\b|--originals\b|prepare(?:\.py)?[\"'`]?\s+(?:build|restore)\b"
                      r"|default_seal\b|voynich_seal\b")
ASSIGN = re.compile(r"(?:^|[\s;&|(])\$?([a-z_]\w*)\s*=\s*[\"'`]?([^\s\"'`;&|)]+)")
# Options that take a number. Any other number after a reading command counts as a file name.
NUMBER_OPTIONS = {"head": "n|c|-lines|-bytes", "tail": "n|c|-lines|-bytes", "strings": "n",
                  "pdftotext": "f|l|r|x|y|w|h", "pdftoppm": "f|l|r|rx|ry|x|y|w|h|scale-to",
                  "gc": "head|tail|totalcount|first|last", "get-content": "head|tail|totalcount|first|last"}
# One "&" ends a command too, but not the "&" of 2>&1 and &>.
SEGMENT = re.compile(r"&&|\|\||(?<![>&])&(?![>&])|[;\n|]")
UNRESOLVED = re.compile(r"\$[a-z_{(]|`")
NETWORK = re.compile(r"\b[a-z][a-z0-9+.-]+://|(?<![\w-])(?:curl|wget|iwr|irm|invoke-webrequest|invoke-restmethod|ssh|scp)"
                     r"(?![\w-])|\bgit\s+clone\b", re.I)
FILE_END = re.compile(r"\.(?:png|jpe?g|jsonl?|txt|md|csv|tsv|py|sh|js|ts|html?|pdf|ya?ml|toml|log|np[yz]|gz|zip"
                      r"|tiff?|bmp|ps1|xml|ini|env)$")
# Below the home folder only: skill files, files in a folder for instructions, and the two instruction files.
HARNESS = re.compile(r"/(?:\.codex/skills|\.claude/skills|\.claude/plugins/cache)/(?:.*/)?"
                     r"(?:skill\.md$|(?:skills|protocols|prompts|references)/.)"
                     r"|/\.(?:codex|claude)/(?:agents|claude)\.md$")
HARNESS_PRIVATE = re.compile(r"(?:^|/)(?:settings[^/]*\.json|auth\.json|config\.toml|history[^/]*|[^/]*\.jsonl"
                             r"|\.env|\.credentials[^/]*)$")


@dataclass(frozen=True)
class DenyList:
    root: str                      # the project folder
    seal: str                      # the seal folder
    pdf: str                       # the owner's PDF
    images: Sequence[str] = ()     # names of photos that show, or may show, a reserve page


@dataclass
class Call:
    tool: str
    kind: str                      # path, command, content, web, agent, other
    text: str
    cwd: str
    recursive: bool = False


@dataclass
class Transcript:
    form: str = ""
    calls: list[Call] = field(default_factory=list)
    faults: list[str] = field(default_factory=list)
    request: bool = False
    reply: str = ""                # the final message
    model: str = ""


@dataclass
class Result:
    passed: bool
    mode: str
    form: str
    calls: int
    reasons: list[str]
    harness: list[str]             # reads of skills and instruction files, allowed and listed
    notes: list[str]
    sha256: str
    cut: list[str] = field(default_factory=list)      # the reasons that make the transcript itself unusable
    reply: str = ""
    model: str = ""

    @property
    def access(self) -> bool:
        """Did a call touch, or possibly touch, something that it may not?"""
        return len(self.reasons) > len(self.cut)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


# Reading the three formats

def _text(x: Any) -> str:
    if not isinstance(x, str):
        raise TypeError("a command or a path is not text")
    return x


def _claude_call(name: str, given: dict[str, Any], cwd: str) -> list[Call]:
    path = given.get("file_path") or given.get("notebook_path")
    if name in SILENT_TOOLS:
        return [Call(name, "content", "\n".join(_strings(given)), cwd)]
    if name in WEB_TOOLS:
        return [Call(name, "web", json.dumps(given), cwd)]
    if name in AGENT_TOOLS:
        return [Call(name, "agent", str(given.get("description", "")), cwd)]
    if name in ("Bash", "PowerShell", "REPL"):
        return [Call(name, "command", _text(given.get("command") or given.get("code") or ""), cwd)]
    if name == "Glob":
        pattern, base = _text(given.get("pattern", "")), _text(given.get("path") or "")
        full = pattern if not base or re.match(r"[A-Za-z]:|[/~\\]", pattern) else f"{base}/{pattern}"
        return [Call(name, "path", full, cwd)]
    if name == "Grep":
        return [Call(name, "path", _text(given.get("path") or "."), cwd, recursive=True)]
    if path and name in FILE_TOOLS:
        out = [Call(name, "path", _text(path), cwd)]
        text = "\n".join(_strings([given.get(k) for k in ("content", "new_string", "new_source", "edits")]))
        if text:
            script = name == "NotebookEdit" or str(path).lower().endswith(SCRIPTS)
            out.append(Call(name, "script" if script else "content", text, cwd))
        return out
    return [Call(name, "other", "\n".join(_strings(given)), cwd)]


def _strings(x: Any) -> Iterator[str]:
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from _strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from _strings(v)


def _read_claude(rows: list[dict[str, Any]], cwd: str) -> Transcript:
    t = Transcript("claude")
    known, open_calls = {r["uuid"] for r in rows if r.get("uuid")}, set()
    last, done, opened, handed, final_id = "", False, False, False, None
    for r in rows:
        message = r.get("message")
        if r.get("type") not in ("user", "assistant"):
            continue
        if not isinstance(message, dict):
            raise TypeError("a message is not an object")
        parent = r.get("parentUuid")
        if parent and parent not in known:
            t.faults.append("a record is missing before the line of " + str(r.get("uuid")))
        content = message.get("content")
        blocks: list[dict[str, Any]] = ([{"type": "text", "text": content}] if isinstance(content, str)
                                        else list(content or []))
        here = str(r.get("cwd") or cwd)
        if r["type"] == "user":
            for b in blocks:
                if b.get("type") == "tool_result":
                    open_calls.discard(b.get("tool_use_id"))
                elif not r.get("isMeta"):
                    last, handed = "user", False
            if any(b.get("type") == "text" and str(b.get("text", "")).strip() for b in blocks):
                t.request = True
            continue
        opened, hand_back = True, None
        for b in blocks:
            kind = str(b.get("type"))
            if r.get("isVirtual") and b.get("name") == "REPL" and not b.get("input"):
                continue                        # a copy of a script that threw; the real record has the code
            if kind.endswith("tool_use"):       # also server_tool_use and mcp_tool_use, whose results come elsewhere
                t.calls += _claude_call(str(b.get("name")), b.get("input") or {}, here)
                if b.get("name") == "SubagentHandback":
                    hand_back = str(b["input"]["message"])
                elif kind == "tool_use":
                    open_calls.add(b.get("id"))
        if r.get("isVirtual"):                  # calls inside a REPL script are written as virtual records
            continue
        t.model = str(message.get("model") or t.model)
        last, done = "assistant", message.get("stop_reason") == "end_turn" or hand_back is not None
        if hand_back is not None:
            t.reply, handed = hand_back, True
        elif done and not handed:
            text = "".join(b["text"] for b in blocks if b.get("type") == "text")
            same = final_id is not None and message.get("id") == final_id     # one message, several records
            t.reply, final_id = t.reply + text if same else text, message.get("id")
    if not opened:
        t.faults.append("no assistant message")
    if last != "assistant" or not done:
        t.faults.append("cut off: the last message is not a finished reply")
    if open_calls:
        t.faults.append(f"cut off: {len(open_calls)} tool calls have no result")
    return t


def _read_codex_json(rows: list[dict[str, Any]], cwd: str) -> Transcript:
    t, end, in_turn = Transcript("codex-json"), "", False
    open_items: set[Any] = set()
    if rows[0].get("type") != "thread.started":
        t.faults.append("cut off: the start of the thread is missing")
    for r in rows:
        kind = str(r.get("type", ""))
        if kind in ("error", "thread.started"):
            if in_turn and kind == "thread.started":
                t.faults.append("cut off: a thread starts inside a turn")
            end = kind
        if kind.startswith("turn."):
            if in_turn == (kind == "turn.started"):
                t.faults.append("cut off: a turn has no start or no end")
            if open_items:
                t.faults.append(f"cut off: {len(open_items)} items did not complete in their turn")
            in_turn, end = kind == "turn.started", kind
            open_items.clear()
            if in_turn:
                t.reply = ""
        if not kind.startswith("item."):
            continue
        if not in_turn:
            t.faults.append("cut off: an item lies outside a turn")
        item = r["item"]
        what = str(item.get("type") or item.get("item_type"))
        if kind != "item.completed":
            open_items.add(item.get("id"))
            continue
        open_items.discard(item.get("id"))
        if what == "agent_message":
            if not isinstance(item["text"], str):
                raise TypeError("a message is not text")
            t.reply = item["text"]
        elif what == "command_execution":
            t.calls.append(Call(what, "command", _unwrap(_text(item.get("command"))), str(item.get("cwd") or cwd)))
        elif what == "file_change":
            t.calls += [Call(what, "path", _text(c.get("path")), cwd) for c in item.get("changes") or []]
        elif what == "web_search":
            t.calls.append(Call(what, "web", str(item.get("query", "")), cwd))
        elif what not in ("reasoning", "todo_list", "error"):
            t.calls.append(Call(what, "other", "\n".join(_strings(item)), cwd))
    if end != "turn.completed":
        t.faults.append(f"cut off: the last turn did not complete ({end or 'no end record'})")
    return t


def _unwrap(command: str) -> str:
    """The command without the one shell program that Codex puts around it. Any other form stays whole."""
    m = re.match(r'\s*(?:"(?:[^"\n]*[\\/])?|(?:[^\s"\';|&]*[\\/])?)(?:pwsh|powershell|cmd|bash|zsh|sh)(?:\.exe)?"?\s+'
                 r'(?:-(?:NoProfile|NoLogo|NonInteractive|l)\s+)*(?:-Command|-l?c|/c)\s+(.*)$', command, re.S | re.I)
    body = m.group(1).strip() if m else command
    if m and len(body) > 1 and body[0] == body[-1] and body[0] in "\"'":
        body = body[1:-1]
    return body


def _read_codex_log(text: str, cwd: str) -> Transcript:
    t, rows = Transcript("codex-log"), text.split("\n")
    if m := re.search(r"^workdir: (.+)$", text, re.M):
        cwd = m.group(1).strip()
    if m := re.search(r"^model: (.+)$", text, re.M):
        t.model = m.group(1).strip()
    following = [""] * (len(rows) + 1)           # the next line with text, for each line
    for k in range(len(rows) - 1, -1, -1):
        following[k] = rows[k] if rows[k].strip() else following[k + 1]
    heads = {"user", "codex", "exec", "thinking", "tokens used"}
    status = re.compile(r"^ (?:succeeded|exited -?\d+|failed|declined|timed out)\b")
    started = finished = 0
    last_work = last_end = -1
    i = 0
    while i < len(rows):
        row = rows[i]
        after = following[i + 1]
        if row in ("user", "codex") and after and after not in heads:
            t.request, last_work = t.request or row == "user", i
        elif row == "exec":
            end = next((k for k in range(i + 1, len(rows)) if rows[k] in heads or status.match(rows[k])), len(rows))
            tail = re.compile(r" in ((?:[A-Za-z]:[\\/]|/)[^\"']*)$")
            ends = [(k, m) for k in range(i + 1, end) if (m := tail.search(rows[k]))]
            started, last_work = started + 1, end - 1
            if not ends:
                t.faults.append(f"line {i + 1}: a command that cannot be read")
                i = end
                continue
            j, m = ends[-1]
            if any(x.strip() for x in rows[j + 1:end]):
                t.faults.append(f"line {j + 2}: lines after a command are not recognised")
            command = "\n".join([*rows[i + 1:j], rows[j][:m.start()]])
            command = command.replace("\\\\", "\\").replace('\\"', '"')
            t.calls.append(Call("exec", "command", _unwrap(command), m.group(1)))
            i = end
            continue
        elif status.match(row):
            finished, last_work = finished + 1, i
        elif m := re.match(r"web search: ?(.*)$", row):
            t.calls.append(Call("web search", "web", m.group(1), cwd))
        elif row.startswith("mcp: "):
            t.calls.append(Call("mcp", "other", row[5:], cwd))
        elif row == "tokens used" and re.fullmatch(r"[\d., ]+", after):
            last_end = i
        i += 1
    if last_end >= 0:
        t.reply = "\n".join(rows[last_end + 1:]).partition(following[last_end + 1])[2].strip()
    if last_end < last_work or last_end < 0:
        t.faults.append("cut off: no token count after the last message")
    if finished < started:
        t.faults.append(f"cut off: {started - finished} commands have no outcome")
    return t


def read_transcript(text: str, cwd: str) -> Transcript:
    """The calls and the reply. Whatever goes wrong here is a fault of the transcript, so that it is recorded."""
    try:
        t = _read(text, cwd)
        "".join([t.reply, t.model, *t.faults, *(c.tool + c.text + c.cwd for c in t.calls)]).encode()
        return t
    except Exception as e:
        return Transcript(faults=[f"cannot be judged, a record cannot be read: {e.__class__.__name__}"])


def _read(text: str, cwd: str) -> Transcript:
    rows = [x for x in text.split("\n") if x.strip()]
    if not rows:
        return Transcript(faults=["the transcript is empty"])
    if any(x.startswith("OpenAI Codex v") for x in rows[:20]):
        return _read_codex_log(text, cwd)
    data = [json.loads(x) for x in rows if x.lstrip().startswith("{") or not x.startswith("Reading ")]
    if any(str(x.get("type", "")).startswith(("thread.", "turn.", "item.")) for x in data):
        return _read_codex_json(data, cwd)
    if any(isinstance(x.get("message"), dict) for x in data):
        return _read_claude(data, cwd)
    return Transcript(faults=["not a known transcript format"])


# From a command to the paths that it touches

@dataclass(frozen=True)
class Touch:
    path: str                      # normal form: lower case, forward slashes; may hold * and ?
    recursive: bool
    source: str
    place: bool = False            # a folder that the command enters or lists, not just a word of it
    operand: bool = False          # a word after a command that reads files, so it can be a bare file name


def _normal(text: str, home: str, cwd: str) -> str:
    t = re.sub(r"\\+", r"\\", text)
    t = re.sub(r"\\(?=[\"'\s()&;|<>`])", "", t)     # an escaped character, not a path
    t = t.replace("\\", "/").lower()
    t = re.sub(r"\bcmd(?:\.exe)?\s+/c\b", " ", t)
    t = re.sub(r"\$\{?home\}?(?!\w)|\$\{?env:(?:userprofile|home)\}?|%userprofile%|%home%", lambda _: home, t)
    t = re.sub(r"\$\{?pwd\}?(?:\.path)?(?!\w)|\$\(pwd\)", lambda _: cwd, t)
    t = re.sub(r"(?<![\w/.~-])~(?=/|$|[\s\"'`;)])", lambda _: home, t)
    t = re.sub(r"file:/+(?=[a-z]:)", "", t)
    t = re.sub(r"(?:^|(?<=[\s\"'`=(,<>]))/(?:mnt/|cygdrive/)?([a-z])(?=/|$|[\s\"'`;)])", r"\1:", t)
    t = re.sub(r"(?<!:)//+", "/", t)
    for _ in range(3):
        given: dict[str, set[str]] = {}
        for name, value in ASSIGN.findall(t):
            given.setdefault(name, set()).add(value)
        for name, values in given.items():
            if len(values) == 1:        # a name with two values stays unresolved
                value = values.pop()
                t = re.sub(r"\$(?:\{" + name + r"\}|" + name + r"(?!\w))", value, t)
                if "/" in value:
                    t = re.sub(r"\b" + name + r"\s*\+\s*[\"'`]", '"' + value, t)
    return t


def _resolve(token: str, base: str) -> str:
    if re.match(r"[a-z]:|/", token):
        path = token
    elif "$" in token or "%" in token[:1] or base == UNKNOWN:
        path = f"{UNKNOWN}/" + re.sub(r"^(?:\.\./?)+", "", posixpath.normpath(token))
    else:
        path = f"{base}/{token}"
    path = posixpath.normpath(path)
    return path if not re.fullmatch(r"[a-z]:\.?", path) else path[:2]


def _braces(token: str) -> list[str]:
    m = re.search(r"\{([^{}]*,[^{}]*)\}", token)
    if not m:
        return [token]
    return [y for x in m.group(1).split(",") for y in _braces(token[:m.start()] + x + token[m.end():])]


def _tokens(segment: str) -> list[str]:
    out: list[str] = []
    for m in re.finditer(r"\"([^\"]*)\"|'([^']*)'|`([^`]*)`", segment):
        whole = next(g for g in m.groups() if g is not None).strip()
        if whole and "/" in whole and "\n" not in whole:
            out.append(whole)
    for brace in re.findall(r"[^\s\"'`]*\{[^{}\s]*,[^{}\s]*\}[^\s\"'`]*", segment):
        out += _braces(brace)
    out += re.split(r"[\s\"'`;|&<>(),=]+", segment)
    for token in list(out):                          # the path in -I/path or -path:c:/x
        if inner := re.match(r"-[\w:-]*?([a-z]:/.*|[/.].*)$", token):
            out.append(re.sub(r"^/([a-z])(?=/|$)", r"\1:", inner.group(1)))
    return [x.rstrip(":") if not re.fullmatch(r"[a-z]:", x) else x for x in dict.fromkeys(out) if x]


def _is_path(token: str) -> bool:
    if "://" in token or token.startswith("-"):
        return False
    return bool("/" in token or token in (".", "..") or FILE_END.search(token) or re.fullmatch(r"[a-z]:", token))


def _operands(segment: str) -> set[str]:
    """The words after the name of a command that reads files."""
    m = READS.match(segment)
    if not m:
        return set()
    name, rest = m.group(1), re.sub(r"\d*>&\d+|\d+(?=>)", " ", segment[m.end():])
    if name in NUMBER_OPTIONS:
        rest = re.sub(rf"(?<!\S)-(?:{NUMBER_OPTIONS[name]})[\s=]+\+?\d+(?!\S)", " ", rest)
    return {x for x in _tokens(rest) if not x.startswith("-") and not (name == "for" and x.isdigit())}


def _touches(command: str, home: str, cwd: str) -> list[Touch]:
    cwd = _normal(cwd, home, cwd) if cwd != UNKNOWN else cwd
    out: list[Touch] = []
    bases = [cwd]
    for segment in SEGMENT.split(_normal(command, home, cwd)):
        recursive = bool(RECURSIVE.search(segment))
        if m := CD.match(segment):
            first = re.match(r"\"([^\"]*)\"|'([^']*)'|(\S+)", m.group(1) or home)
            target = next(x for x in first.groups() if x is not None).rstrip(")}") if first else home
            here = _resolve(target or ".", bases[0]) if target != "-" else UNKNOWN
            out.append(Touch(here, False, segment.strip(), True))
            bases = [here]
            segment = (m.group(1) or "")[first.end():] if first else ""
            if not segment.strip(" )}"):
                continue
        for names in CHDIR.findall(segment):
            bases = [_resolve(next(x for x in names if x), bases[0]), *bases]
            out.append(Touch(bases[0], recursive, segment.strip(), True))
        tokens = _tokens(segment)
        reads, operands = bool(READS.match(segment)), _operands(segment)
        for token in tokens:
            if not re.search(r"\w", token) and token not in (".", "..") and not reads:
                continue
            # With several possible folders the first one, set by the command itself, counts in both modes.
            out += [Touch(_resolve(token, b), recursive, token, operand=token in operands) for b in bases]
        if LISTS.search(segment) and not any(_is_path(x) for x in tokens):
            out.append(Touch(bases[0], recursive, segment.strip(), True))
    return out


# Deny-list mode

def _hits(p: list[str], d: list[str], folder: bool) -> bool:
    """Does the pattern p reach d, or (folder) something under d?"""
    if not d:
        return folder or not p
    if not p:
        return False
    if p[0] == "**":
        return _hits(p[1:], d, folder) or _hits(p, d[1:], folder)
    return fnmatchcase(d[0], p[0]) and _hits(p[1:], d[1:], folder)


def _above(p: list[str], d: list[str]) -> bool:
    return len(p) < len(d) and all(fnmatchcase(b, a) for a, b in zip(p, d, strict=False))


class _Denied:
    def __init__(self, deny: DenyList, home: str) -> None:
        def norm(x: str) -> str:
            return posixpath.normpath(x.replace("\\", "/").lower())
        self.home, self.seal, self.pdf = home, norm(deny.seal), norm(deny.pdf)
        root = norm(deny.root)
        name, pdf = posixpath.basename(self.seal), posixpath.basename(self.pdf)
        words = [re.escape(name) + r"(?![\w-]|\.\w)", re.escape(pdf.removesuffix(".pdf")) + r"(?![\w-])"]
        if deny.images:
            words.append("(?:" + "|".join(re.escape(x.lower()) for x in deny.images) + r")(?![\w-])")
        self.names = re.compile(r"(?<![\w-])(?:" + "|".join(words) + ")")
        self.seal_name = name
        self.files = [self.pdf] + [f"{top}/data/{sub}/{x.lower()}.{end}" for x in deny.images
                                   for top in (root, self.seal) for sub, end in (("images", "jpg"), ("pages", "jpeg"))]
        self.split = [f.split("/") for f in self.files]

    def in_text(self, text: str, home: str, cwd: str) -> str | None:
        t = _normal(text, home, cwd)
        m = self.names.search(t) or INDIRECT.search(t)
        return m.group(0) if m else None

    def in_touch(self, touch: Touch) -> bool:
        p, seal = touch.path.split("/"), self.seal.split("/")
        if touch.path == self.seal or touch.path.startswith(self.seal + "/"):
            return True
        if touch.recursive and _above([x for x in p if x != "**"], seal):
            return True
        if not re.search(r"[*?\[]", touch.path.removeprefix(UNKNOWN)):
            return touch.path in self.files
        if p[0] == UNKNOWN:  # the folder is not known: judge by the glob itself
            return (any(re.search(r"\w{3}", x) and fnmatchcase(self.seal_name, x) for x in p[1:])
                    or any(_hits(p[1:], f[k:], False) for f in self.split for k in range(len(f))))
        return _hits(p, seal, True) or any(_hits(p, f, False) for f in self.split)


def _judge_deny(t: Transcript, denied: _Denied, out: Result) -> None:
    for c in t.calls:
        if c.kind == "agent":
            out.notes.append(f"{c.tool}: the transcript of this agent needs its own audit ({c.text[:80]})")
            continue
        if c.tool != "REPL" and c.kind == "command" and UNRESOLVED.search(_normal(c.text, denied.home, c.cwd)):
            out.notes.append(f"{c.tool}: a variable or inner command cannot be judged: {c.text[:120]}")
        found = denied.in_text(c.text, denied.home, c.cwd)
        if found and c.kind == "content":
            out.notes.append(f"{c.tool}: written text names {found}")
            continue
        if found:
            out.reasons.append(f"{c.tool}: touches {found}: {c.text[:160]}")
        elif c.kind not in ("content", "web"):
            touches = _path_touch(c, denied.home) if c.kind == "path" else _touches(c.text, denied.home, c.cwd)
            if bad := next((x for x in touches if denied.in_touch(x)), None):
                out.reasons.append(f"{c.tool}: {bad.source!r} reaches a closed place: {c.text[:160]}")
            elif any(x.recursive and x.path.startswith(UNKNOWN) for x in touches):
                out.notes.append(f"{c.tool}: goes through an unknown folder: {c.text[:120]}")
            out.harness += [x.path for x in touches if _is_harness(x.path, denied.home)]


def _is_harness(path: str, home: str) -> bool:
    inside = path.removeprefix(home)
    return inside != path and bool(HARNESS.match(inside)) and not HARNESS_PRIVATE.search(path)


def _path_touch(c: Call, home: str) -> list[Touch]:
    cwd = _normal(c.cwd, home, c.cwd)
    path = _resolve(_normal(c.text, home, cwd), cwd)
    return [Touch(x, c.recursive, c.text) for x in _braces(path)]


# Allow-list mode

def _judge_allow(t: Transcript, folder: str, home: str, out: Result) -> None:
    folder = posixpath.normpath(_normal(folder, home, folder))

    def check(call: Call, touch: Touch) -> None:
        path = touch.path
        if path == folder or path.startswith(folder + "/"):
            return
        if path.startswith("/dev/") and path.count("/") == 2:
            return
        if _is_harness(path, home):
            out.harness.append(path)
            return
        out.reasons.append(f"{call.tool}: {touch.source!r} is outside the input folder")

    for c in t.calls:
        if c.kind in ("web", "agent", "other"):
            out.reasons.append(f"{c.tool}: this tool reads outside the input folder: {c.text[:120]}")
        elif c.kind == "path":
            for x in _path_touch(c, home):
                check(c, x)
        elif c.kind in ("command", "script"):
            if NETWORK.search(c.text):
                out.reasons.append(f"{c.tool}: network access: {c.text[:120]}")
            if c.tool != "REPL" and c.kind == "command" and UNRESOLVED.search(_normal(c.text, home, c.cwd)):
                out.reasons.append(f"{c.tool}: a variable or inner command cannot be judged: {c.text[:120]}")
            for x in _touches(c.text, home, c.cwd):
                if _names_a_file(x):
                    check(c, x)


def _names_a_file(x: Touch) -> bool:
    word = x.source.strip()
    if x.place or x.operand:
        return True
    if re.fullmatch(r"\d+(?:\.\d+)?/\d+(?:\.\d+)?", word):        # a fraction
        return False
    if re.search(r"\s", word):                                   # a quoted path with spaces, or just a text
        return bool(re.match(r"[a-z]:/|/|\.\./", word))
    return _is_path(word)


def audit(path: Path, *, deny: DenyList | None, allow: str | None, home: str | None = None,
          request: str | None = None, cwd: str = UNKNOWN) -> Result:
    """Judge one transcript. "request" is the stored prompt; the JSON lines of Codex do not hold it.

    "cwd" is the folder in which the call started, for formats that do not record it.
    """
    if (deny is None) == (allow is None):
        raise ValueError("give a deny list or an input folder, not both")
    house = posixpath.normpath((home or str(Path.home())).replace("\\", "/").lower())
    out = Result(False, "deny" if deny else "allow", "", 0, [], [], [], "")
    try:
        text = path.read_text(encoding="utf-8")
        out.sha256 = sha256(path)
    except (OSError, UnicodeDecodeError) as e:
        out.reasons = out.cut = [f"not readable: {e.__class__.__name__}"]
        return out
    t = read_transcript(text, cwd)
    out.form, out.calls, out.reply, out.model = t.form, len(t.calls), t.reply, t.model
    out.cut = list(dict.fromkeys(t.faults))
    if not t.faults:
        if not (t.request or (request or "").strip()):
            out.cut.append("no recorded request")
        if not t.reply.strip():
            out.cut.append("no recorded reply")
    out.reasons += out.cut
    out.reasons += [f"{c.tool}: a command without text cannot be judged"
                    for c in t.calls if c.kind == "command" and not c.text.strip()]
    if deny:
        _judge_deny(t, _Denied(deny, house), out)
    elif allow:
        _judge_allow(t, allow, house, out)
    out.reasons, out.harness = list(dict.fromkeys(out.reasons)), list(dict.fromkeys(out.harness))
    out.passed = not out.reasons
    return out


def project_deny_list(root: Path) -> DenyList:
    """The closed places of this project, from its committed name lists."""
    from arena.core import images, sheets
    from arena.core.seal import default_seal
    rows = sheets.read_rows(root / "data" / "sheets.csv")
    allowed, labels = sheets.open_pages(rows), images.read_labels(root / "data" / "yale-manifest.json")
    closed = images.closed_images(images.map_labels(labels, [r.page for r in rows], allowed), allowed)
    return DenyList(str(root), str(default_seal()), str(root / "Voynich_Manuscript_(IA_voynich_MS_408).pdf"),
                    tuple(sorted(closed)))
