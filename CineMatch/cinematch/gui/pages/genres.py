import tkinter as tk

from ... import recommender
from ...data import formatGenres
from ..theme import BG, BLUE, MUTED, PANEL, WHITE, font
from ..widgets import (Card, DataTable, LinkButton, Segmented, addPlaceholder, makeCombo, makeEntry,
                       makeLabel)
from .base import Page

SORTS = ["Highest rated", "Weighted score", "Most rated", "Newest first", "Oldest first", "Title A-Z"]
MINIMUMS = ["Any rating", "3.0 and up", "3.5 and up", "4.0 and up"]
EMPTY = "Pick one or more genres on the left to see their movies."


class GenresPage(Page):
    key = "genres"
    pageTitle = "Explore by Genre"
    pageSubtitle = "Pick genres on the left, then narrow down with the filters."

    def build(self):
        app = self.app
        self.result = None
        self.lastLogged = None

        # ---------- left: genre picker ----------
        left = Card(self.content, padx = 14, pady = 14)
        left.pack(side = "left", fill = "y", padx = (0, 18))
        makeLabel(left.body, "GENRES", 9, MUTED, True).pack(anchor = "w")
        makeLabel(left.body, "Click to select, click again to remove", 8, MUTED).pack(anchor = "w", pady = (2, 8))

        self.names = sorted(app.index.keys())
        listFrame = tk.Frame(left.body, bg = PANEL)
        listFrame.pack(fill = "y", expand = True)
        self.genreList = tk.Listbox(listFrame, width = 22, bg = PANEL, fg = WHITE, selectbackground = BLUE,
                                    selectforeground = WHITE, relief = "flat", highlightthickness = 0, bd = 0,
                                    activestyle = "none", exportselection = False, selectmode = "multiple",
                                    font = font(11))
        for g in self.names:
            self.genreList.insert("end", "  {}  ({})".format(g, len(app.index[g])))
        self.genreList.pack(side = "left", fill = "y", expand = True)
        self.genreList.bind("<<ListboxSelect>>", lambda e: self.run())

        makeLabel(left.body, "MOVIES MUST HAVE", 9, MUTED, True).pack(anchor = "w", pady = (12, 6))
        self.match = Segmented(left.body, [("all", "All selected"), ("any", "Any selected")], "all",
                               lambda key: self.run())
        self.match.pack(anchor = "w")
        LinkButton(left.body, "✕  Clear selection", self.clear).pack(anchor = "w", pady = (12, 0))

        # ---------- right: summary, filters, table ----------
        right = tk.Frame(self.content, bg = BG)
        right.pack(side = "left", fill = "both", expand = True)
        self.heading = makeLabel(right, "No genre selected", 15, WHITE, True)
        self.heading.pack(anchor = "w")
        self.summary = makeLabel(right, "Your results will appear here.", 10, MUTED)
        self.summary.pack(anchor = "w", pady = (2, 10))

        bar = Card(right, padx = 14, pady = 10)
        bar.pack(fill = "x", pady = (0, 12))
        self.filterText = tk.StringVar()
        entry = makeEntry(bar.body, self.filterText, 20)
        entry.pack(side = "left", ipady = 4)
        addPlaceholder(entry, self.filterText, "Filter by title…")
        makeLabel(bar.body, "Sort").pack(side = "left", padx = (16, 6))
        self.sort = tk.StringVar(value = SORTS[0])
        makeCombo(bar.body, self.sort, SORTS, 14, self.show).pack(side = "left")
        makeLabel(bar.body, "Rating").pack(side = "left", padx = (16, 6))
        self.minimum = tk.StringVar(value = MINIMUMS[0])
        makeCombo(bar.body, self.minimum, MINIMUMS, 11, self.show).pack(side = "left")
        LinkButton(bar.body, "Reset filters", self.resetFilters).pack(side = "right")
        self.filterText.trace_add("write", lambda *a: self.show())

        self.tableView = self.table(
            DataTable, right,
            [("rank", "#", 50, "center"), ("title", "Title", 320, "w"), ("genres", "Genres", 250, "w"),
             ("rating", "Rating", 90, "center"), ("votes", "Ratings", 90, "center")],
            actions = app.movieActions(), exportName = "genre_movies", emptyText = EMPTY,
            hint = "double-click for similar films · right-click for more")
        self.tableView.pack(fill = "both", expand = True)

    # ---------- actions ----------

    def chosen(self):
        return [self.names[i] for i in self.genreList.curselection()]

    def select(self, genres, mode = "all"):
        """Select genres from outside the page (dashboard chips, search history)."""
        self.genreList.selection_clear(0, "end")
        for genre in genres:
            if genre in self.names:
                self.genreList.selection_set(self.names.index(genre))
        if genres and genres[0] in self.names:
            self.genreList.see(self.names.index(genres[0]))
        self.match.set(mode)
        self.lastLogged = None
        self.run()

    def clear(self):
        self.genreList.selection_clear(0, "end")
        self.run(log = False)

    def resetFilters(self):
        self.sort.set(SORTS[0])
        self.minimum.set(MINIMUMS[0])
        self.filterText.set("")   # triggers show()

    def run(self, log = True):
        chosen = self.chosen()
        if not chosen:
            self.result = None
            self.tableView.clear(EMPTY)
            self.heading.config(text = "No genre selected")
            self.summary.config(text = "Your results will appear here.")
            return
        mode = self.match.value
        self.result = recommender.filterByGenres(self.app.df, self.app.index, chosen, mode)
        self.show()
        label = " + ".join(chosen) + (" ({})".format(mode) if len(chosen) > 1 else "")
        if log and label != self.lastLogged:
            self.app.record("Genre: " + label)
            self.lastLogged = label

    def show(self):
        chosen = self.chosen()
        if not chosen or self.result is None:
            return
        data = self.result
        text = self.filterText.get().strip().lower()
        if text:
            data = data[data["title"].str.lower().str.contains(text, regex = False)]
        minimum = self.minimum.get()
        if minimum != MINIMUMS[0]:
            data = data[data["rating"] >= float(minimum.split()[0])]
        order = {"Weighted score": ("score", False), "Most rated": ("votes", False),
                 "Newest first": ("year", False), "Oldest first": ("year", True)}
        sort = self.sort.get()
        if sort in order:
            column, ascending = order[sort]
            data = data.sort_values(column, ascending = ascending)
        elif sort == "Title A-Z":
            data = data.sort_values("title", key = lambda s: s.str.lower())
        else:
            data = data.sort_values("rating", ascending = False)

        rows = [(i, r["title"], formatGenres(r["genres"]), self.app.fmtRating(r["rating"]), self.app.fmtVotes(r["votes"]))
                for i, (_, r) in enumerate(data.iterrows(), start = 1)]
        self.tableView.setRows(rows, emptyText = "No movies match these filters.")

        joiner = "  +  " if self.match.value == "all" else "  or  "
        self.heading.config(text = joiner.join(chosen))
        if data.empty:
            hint = "Try 'Any selected'" if len(chosen) > 1 and self.match.value == "all" else "Try clearing the filters"
            self.summary.config(text = "No movies match. " + hint + ".")
        else:
            best = data.loc[data["rating"].idxmax()]
            self.summary.config(text = "{:,} movies   ·   average rating {:.2f}   ·   best: {}".format(
                len(data), data["rating"].mean(), best["title"]))
