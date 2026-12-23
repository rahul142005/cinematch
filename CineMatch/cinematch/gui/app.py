"""CineMatch main window: sidebar navigation, pages, status bar, shortcuts."""

import threading
import tkinter as tk
from tkinter import messagebox

from .. import data
from ..config import APP_NAME, DATA_DIR, HISTORY_FILE, MIN_RATINGS, ensureOutputDirs
from ..recommender import buildGraph
from ..structures import SearchHistory
from .dialogs import MovieDialog, Splash
from .pages import (ChartsPage, DashboardPage, GenresPage, HistoryPage, NetworkPage, RecommendPage,
                    TopRatedPage)
from .theme import (BG, FAINT, LINE, MUTED, ORANGE, PANEL, SIDEBAR, WHITE, enableHighDpi, font, initTheme,
                    shortcutKey, shortcutLabel)

# sidebar: (section heading, [(page class, icon, label), ...])
NAVIGATION = [
    ("", [(DashboardPage, "⌂", "Dashboard")]),
    ("DISCOVER", [(TopRatedPage, "★", "Top Rated"), (GenresPage, "▦", "Genres"),
                  (RecommendPage, "✦", "Recommendations"), (NetworkPage, "◎", "Movie Network")]),
    ("INSIGHTS", [(ChartsPage, "▥", "Charts"), (HistoryPage, "↺", "Search History")]),
]


