"""Module entrypoint for `python -m grounded_or_not`."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
