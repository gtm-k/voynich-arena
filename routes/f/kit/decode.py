"""Apply a key to the text of this folder.

The key is JSON on the standard input, in the form of key-format.md. Prints whether the key is valid, the share of
glyphs that it covers, the letters for each glyph, and the decoded lines (words apart by "|" in hard mode).
"""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

from arena.judge.decode import decode
from arena.judge.keys import InvalidKey, parse
from arena.types import Line

HERE = Path(__file__).resolve().parent


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    raw = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
    tables = json.loads((HERE / "languages.json").read_text(encoding="utf-8"))
    name = raw.get("language") if isinstance(raw, dict) else None
    if name not in tables:
        sys.exit(f"not valid: language must be one of {sorted(tables)}")
    words = tuple(tables[name]["words"][str(i)] for i in range(100))
    try:
        key = parse(raw, SimpleNamespace(name=name, alphabet=tables[name]["alphabet"], words=words))
    except InvalidKey as e:
        sys.exit(f"not valid: {e}")
    lines = [Line("-", "-", tuple(x.split())) for x in (HERE / "text.txt").read_text(encoding="utf-8").splitlines()]
    whole = decode(key, lines)
    covered, density = whole.covered / whole.glyphs, len(whole.text) / whole.glyphs
    print(f"valid; covered {covered:.3f}; letters for each glyph {density:.2f}")
    for line in lines:
        pieces = [Line("-", "-", (w,)) for w in line.words] if key.hard else [line]
        print("|".join(decode(key, [x]).text for x in pieces))


main()
