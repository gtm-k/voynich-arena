"""python -m routes.h COMMAND: build, check, keep, or one of close.py (freeze, stopped, score)."""
import sys

from routes.h import build, check, close, keep

if __name__ == "__main__":
    command, rest = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("", [])
    other = {"build": build.main, "check": check.main, "keep": keep.main}
    sys.exit(other[command](rest) if command in other else close.main(sys.argv[1:]))