class CineMatchApp:
    def __init__(self, root, df, index, graph):
        self.root = root
        self.df = df
        self.index = index
        self.graph = graph
        self.minRatings = MIN_RATINGS
        self.ratingOf = dict(zip(df["title"], df["rating"]))
        self.rows = df.set_index("title")
        ranked = df.sort_values(["score", "votes"], ascending = False)["title"]
        self.rankByScore = {title: position for position, title in enumerate(ranked, start = 1)}
        # titles for the auto-complete boxes, most-rated first
        byVotes = df.sort_values("votes", ascending = False)["title"].tolist()
        self.lowerTitles = [(t.lower(), t) for t in byVotes]

        self.history = SearchHistory()
        self.history.load(HISTORY_FILE)
        self.pages = {}
        self.navItems = {}
        self.current = None
        self.statusJob = None

        root.title(APP_NAME + " · Movie Recommendation System")
        root.geometry("1240x780")
        root.minsize(1040, 660)
        root.configure(bg = BG)
        self.buildLayout()
        for _, items in NAVIGATION:
            for pageClass, _, _ in items:
                page = pageClass(self.container, self)
                page.grid(row = 0, column = 0, sticky = "nsew")
                self.pages[pageClass.key] = page
        self.bindShortcuts()
        root.protocol("WM_DELETE_WINDOW", self.quit)
        self.show("dashboard")

    # --------------------------------------------------
    # layout
    # --------------------------------------------------

    def buildLayout(self):
        root = self.root
        root.grid_columnconfigure(1, weight = 1)
        root.grid_rowconfigure(0, weight = 1)

        self.sidebar = tk.Frame(root, bg = SIDEBAR, width = 240)
        self.sidebar.grid(row = 0, column = 0, rowspan = 2, sticky = "ns")
        self.sidebar.pack_propagate(False)

        logo = tk.Frame(self.sidebar, bg = SIDEBAR)
        logo.pack(fill = "x", padx = 24, pady = (26, 2))
        tk.Label(logo, text = "CINE", bg = SIDEBAR, fg = WHITE, font = font(21, True)).pack(side = "left")
        tk.Label(logo, text = "MATCH", bg = SIDEBAR, fg = ORANGE, font = font(21, True)).pack(side = "left")
        tk.Label(self.sidebar, text = "Movie recommendation system", bg = SIDEBAR, fg = MUTED,
                 font = font(9)).pack(anchor = "w", padx = 25, pady = (0, 18))

        number = 1
        key = shortcutLabel(root)
        for section, items in NAVIGATION:
            if section:
                tk.Label(self.sidebar, text = section, bg = SIDEBAR, fg = FAINT, font = font(8, True)).pack(
                    anchor = "w", padx = 25, pady = (14, 4))
            for pageClass, icon, label in items:
                self.addNav(pageClass.key, icon, label, "{}{}".format(key, number))
                number += 1

        info = tk.Frame(self.sidebar, bg = PANEL, padx = 14, pady = 10)
        info.pack(side = "bottom", fill = "x", padx = 16, pady = 16)
        tk.Label(info, text = "DATASET", bg = PANEL, fg = FAINT, font = font(8, True)).pack(anchor = "w")
        tk.Label(info, text = "MovieLens ml-latest-small", bg = PANEL, fg = WHITE, font = font(9, True)).pack(anchor = "w")
        tk.Label(info, text = "{:,} movies · {} genres".format(len(self.df), len(self.index)),
                 bg = PANEL, fg = MUTED, font = font(9)).pack(anchor = "w")

        self.container = tk.Frame(root, bg = BG)
        self.container.grid(row = 0, column = 1, sticky = "nsew")
        self.container.grid_rowconfigure(0, weight = 1)
        self.container.grid_columnconfigure(0, weight = 1)

        status = tk.Frame(root, bg = SIDEBAR, highlightthickness = 0)
        status.grid(row = 1, column = 1, sticky = "ew")
        tk.Frame(status, bg = LINE, height = 1).pack(fill = "x", side = "top")
        self.statusBar = tk.Label(status, text = "Ready", bg = SIDEBAR, fg = MUTED, font = font(9),
                                  anchor = "w", padx = 18, pady = 6)
        self.statusBar.pack(side = "left", fill = "x", expand = True)
        tk.Label(status, text = "{}K  quick search     {}1-7  switch pages".format(key, key), bg = SIDEBAR,
                 fg = FAINT, font = font(9), padx = 18).pack(side = "right")

    def addNav(self, key, icon, text, shortcut):
        item = tk.Frame(self.sidebar, bg = SIDEBAR, cursor = "hand2")
        item.pack(fill = "x", padx = (0, 12))
        accent = tk.Frame(item, bg = SIDEBAR, width = 4)
        accent.pack(side = "left", fill = "y")
        iconLabel = tk.Label(item, text = icon, bg = SIDEBAR, fg = MUTED, font = font(12), width = 2)
        iconLabel.pack(side = "left", padx = (16, 6), pady = 9)
        textLabel = tk.Label(item, text = text, bg = SIDEBAR, fg = MUTED, font = font(11), anchor = "w")
        textLabel.pack(side = "left", fill = "x", expand = True)
        hint = tk.Label(item, text = shortcut, bg = SIDEBAR, fg = SIDEBAR, font = font(8))
        hint.pack(side = "right", padx = (0, 10))
        parts = (item, iconLabel, textLabel, hint)
        self.navItems[key] = (parts, accent)

        def paint(hover):
            if self.current == key:
                return
            for part in parts:
                part.config(bg = PANEL if hover else SIDEBAR)
            hint.config(fg = FAINT if hover else SIDEBAR)

        for part in parts:
            part.bind("<Button-1>", lambda e: self.show(key))
            part.bind("<Enter>", lambda e: paint(True))
            part.bind("<Leave>", lambda e: paint(False))

    def show(self, key):
        self.current = key
        for name, (parts, accent) in self.navItems.items():
            active = name == key
            item, iconLabel, textLabel, hint = parts
            for part in parts:
                part.config(bg = PANEL if active else SIDEBAR)
            accent.config(bg = ORANGE if active else SIDEBAR)
            iconLabel.config(fg = ORANGE if active else MUTED)
            textLabel.config(fg = WHITE if active else MUTED, font = font(11, active))
            hint.config(fg = PANEL if active else SIDEBAR)
        page = self.pages[key]
        page.tkraise()
        page.onShow()

    def bindShortcuts(self):
        mod = shortcutKey(self.root)
        keys = [page for _, items in NAVIGATION for page, _, _ in items]
        for number, pageClass in enumerate(keys, start = 1):
            self.root.bind_all("<{}-Key-{}>".format(mod, number), lambda e, k = pageClass.key: self.show(k))
        for letter in ("k", "K", "f", "F"):
            self.root.bind_all("<{}-Key-{}>".format(mod, letter), lambda e: self.quickSearch())

    def quickSearch(self):
        self.show("recommend")
        self.pages["recommend"].input.focusInput()

    # --------------------------------------------------
    # shared helpers used by the pages
    # --------------------------------------------------

    def status(self, message, color = MUTED):
        if self.statusJob:
            self.root.after_cancel(self.statusJob)
        self.statusBar.config(text = message, fg = color)
        self.statusJob = self.root.after(6000, lambda: self.statusBar.config(text = "Ready", fg = MUTED))

    def fmtRating(self, value):
        return "★ {:.2f}".format(float(value))

    def fmtVotes(self, value):
        return "-" if value is None or value != value else "{:,}".format(int(value))

    def searchTitles(self, text, limit = 8):
        text = text.strip().lower()
        if not text:
            return []
        starts = [t for low, t in self.lowerTitles if low.startswith(text)]
        inside = [t for low, t in self.lowerTitles if text in low and not low.startswith(text)]
        return (starts + inside)[:limit]

    def findMovie(self, text):
        return data.findMovie(self.df, text) if text else None

    def movieRow(self, title):
        row = self.rows.loc[title]
        return {"title": title, "genres": row["genres"], "rating": row["rating"], "votes": row["votes"],
                "year": row["year"], "score": row["score"]}

    def rankOf(self, title):
        return self.rankByScore.get(title, 0)

    def movieActions(self):
        """Right-click menu used by every movie table. The first entry is the double-click action."""
        return [("Find similar movies", self.recommendFor),
                ("Explore in network", self.exploreFor),
                ("Movie details…", self.showDetails),
                ("-", None),
                ("Copy title", self.copyTitle)]

    @staticmethod
    def titleOf(value):
        return value.get("title") if isinstance(value, dict) else value

    # ---------- cross-page actions ----------

    def recommendFor(self, value):
        title = self.titleOf(value)
        if not title:
            return
        page = self.pages["recommend"]
        page.setMovie(title)
        self.show("recommend")
        page.run()

    def exploreFor(self, value):
        title = self.titleOf(value)
        if not title:
            return
        self.show("network")
        self.pages["network"].exploreFrom(title)

    def openGenre(self, genre):
        self.show("genres")
        self.pages["genres"].select([genre])

    def showDetails(self, value):
        title = self.titleOf(value)
        if title and title in self.rows.index:
            MovieDialog(self, title)

    def copyTitle(self, value):
        title = self.titleOf(value)
        if title:
            self.root.clipboard_clear()
            self.root.clipboard_append(title)
            self.status("Copied: " + title)

    # ---------- search history (stack) ----------

    def record(self, query):
        if self.history.peek() == query:     # don't stack the same search twice in a row
            return
        self.history.push(query)
        self.saveHistory()
        if "history" in self.pages:
            self.pages["history"].refresh()

    def saveHistory(self):
        self.history.save(HISTORY_FILE)

    def rerun(self, row):
        """Run a search from the history page again."""
        query = row.get("query", "") if isinstance(row, dict) else str(row)
        kind, _, value = query.partition(": ")
        if kind == "Top Rated":
            words = value.split()
            how = "weighted" if "(weighted)" in value else "average"
            if words and words[0].isdigit():
                self.pages["top"].setQuery(int(words[0]), how)
            self.show("top")
            self.pages["top"].run()
        elif kind == "Genre":
            mode = "all"
            if value.endswith(")") and " (" in value:
                value, _, tail = value.rpartition(" (")
                mode = tail[:-1]
            self.show("genres")
            self.pages["genres"].select(value.split(" + "), mode)
        elif kind == "Recommend":
            self.recommendFor(value)
        elif kind == "Network":
            self.exploreFor(value)
        elif kind == "Path":
            parts = value.split(" -> ")
            if len(parts) == 2:
                self.pages["network"].setPath(parts[0], parts[1])
                self.show("network")
                self.pages["network"].path()

    def quit(self):
        self.saveHistory()
        self.root.destroy()


