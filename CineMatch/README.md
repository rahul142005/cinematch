# CineMatch: Movie Recommendation System

CineMatch is a desktop app (Python + Tkinter) that recommends movies using the
[MovieLens](https://grouplens.org/datasets/movielens/) `ml-latest-small` dataset
(100,836 ratings from 610 users). Only movies with 20 or more ratings are used,
which leaves 1,297 movies.

## Quick start

```bash
pip install -r requirements.txt
python run.py            # open the desktop app
python run.py --cli      # console demo; also saves the charts to output/charts
python -m unittest discover tests   # run the tests
```

You need Python 3.9 or newer, with Tkinter. Tkinter comes with the python.org
installers for Windows and macOS. On Linux, install it with `sudo apt install python3-tk`.

## Folder layout

```
CineMatch/
├── run.py                  ← start here
├── requirements.txt
├── README.md
├── cinematch/              ← the program (a Python package)
│   ├── config.py           paths and settings (data folder, min. ratings, …)
│   ├── data.py             load MovieLens, genre index, title search
│   ├── structures.py       SearchHistory (stack) and MovieGraph (graph + BFS)
│   ├── recommender.py      top rated, genre filters, Jaccard + graph recommendations
│   ├── charts.py           matplotlib charts
│   ├── cli.py              console demo
│   └── gui/                Tkinter app
│       ├── app.py          main window, sidebar, shortcuts, start-up
│       ├── theme.py        colours, fonts, ttk styles
│       ├── widgets.py      buttons, cards, auto-complete box, sortable table
│       ├── dialogs.py      loading splash, movie details window
│       └── pages/          one file per screen
├── data/ml-latest-small/   ← MovieLens CSV files (input)
├── output/                 ← everything the program writes
│   ├── charts/             PNG charts
│   ├── exports/            CSV exports of tables
│   └── search_history.json saved search history
├── tests/test_core.py      unit tests (no GUI needed)
└── archive/v1-imdb-sample/ first version (36-movie IMDb sample); kept for reference only
```

## Features

| Page | What it does |
|---|---|
| **Dashboard** | Quick movie search, key numbers, top 5, and genre shortcuts you can click |
| **Top Rated** | Top N movies ranked by **average** rating or by **weighted score** |
| **Genres** | Pick one or more genres and match **all** of them (intersection) or **any** of them (union). Filter by title or minimum rating, and sort |
| **Recommendations** | Content-based recommendations using the Jaccard similarity of genres. The *Shared genres* column shows why each movie was suggested |
| **Movie Network** | A graph that links each movie to its 8 most similar movies. Shows a movie's neighbours (BFS to depth 2) or the shortest path between two movies. Click a dot to move to that movie |
| **Charts** | Top rated movies, average rating by genre, movies per genre, and the rating distribution |
| **Search History** | Your searches in a stack (newest on top), saved between sessions. Undo the last one, or double-click a search to run it again |

**On any movie table:** double-click a movie to find similar films. Right-click it
for *Explore in network*, *Movie details…* and *Copy title*. Click a column
heading to sort, and use **Export CSV** to save the table.

**Keyboard:** `Ctrl+1`–`Ctrl+7` switch pages (`⌘1`–`⌘7` on Mac), and `Ctrl+K`
(`⌘K`) jumps to the movie search. In a search box, `↑`/`↓` move through the
suggestions, `Enter` picks one and `Esc` closes the list.

## How it works

* **Weighted score** (IMDb-style Bayesian average):
  `score = (v·R + m·C) / (v + m)`. Here `R` is the movie's average rating, `v` is
  its number of ratings, `C` is the average over all movies and `m = 20`. Movies
  with few ratings are pulled towards the overall average, so a film rated 4.5 by
  only 25 people can't outrank one rated 4.4 by 300 people.
* **Jaccard similarity**: `|A ∩ B| / |A ∪ B|`, where A and B are the two
  movies' genre sets. It is computed for every movie at once with a NumPy
  genre matrix.
* **Movie graph**: an adjacency dictionary `title → {neighbour: similarity}`.
  It is searched with breadth-first search, using a `deque` as the queue.
* **Search history**: a stack (`push`, `pop`, `peek`), stored as JSON in `output/`.

## Dataset licence

MovieLens data © GroupLens Research, University of Minnesota. It is used for
non-commercial, educational purposes under the terms in
`data/ml-latest-small/README.txt`.
