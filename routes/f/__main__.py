"""python -m routes.f COMMAND. The commands are in run.py."""
import sys

from routes.f.run import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
