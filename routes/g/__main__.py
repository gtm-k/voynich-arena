"""python -m routes.g. The work is in run.py, because Windows worker processes cannot load functions from here."""
import sys

from routes.g.run import main

if __name__ == "__main__":
    sys.exit(main())
