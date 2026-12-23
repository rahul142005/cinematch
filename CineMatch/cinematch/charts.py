"""Matplotlib charts. Each function saves a PNG and returns its path.

theme="dark" matches the GUI, theme="light" suits a printed report.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")   # draw to files only; the GUI shows the PNGs itself
import matplotlib.pyplot as plt   # noqa: E402  (must come after matplotlib.use)
import pandas as pd   # noqa: E402

from .config import CHART_DIR   # noqa: E402
from .recommender import genreStats, topRated   # noqa: E402

DARK = {"bg": "#1A2130", "fg": "#E8ECF3", "grid": "#2C3648",
        "a": "#4C9BE8", "b": "#F08A5D", "c": "#7C83D6", "d": "#5CC8A0"}
LIGHT = {"bg": "#FFFFFF", "fg": "#222222", "grid": "#E3E6EB",
         "a": "#2A6F97", "b": "#E07A5F", "c": "#3D405B", "d": "#2E9C7A"}


def _palette(theme):
    return DARK if theme == "dark" else LIGHT


def _newChart(theme, size = (9, 5)):
    p = _palette(theme)
    fig, ax = plt.subplots(figsize = size, facecolor = p["bg"])
    ax.set_facecolor(p["bg"])
    ax.tick_params(colors = p["fg"], labelsize = 9)
    ax.xaxis.label.set_color(p["fg"])
    ax.yaxis.label.set_color(p["fg"])
    ax.title.set_color(p["fg"])
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(p["grid"])
    ax.set_axisbelow(True)
    return fig, ax, p


def _resolve(path):
    path = Path(path)
    if not path.is_absolute():
        path = CHART_DIR / path
    path.parent.mkdir(parents = True, exist_ok = True)
    return path


def chartTop(df, n = 10, path = "top_movies.png", theme = "light", rankBy = "rating"):
    t = topRated(df, n, rankBy = rankBy).iloc[::-1]
    fig, ax, p = _newChart(theme)
    values = t[rankBy if rankBy in ("rating", "score") else "rating"]
    bars = ax.barh(t["title"], values, color = p["a"])
    ax.bar_label(bars, fmt = "%.2f", padding = 4, color = p["fg"], fontsize = 8)
    ax.set_xlim(0, 5.4)
    ax.grid(axis = "x", color = p["grid"], linewidth = 0.6)
    ax.set_xlabel("Weighted score" if rankBy == "score" else "Average rating (out of 5)")
    ax.set_title("Top {} highest rated movies".format(n), fontweight = "bold")
    return _finish(fig, path, p)


def chartGenreAvg(df, path = "genre_avg_rating.png", theme = "light"):
    avg = genreStats(df)["avgRating"].sort_values()
    fig, ax, p = _newChart(theme)
    bars = ax.barh(avg.index, avg.values, color = p["b"])
    ax.bar_label(bars, fmt = "%.2f", padding = 4, color = p["fg"], fontsize = 8)
    ax.set_xlim(0, 5)
    ax.grid(axis = "x", color = p["grid"], linewidth = 0.6)
    ax.set_xlabel("Average rating (out of 5)")
    ax.set_title("Average rating by genre", fontweight = "bold")
    return _finish(fig, path, p)


def chartGenreCount(index, path = "genre_count.png", theme = "light"):
    counts = pd.Series({g: len(t) for g, t in index.items()}).sort_values(ascending = False)
    fig, ax, p = _newChart(theme)
    ax.bar(counts.index, counts.values, color = p["c"])
    ax.grid(axis = "y", color = p["grid"], linewidth = 0.6)
    ax.tick_params(axis = "x", rotation = 45)
    for label in ax.get_xticklabels():
        label.set_ha("right")
    ax.set_ylabel("Number of movies")
    ax.set_title("Movies per genre", fontweight = "bold")
    return _finish(fig, path, p)


def chartRatingDistribution(df, path = "rating_distribution.png", theme = "light"):
    fig, ax, p = _newChart(theme)
    ax.hist(df["rating"], bins = [x / 4 for x in range(4, 21)], color = p["d"], edgecolor = p["bg"])
    mean = df["rating"].mean()
    ax.axvline(mean, color = p["b"], linestyle = "--", linewidth = 1.5)
    ax.text(mean - 0.06, ax.get_ylim()[1] * 0.94, "average {:.2f}".format(mean), color = p["b"], fontsize = 9,
            ha = "right", bbox = {"facecolor": p["bg"], "edgecolor": "none", "pad": 2})
    ax.grid(axis = "y", color = p["grid"], linewidth = 0.6)
    ax.set_xlabel("Average rating (out of 5)")
    ax.set_ylabel("Number of movies")
    ax.set_title("How movies are rated", fontweight = "bold")
    return _finish(fig, path, p)


def _finish(fig, path, p):
    path = _resolve(path)
    fig.tight_layout()
    fig.savefig(path, dpi = 130, facecolor = p["bg"])
    plt.close(fig)
    return str(path)


def saveAllCharts(df, index, theme = "light"):
    return [chartTop(df, theme = theme), chartGenreAvg(df, theme = theme),
            chartGenreCount(index, theme = theme), chartRatingDistribution(df, theme = theme)]
