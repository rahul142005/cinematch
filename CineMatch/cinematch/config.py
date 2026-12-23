"""Project-wide paths and settings.

Every path is built from the project folder, so the app works no matter
which folder you start it from.
"""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# input data (MovieLens "ml-latest-small": movies.csv + ratings.csv)
DATA_DIR = PROJECT_ROOT / "data" / "ml-latest-small"

# everything the program writes goes into output/
OUTPUT_DIR = PROJECT_ROOT / "output"
CHART_DIR = OUTPUT_DIR / "charts"
EXPORT_DIR = OUTPUT_DIR / "exports"
HISTORY_FILE = OUTPUT_DIR / "search_history.json"

# movies with fewer ratings than this are dropped: their averages are unreliable
MIN_RATINGS = 20

# each movie is linked to this many of its most similar movies in the movie graph
GRAPH_NEIGHBOURS = 8

APP_NAME = "CineMatch"
APP_VERSION = "2.0"


def ensureOutputDirs():
    for folder in (OUTPUT_DIR, CHART_DIR, EXPORT_DIR):
        folder.mkdir(parents = True, exist_ok = True)
