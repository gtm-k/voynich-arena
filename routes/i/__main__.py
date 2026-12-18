"""python -m routes.i checks, then python -m routes.i run."""
import argparse

from routes.i.checks import checks, encode
from routes.i.run import FOLDER, execute


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("checks", "run"))
    args = parser.parse_args()
    try:
        if args.command == "checks":
            report = checks()
            with (FOLDER / "checks.json").open("x", encoding="utf-8", newline="\n") as f:
                f.write(encode(report))
            if not report["passed"]:
                raise ValueError("a check failed")
            print(f"All four checks passed. Code SHA-256 {report['code_sha256']}")
        else:
            execute()
            print("Route I finished.")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
