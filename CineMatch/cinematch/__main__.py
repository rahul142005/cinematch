"""Allows:  python -m cinematch        (desktop app)
            python -m cinematch --cli  (console demo)"""

import sys


def main():
    if "--cli" in sys.argv[1:]:
        from .cli import main as runCli
        runCli()
    else:
        from .gui.app import main as runGui
        runGui()


if __name__ == "__main__":
    main()
