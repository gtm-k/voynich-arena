"""The input folder of one call, and its prompt. The folders lie outside the project, so nothing of it is near them."""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from arena.core.files import write_text
from arena.lang import language
from routes.f.packets import Packet, text_file

ROOT = Path(__file__).resolve().parents[2]
OWN = Path(__file__).resolve().parent / "kit"
LANGUAGES = ("german", "italian", "latin", "latin_abbr")          # of Route F, also when the project gets more
NEEDED = ("text.txt", "languages.json", "key-format.md")           # a reply counts only if these were read
DECODER = ("__init__.py", "types.py", "judge/__init__.py", "judge/decode.py", "judge/keys.py")
TOOLS = {
    "astra": """HARD RULE for all code that you send: every variable has a name of three or more letters, also in "for",
"lambda", comprehensions and slices. Write "for word in words:", "lambda item: item[0]", "text[start:stop]"; never
"for w in ws:", "lambda t: t[0]", "x[i:j]". Never put a line break sign \\n next to a colon in a string. The reason: a
check takes a single letter before a colon for a disk drive, and your whole answer is then lost. Look through each
program before you send it.

Rules for your tools:
- Read and run things in this folder only. You cannot write files. Use no network.
- You may run Python code for counts and tests: give it on the standard input of "python -". The program decode.py
  applies a key to the text: give the key on the standard input of "python decode.py".
- A check reads your commands. In the shell use no variable, no $( ) and no backtick; put all logic into the Python
  code. Write divisions as a / b, because a word that starts with "/" counts as a path. Keep the hard rule above. The
  files are UTF-8.
- You have 15 minutes. Answer before that, with what you have.""",
    "fable": """Rules for your tools:
- Make one Read call for each file above, with the full path as it stands there. Use no other tool, no other path, no
  loop and no variable for a path. The folder also holds decode.py for a person who applies a key; you do not need it.
- You have 15 minutes. Answer before that, with what you have.""",
}

REPLY: dict[str, Any] = {
    "type": "object", "additionalProperties": False,
    "required": ["language", "key", "is_voynich", "note", "complete"],
    "properties": {"language": {"enum": [*LANGUAGES, "abstain"]},
                   "key": {},                       # an object or null; the judge checks it
                   "is_voynich": {"type": "boolean"}, "note": {"type": "string", "maxLength": 3000},
                   "complete": {"const": True}},
}


def language_tables() -> dict[str, Any]:
    """Alphabet, letters in 1,000 letters, and the numbered word list of each language."""
    out = {}
    for name in LANGUAGES:
        info = language(name)
        total = sum(info.letter_counts)
        out[name] = {"alphabet": info.alphabet,
                     "letters_in_1000": {c: round(1000 * n / total, 1)
                                         for c, n in zip(info.alphabet, info.letter_counts, strict=True)},
                     "words": {str(i): w for i, w in enumerate(info.words)}}
    return out


def make(folder: Path, packet: Packet) -> None:
    folder.mkdir(parents=True)
    write_text(folder / "text.txt", text_file(packet.lines))
    write_text(folder / "languages.json", json.dumps(language_tables(), ensure_ascii=False, indent=0) + "\n")
    for name in ("key-format.md", "decode.py"):
        shutil.copyfile(OWN / name, folder / name)
    for name in DECODER:
        (folder / "arena" / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "arena" / name, folder / "arena" / name)


def prompt(folder: Path, model: str) -> str:
    return prompt_at(folder.resolve().as_posix(), model)


def prompt_at(place: str, model: str) -> str:
    """"place": the full path of the folder. It need not be there, so a stored call can be compared with its prompt."""
    files = "\n".join(f"{place}/{name}" for name in NEEDED)
    text = (OWN / "prompt.md").read_text(encoding="utf-8")
    return text.replace("FOLDER", place).replace("FILES", files).replace("TOOLS", TOOLS[model])
