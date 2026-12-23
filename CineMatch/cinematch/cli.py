"""Console demo: prints a tour of every feature and saves the charts.

Run with:  python run.py --cli
"""

from .charts import saveAllCharts
from .config import CHART_DIR, ensureOutputDirs
from .data import buildGenreIndex, findMovie, loadData
from .recommender import buildGraph, filterByGenre, graphRecommend, recommend, topRated
from .structures import SearchHistory


def heading(text):
    print()
    print(text)
    print("-" * len(text))


def main():
    ensureOutputDirs()
    df = loadData()
    index = buildGenreIndex(df)
    history = SearchHistory()
    print("Loaded {:,} movies in {} genres.".format(len(df), len(index)))

    heading("Top 5 movies (average rating)")
    print(topRated(df, 5)[["title", "genres", "rating", "votes"]].to_string(index = False))

    heading("Top 5 movies (weighted score - favours well-known films)")
    print(topRated(df, 5, rankBy = "score")[["title", "rating", "votes", "score"]].to_string(index = False))
    history.push("Genre: Sci-Fi")

    heading("Sci-Fi movies (top 10)")
    print(filterByGenre(df, index, "sci-fi")[["title", "rating"]].head(10).to_string(index = False))
    history.push("Recommend: Inception")

    heading("Because you liked Inception")
    print(recommend(df, index, "Inception").to_string(index = False))

    heading("Search history (stack)")
    print("Last search: {} | searches stored: {}".format(history.peek(), len(history)))
    print("Undo -> {} | now at: {}".format(history.pop(), history.peek()))

    graph = buildGraph(df)
    heading("Movie graph: {:,} movies, {:,} links".format(graph.nodeCount(), graph.edgeCount()))
    near = graphRecommend(graph, df, "Inception", 5)
    if near is not None:
        print("Closest in the graph to Inception")
        print(near[["title", "depth", "score", "rating"]].to_string(index = False))
    a, b = findMovie(df, "Toy Story"), findMovie(df, "Alien")
    if a is not None and b is not None:
        path = graph.shortestPath(a["title"], b["title"])
        print()
        print("Shortest path Toy Story -> Alien:")
        print("  " + ("\n  -> ".join(path) if path else "no connection"))

    saved = saveAllCharts(df, index)
    heading("Charts saved to " + str(CHART_DIR))
    for path in saved:
        print("  " + path)


if __name__ == "__main__":
    main()
