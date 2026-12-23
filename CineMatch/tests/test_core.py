"""Unit tests for the recommender (no GUI needed).

Run from the project folder:   python -m unittest discover tests
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cinematch import data, recommender   # noqa: E402
from cinematch.structures import MovieGraph, SearchHistory   # noqa: E402


class DataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = data.loadData()
        cls.index = data.buildGenreIndex(cls.df)

    def test_loaded_columns(self):
        self.assertEqual(list(self.df.columns), ["title", "genres", "rating", "votes", "year", "score"])
        self.assertTrue((self.df["votes"] >= 20).all())
        self.assertTrue(self.df["title"].is_unique)
        self.assertTrue(self.df["rating"].between(0.5, 5).all())

    def test_missing_folder(self):
        with self.assertRaises(FileNotFoundError):
            data.loadData("/no/such/folder")

    def test_find_movie(self):
        self.assertEqual(data.findMovie(self.df, "inception")["title"], "Inception (2010)")
        self.assertIsNone(data.findMovie(self.df, "no such movie at all"))
        self.assertIsNone(data.findMovie(self.df, ""))

    def test_search_titles_prefers_prefix(self):
        hits = data.searchTitles(self.df, "alien")
        self.assertTrue(hits[0].lower().startswith("alien"))

    def test_genre_index_case_insensitive(self):
        self.assertFalse(recommender.filterByGenre(self.df, self.index, "sci-fi").empty)
        self.assertTrue(recommender.filterByGenre(self.df, self.index, "nonexistent").empty)

    def test_genre_set_logic(self):
        both = recommender.filterByGenres(self.df, self.index, ["Animation", "Sci-Fi"], "all")
        either = recommender.filterByGenres(self.df, self.index, ["Animation", "Sci-Fi"], "any")
        self.assertLessEqual(len(both), len(either))
        for genres in both["genres"]:
            self.assertIn("Animation", genres)
            self.assertIn("Sci-Fi", genres)

    def test_top_rated(self):
        top = recommender.topRated(self.df, 10)
        self.assertEqual(len(top), 10)
        self.assertTrue(top["rating"].is_monotonic_decreasing)
        weighted = recommender.topRated(self.df, 10, rankBy = "score")
        self.assertTrue(weighted["score"].is_monotonic_decreasing)
        self.assertTrue(recommender.topRated(self.df, 5, minRating = 4.9).empty)


class RecommendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = data.loadData()
        cls.index = data.buildGenreIndex(cls.df)

    def referenceRecommend(self, likedTitle, n):
        """The original loop-based version from mrre.py, kept to check the fast version against it."""
        movie = data.findMovie(self.df, likedTitle)
        base = set(movie["genres"].split("|"))
        scored = []
        for _, r in self.df.iterrows():
            if r["title"] == movie["title"]:
                continue
            other = set(r["genres"].split("|"))
            score = len(base & other) / len(base | other)
            if score > 0:
                scored.append((round(score, 2), r["rating"], r["title"]))
        scored.sort(reverse = True)
        return [(t, s) for s, _, t in scored[:n]]

    def test_matches_original_algorithm(self):
        for title in ["Inception", "Toy Story", "Alien", "The Godfather", "Amelie", "Heat"]:
            fast = recommender.recommend(self.df, self.index, title, 15)
            self.assertEqual(list(zip(fast["title"], fast["similarity"])), self.referenceRecommend(title, 15), title)

    def test_never_recommends_itself(self):
        result = recommender.recommend(self.df, self.index, "Inception", 20)
        self.assertNotIn("Inception (2010)", set(result["title"]))
        self.assertIsNone(recommender.recommend(self.df, self.index, "No such movies", 5))

    def test_shared_genres_explain_match(self):
        result = recommender.recommend(self.df, self.index, "Toy Story", 5)
        for shared in result["shared"]:
            self.assertTrue(shared)

    def test_jaccard(self):
        self.assertEqual(recommender.jaccard({"a", "b"}, {"b", "c"}), 1 / 3)
        self.assertEqual(recommender.jaccard(set(), set()), 0.0)


class GraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = data.loadData()
        cls.graph = recommender.buildGraph(cls.df)

    def test_undirected_no_self_loops(self):
        g = self.graph
        self.assertTrue(all(a in g.adj[b] and a != b for a in g.adj for b in g.adj[a]))
        self.assertEqual(g.nodeCount(), len(self.df))

    def test_shortest_path(self):
        a = data.findMovie(self.df, "Toy Story")["title"]
        b = data.findMovie(self.df, "Alien")["title"]
        path = self.graph.shortestPath(a, b)
        self.assertEqual(path[0], a)
        self.assertEqual(path[-1], b)
        for x, y in zip(path, path[1:]):
            self.assertIn(y, self.graph.adj[x])

    def test_graph_recommend(self):
        result = recommender.graphRecommend(self.graph, self.df, "Inception", 10)
        self.assertEqual(len(result), 10)
        self.assertTrue(result["depth"].is_monotonic_increasing)

    def test_small_graph(self):
        g = MovieGraph()
        g.addEdge("A", "B", 0.5)
        g.addEdge("B", "C", 0.5)
        g.addNode("D")
        self.assertEqual(g.shortestPath("A", "C"), ["A", "B", "C"])
        self.assertIsNone(g.shortestPath("A", "D"))
        self.assertEqual(g.edgeCount(), 2)


class HistoryTests(unittest.TestCase):
    def test_stack_order(self):
        h = SearchHistory()
        self.assertIsNone(h.pop())
        h.push("a")
        h.push("b")
        self.assertEqual(h.peek(), "b")
        self.assertEqual(h.items(), ["b", "a"])
        self.assertEqual(h.pop(), "b")
        self.assertEqual(len(h), 1)

    def test_limit(self):
        h = SearchHistory(limit = 3)
        for q in "abcde":
            h.push(q)
        self.assertEqual(h.items(newestFirst = False), ["c", "d", "e"])

    def test_save_and_load(self):
        path = Path(tempfile.mkdtemp()) / "history.json"
        h = SearchHistory()
        h.push("Recommend: Alien (1979)")
        h.save(path)
        again = SearchHistory()
        again.load(path)
        self.assertEqual(again.peek(), "Recommend: Alien (1979)")
        broken = Path(tempfile.mkdtemp()) / "bad.json"
        broken.write_text("not json")
        again.load(broken)   # must not crash


if __name__ == "__main__":
    unittest.main()
