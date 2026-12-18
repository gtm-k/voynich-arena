"""Writes down which files each Python program opens, and which programs it starts. Python loads this module by itself.

One file for each process in logs/files-opened/. Each row has the event and its values, with tabs between them. A path
stands twice: as it was given (made absolute), and as the real path after links. A repeated file is written once, a
program start every time, with its whole argument list and its folder. Files of Python itself and of its packages are
left out.

Not watched: os.system and os.exec, programs that are not Python, and files that compiled code opens by itself. A
program can also switch this module off (options -S and -I). So the list finds slips of somebody who works with us. It
is no barrier and no proof.

Do not change or remove it: work without this list cannot be used.
"""
import os
import sys
import time

ONE_PATH = {"open", "os.listdir", "os.scandir", "os.remove"}
TWO_PATHS = {"os.rename", "os.link", "os.symlink", "shutil.copyfile", "shutil.move"}


def _start() -> None:
    root = os.path.dirname(os.path.abspath(sys.prefix))
    own = tuple(os.path.normcase(os.path.realpath(p)) + os.sep for p in (sys.prefix, sys.base_prefix))
    folder = os.path.join(root, "logs", "files-opened")
    os.makedirs(folder, exist_ok=True)
    out = os.open(os.path.join(folder, f"{time.time_ns()}-{os.getpid()}.txt"), os.O_CREAT | os.O_APPEND | os.O_WRONLY)
    seen = set()

    def write(event: str, *values: object) -> None:
        row = "\t".join([event, *(str(v).replace("\t", "\\t").replace("\n", "\\n") for v in values)])
        os.write(out, (row + "\n").encode("utf-8", "backslashreplace"))

    def both(path: object) -> tuple:
        given = os.path.abspath(os.fsdecode(path if path is not None else "."))
        return given, os.path.realpath(given)

    def note(event: str, args: tuple) -> None:
        try:
            if event == "subprocess.Popen":
                write(event, args[0], list(args[1]) if isinstance(args[1], (list, tuple)) else args[1],
                      "cwd=" + os.path.abspath(os.fsdecode(args[2] if args[2] is not None else ".")))
            elif event == "socket.connect":
                write(event, args[1])
            elif event in ONE_PATH or event in TWO_PATHS:
                paths = [x for x in args[:2 if event in TWO_PATHS else 1] if not isinstance(x, int)]
                values = tuple(v for x in paths for v in both(x))
                inside = all(os.path.normcase(v).startswith(own) for v in values[1::2])
                if not inside and (event, values) not in seen:
                    seen.add((event, values))
                    write(event, *values)
        except Exception as e:
            write("error", event, type(e).__name__)

    sys.addaudithook(note)


_start()
