"""Ranking, filtering and recommending movies.

Two recommenders are offered:

* recommend()       - content-based: Jaccard similarity of genre sets
                      |A ∩ B| / |A ∪ B| between the liked movie and every other movie.
* graphRecommend()  - walks the movie graph with BFS: direct neighbours first,
                      then "friends of friends".
"""

import numpy as np
import pandas as pd

from .config import GRAPH_NEIGHBOURS
from .data import findMovie, formatGenres, matchGenre
from .structures import MovieGraph


# --------------------------------------------------
# ranking and filtering
# --------------------------------------------------

def topRated(df, n = 10, minRating = 0.0, rankBy = "rating", minVotes = 0):
    """Top n movies. rankBy = "rating" (plain average) or "score" (weighted rating)."""
    column = rankBy if rankBy in ("rating", "score") else "rating"
    data = df[(df["rating"] >= minRating) & (df["votes"] >= minVotes)]
    result = data.sort_values([column, "votes"], ascending = [False, False]).head(n)
    result = result[["title", "genres", "rating", "votes", "score", "year"]].copy()
    result["genres"] = result["genres"].apply(formatGenres)
    return result


def filterByGenre(df, index, genre):
    key = matchGenre(index, genre)
    if key is None:
        return df.iloc[0:0]
    return df[df["title"].isin(index[key])].sort_values("rating", ascending = False)


def filterByGenres(df, index, genres, mode = "all"):
    """Set logic on the genre index: "all" = intersection, "any" = union."""
    sets = []
    for genre in genres:
        key = matchGenre(index, genre)
        sets.append(index[key] if key else set())
    if not sets:
        return df.iloc[0:0]
    titles = set.intersection(*sets) if mode == "all" else set.union(*sets)
    return df[df["title"].isin(titles)].sort_values("rating", ascending = False)


# --------------------------------------------------
# genre similarity (Jaccard)
# --------------------------------------------------

def genreMatrix(df):
    """One row per movie, one column per genre, 1.0 where the movie has that genre."""
    names = sorted({g for genres in df["genres"] for g in genres.split("|")})
    column = {g: i for i, g in enumerate(names)}
    matrix = np.zeros((len(df), len(names)), dtype = np.float32)
    for row, genres in enumerate(df["genres"]):
        for g in genres.split("|"):
            matrix[row, column[g]] = 1.0
    return matrix, column


def jaccard(a, b):
    a, b = set(a), set(b)
    union = a | b
    return len(a & b) / len(union) if union else 0.0


def recommend(df, index, likedTitle, n = 5):
    """Movies whose genres are most similar to the liked movie.

    Returns a DataFrame with title, similarity (0..1), rating and shared
    (the genres both movies have - the reason for the recommendation),
    or None when the liked movie is not found.
    Ties are broken by higher rating.
    """
    movie = findMovie(df, likedTitle)
    if movie is None:
        return None
    base = set(movie["genres"].split("|"))
    matrix, column = genreMatrix(df)
    liked = np.zeros(matrix.shape[1], dtype = np.float32)
    for g in base:
        liked[column[g]] = 1.0
    common = (matrix @ liked).astype(np.float64)
    union = matrix.sum(axis = 1).astype(np.float64) + float(liked.sum()) - common
    similarity = np.round(common / union, 2)

    scored = df.assign(similarity = similarity)
    scored = scored[(scored["similarity"] > 0) & (scored["title"] != movie["title"])]
    scored = scored.sort_values(["similarity", "rating", "title"], ascending = False).head(n)
    shared = [" | ".join(sorted(base & set(g.split("|")))) for g in scored["genres"]]
    out = scored.assign(shared = shared)[["title", "similarity", "rating", "shared"]]
    return out.reset_index(drop = True)


# --------------------------------------------------
# movie graph
# --------------------------------------------------

def buildGraph(df, k = GRAPH_NEIGHBOURS):
    """Link each movie to its k most similar movies by genre (Jaccard similarity).

    Many movies share exactly the same genres, so ties are broken by rating
    closeness plus a small fixed shuffle; without the shuffle the graph forms
    long chains and paths between movies become very long. Edges are undirected.
    """
    titles = df["title"].tolist()
    n = len(titles)
    graph = MovieGraph()
    for title in titles:
        graph.addNode(title)
    if n < 2:
        return graph
    k = min(k, n - 1)
    matrix, _ = genreMatrix(df)
    sizes = matrix.sum(axis = 1)
    ratings = df["rating"].to_numpy(dtype = np.float32)
    spread = float(ratings.max() - ratings.min()) or 1.0
    for start in range(0, n, 500):   # in blocks so memory stays small for big datasets
        end = min(start + 500, n)
        common = matrix[start:end] @ matrix.T
        union = sizes[start:end, None] + sizes[None, :] - common
        similarity = common / union
        closeness = 1.0 - np.abs(ratings[start:end, None] - ratings[None, :]) / spread
        shuffle = np.random.default_rng(start).random(closeness.shape)   # fixed seed: same graph every run
        score = similarity + 0.01 * closeness + 0.01 * shuffle
        for r in range(end - start):
            score[r, start + r] = -1.0   # no self loops
        best = np.argpartition(-score, k - 1, axis = 1)[:, :k]
        for r in range(end - start):
            for c in best[r]:
                if similarity[r, c] > 0:
                    graph.addEdge(titles[start + r], titles[c], round(float(similarity[r, c]), 2))
    return graph


def graphRecommend(graph, df, likedTitle, n = 10):
    """Movies within two steps of the liked movie: direct neighbours first, then friends of friends."""
    movie = findMovie(df, likedTitle)
    if movie is None or not graph.hasMovie(movie["title"]):
        return None
    start = movie["title"]
    ratingOf = dict(zip(df["title"], df["rating"]))
    rows = []
    for title, (depth, parent) in graph.bfs(start, maxDepth = 2).items():
        if depth == 0:
            continue
        score = graph.adj[start][title] if depth == 1 else graph.adj[start][parent] * graph.adj[parent][title]
        rows.append((depth, round(score, 2), ratingOf[title], title, parent if depth == 2 else start))
    rows.sort(key = lambda r: (r[0], -r[1], -r[2]))
    out = pd.DataFrame(rows[:n], columns = ["depth", "score", "rating", "title", "via"])
    return out[["title", "depth", "score", "rating", "via"]]


# --------------------------------------------------
# summaries
# --------------------------------------------------

def genreStats(df):
    """Per genre: number of movies and average rating."""
    exploded = df.assign(genre = df["genres"].str.split("|")).explode("genre")
    stats = exploded.groupby("genre")["rating"].agg(["mean", "count"])
    stats.columns = ["avgRating", "movies"]
    return stats.sort_values("movies", ascending = False)
