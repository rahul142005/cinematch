"""Start CineMatch.

    python run.py          open the desktop app
    python run.py --cli    print the console demo and save charts
"""

import sys

REQUIRED = {"pandas": "pandas", "numpy": "numpy", "matplotlib": "matplotlib", "PIL": "pillow"}


def checkRequirements():
    missing = []
    for module, package in REQUIRED.items():
        try:
            __import__(module)
        except ImportError:
            missing.append(package)
    if missing:
        print("Missing packages: " + ", ".join(missing))
        print("Install them with:\n    pip install -r requirements.txt")
        sys.exit(1)


if __name__ == "__main__":
    checkRequirements()
    from cinematch.__main__ import main
    main()