# --------------------------------------------------
# start-up
# --------------------------------------------------

def loadEverything(result):
    """Runs in a background thread so the splash screen stays responsive."""
    try:
        df = data.loadData(DATA_DIR)
        index = data.buildGenreIndex(df)
        graph = buildGraph(df)
        result["value"] = (df, index, graph)
    except Exception as error:   # handed back to the main thread
        result["error"] = error


def main():
    enableHighDpi()
    ensureOutputDirs()
    root = tk.Tk()
    root.withdraw()
    initTheme(root)
    splash = Splash(root)
    result = {}
    worker = threading.Thread(target = loadEverything, args = (result,), daemon = True)
    worker.start()

    def waitForData():
        if worker.is_alive():
            root.after(60, waitForData)
            return
        splash.close()
        if "error" in result:
            error = result["error"]
            if isinstance(error, FileNotFoundError):
                text = ("Could not find the movie data.\n\nPut the MovieLens 'ml-latest-small' folder "
                        "(movies.csv and ratings.csv) here:\n{}\n\n{}".format(DATA_DIR, error))
            else:
                text = "Something went wrong while loading the data:\n\n{}".format(error)
            messagebox.showerror(APP_NAME, text)
            root.destroy()
            return
        CineMatchApp(root, *result["value"])
        root.deiconify()
        root.lift()
        root.focus_force()

    root.after(60, waitForData)
    root.mainloop()


if __name__ == "__main__":
    main()
