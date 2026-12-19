"""Entry point of the frozen server program (see chemstock-server.spec)."""

import sys

from chemstock.launcher import main

if __name__ == "__main__":
    sys.exit(main())
