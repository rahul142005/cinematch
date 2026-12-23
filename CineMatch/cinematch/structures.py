"""Data structures used by the recommender.

* SearchHistory - a stack (last in, first out) of the user's searches.
* MovieGraph    - an undirected weighted graph stored as an adjacency dictionary,
                  explored with breadth-first search (BFS) using a queue.
"""

import json
from collections import deque


class SearchHistory:
    """Stack of search strings. The newest search is on top."""

    def __init__(self, limit = 200):
        self._items = []
        self.limit = limit

    def push(self, query):
        self._items.append(query)
        if len(self._items) > self.limit:      # keep the stack from growing forever
            self._items.pop(0)

    def pop(self):
        if self._items:
            return self._items.pop()
        return None

    def peek(self):
        if self._items:
            return self._items[-1]
        return None

    def clear(self):
        self._items = []

    def isEmpty(self):
        return not self._items

    def items(self, newestFirst = True):
        return list(reversed(self._items)) if newestFirst else list(self._items)

    def __len__(self):
        return len(self._items)

    # ---------- saving between sessions ----------

    def save(self, path):
        try:
            path.parent.mkdir(parents = True, exist_ok = True)
            path.write_text(json.dumps(self._items, indent = 2), encoding = "utf-8")
        except OSError:
            pass   # history is a convenience; never crash because of it

    def load(self, path):
        try:
            data = json.loads(path.read_text(encoding = "utf-8"))
        except (OSError, ValueError):
            return
        if isinstance(data, list):
            self._items = [str(item) for item in data][-self.limit:]


# old name kept so older scripts still work
searchHistory = SearchHistory


class MovieGraph:
    """Undirected weighted graph:  title -> {neighbour title: similarity}.

    A movie is a node. An edge means the two movies share genres; its weight
    is their genre similarity (0..1).
    """

    def __init__(self):
        self.adj = {}

    def addNode(self, title):
        self.adj.setdefault(title, {})

    def addEdge(self, a, b, weight):
        self.adj.setdefault(a, {})[b] = weight
        self.adj.setdefault(b, {})[a] = weight

    def hasMovie(self, title):
        return title in self.adj

    def neighbors(self, title):
        return sorted(self.adj.get(title, {}).items(), key = lambda item: item[1], reverse = True)

    def degree(self, title):
        return len(self.adj.get(title, {}))

    def nodeCount(self):
        return len(self.adj)

    def edgeCount(self):
        return sum(len(n) for n in self.adj.values()) // 2

    def bfs(self, start, maxDepth = None, goal = None):
        """Breadth-first search using a queue (deque). Returns {title: (depth, parent)}."""
        seen = {start: (0, None)}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            depth = seen[current][0]
            if current == goal or (maxDepth is not None and depth >= maxDepth):
                continue
            for other in self.adj.get(current, {}):
                if other not in seen:
                    seen[other] = (depth + 1, current)
                    queue.append(other)
        return seen

    def shortestPath(self, start, goal):
        """Fewest hops between two movies, or None if they are not connected."""
        if start not in self.adj or goal not in self.adj:
            return None
        seen = self.bfs(start, goal = goal)
        if goal not in seen:
            return None
        path = [goal]
        while path[-1] != start:
            path.append(seen[path[-1]][1])
        return path[::-1]
