"""Loading the MovieLens data and simple look-ups (genre index, title search)."""

import os

import pandas as pd

from .config import DATA_DIR, MIN_RATINGS


def loadData(folder = DATA_DIR, minRatings = MIN_RATINGS):
    """Return one row per movie: title, genres, rating, votes, year, score.

    rating = average user rating (0.5 - 5 stars)
    votes  = how many users rated it
    score  = weighted rating (IMDb-style Bayesian average). It pulls movies with
             few ratings towards the overall average, so a film with 25 ratings
             cannot beat a film with 300 ratings just by luck.
    """
    folder = str(folder)
    if not os.path.isdir(folder):
        raise FileNotFoundError("MovieLens folder not found: " + folder)
    for name in ("movies.csv", "ratings.csv"):
        if not os.path.isfile(os.path.join(folder, name)):
            raise FileNotFoundError("Missing " + name + " in " + folder)

    movies = pd.read_csv(os.path.join(folder, "movies.csv"))
    ratings = pd.read_csv(os.path.join(folder, "ratings.csv"), usecols = ["movieId", "rating"])
    stats = ratings.groupby("movieId")["rating"].agg(["mean", "count"]).reset_index()
    stats.columns = ["movieId", "rating", "votes"]

    df = movies.merge(stats, on = "movieId")
    df = df[(df["votes"] >= minRatings) & (df["genres"] != "(no genres listed)")].copy()
    df["year"] = pd.to_numeric(df["title"].str.extract(r"\((\d{4})\)\s*$")[0], errors = "coerce")
    df["title"] = df["title"].str.strip()
    df = df.drop_duplicates("title")

    overall = df["rating"].mean()
    weight = max(minRatings, 1)
    df["score"] = ((df["votes"] * df["rating"] + weight * overall) / (df["votes"] + weight)).round(2)
    df["rating"] = df["rating"].round(2)
    return df[["title", "genres", "rating", "votes", "year", "score"]].reset_index(drop = True)


def buildGenreIndex(df):
    """Dictionary genre -> set of titles (an inverted index)."""
    index = {}
    for title, genres in zip(df["title"], df["genres"]):
        for g in genres.split("|"):
            index.setdefault(g.strip(), set()).add(title)
    return index


def formatGenres(genres):
    return " | ".join(g.strip() for g in genres.split("|"))


def matchGenre(index, genre):
    """Case-insensitive genre look-up, so 'sci-fi', 'IMAX' and 'film-noir' all work."""
    wanted = genre.strip().lower()
    return next((g for g in index if g.lower() == wanted), None)


def findMovie(df, text):
    """Exact title first, then partial match (the most-rated movie wins). None if nothing matches."""
    text = (text or "").strip().lower()
    if not text:
        return None
    lower = df["title"].str.lower()
    exact = df[lower == text]
    if not exact.empty:
        return exact.iloc[0]
    part = df[lower.str.contains(text, regex = False)]
    if part.empty:
        return None
    return part.sort_values("votes", ascending = False).iloc[0]


def searchTitles(df, text, limit = 8):
    """Titles containing text, most-rated first. Titles starting with the text come first."""
    text = (text or "").strip().lower()
    if not text:
        return []
    lower = df["title"].str.lower()
    hits = df[lower.str.contains(text, regex = False)].copy()
    hits["starts"] = hits["title"].str.lower().str.startswith(text)
    hits = hits.sort_values(["starts", "votes"], ascending = [False, False])
    return hits["title"].head(limit).tolist()
