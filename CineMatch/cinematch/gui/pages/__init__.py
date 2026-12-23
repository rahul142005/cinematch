"""One module per screen of the app."""

from .charts import ChartsPage
from .dashboard import DashboardPage
from .genres import GenresPage
from .history import HistoryPage
from .network import NetworkPage
from .recommend import RecommendPage
from .top_rated import TopRatedPage

__all__ = ["DashboardPage", "TopRatedPage", "GenresPage", "RecommendPage", "NetworkPage", "ChartsPage", "HistoryPage"]
