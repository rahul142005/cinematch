"""CineMatch - a movie recommendation system built on the MovieLens dataset.

Modules
    config       paths and settings
    data         loading MovieLens, genre index, title search
    structures   SearchHistory (stack) and MovieGraph (graph + BFS)
    recommender  top rated, genre filters, Jaccard and graph recommendations
    charts       matplotlib charts
    cli          console demo
    gui          Tkinter desktop app
"""

from .config import APP_NAME, APP_VERSION
from .data import buildGenreIndex, findMovie, formatGenres, loadData, searchTitles
from .recommender import (buildGraph, filterByGenre, filterByGenres, genreStats, graphRecommend,
                          recommend, topRated)
from .structures import MovieGraph, SearchHistory

__all__ = [
    "APP_NAME", "APP_VERSION",
    "loadData", "buildGenreIndex", "findMovie", "formatGenres", "searchTitles",
    "topRated", "filterByGenre", "filterByGenres", "recommend", "buildGraph", "graphRecommend",
    "genreStats", "MovieGraph", "SearchHistory",
]
