import tkinter as tk
from tkinter import messagebox

from ... import recommender
from ..widgets import Card, DataTable, FlatButton, Segmented, makeLabel, makeSpinbox
from .base import Page


class TopRatedPage(Page):
    key = "top"
    pageTitle = "Top Rated Movies"
    pageSubtitle = "Rank by plain average, or by weighted score so films with few ratings don't jump the queue."

    def build(self):
        app = self.app
        bar = Card(self.content, padx = 16, pady = 12)
        bar.pack(fill = "x", pady = (0, 12))
        row = bar.body

        makeLabel(row, "Show top").pack(side = "left")
        self.count = tk.StringVar(value = "25")
        spin = makeSpinbox(row, self.count, 1, len(app.df), 5)
        spin.pack(side = "left", padx = (8, 20), ipady = 3)
        makeLabel(row, "Minimum rating").pack(side = "left")
        self.minimum = tk.StringVar(value = "0")
        spinMin = makeSpinbox(row, self.minimum, 0, 5, 0.5)
        spinMin.pack(side = "left", padx = (8, 20), ipady = 3)
        makeLabel(row, "Rank by").pack(side = "left")
        self.rankBy = Segmented(row, [("rating", "Average"), ("score", "Weighted")], "rating",
                                lambda key: self.run())
        self.rankBy.pack(side = "left", padx = (8, 20))
        FlatButton(row, "Show movies", self.run).pack(side = "right")
        for widget in (spin, spinMin):
            widget.bind("<Return>", lambda e: self.run())

        self.tableView = self.table(
            DataTable, self.content,
            [("rank", "#", 50, "center"), ("title", "Title", 340, "w"), ("genres", "Genres", 250, "w"),
             ("rating", "Rating", 90, "center"), ("votes", "Ratings", 90, "center"), ("score", "Weighted", 90, "center")],
            actions = app.movieActions(), exportName = "top_rated",
            hint = "click a heading to sort · double-click for similar films · right-click for more")
        self.tableView.pack(fill = "both", expand = True)
        self.run(log = False)

    def run(self, log = True):
        try:
            n = int(float(self.count.get()))
            minRating = float(self.minimum.get())
            if n < 1 or not 0 <= minRating <= 5:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid input", "Enter a whole number of movies (1 or more) and a minimum rating from 0 to 5.")
            return
        result = recommender.topRated(self.app.df, n, minRating, rankBy = self.rankBy.value)
        rows = [(i, r["title"], r["genres"], self.app.fmtRating(r["rating"]), self.app.fmtVotes(r["votes"]),
                 "{:.2f}".format(r["score"])) for i, (_, r) in enumerate(result.iterrows(), start = 1)]
        self.tableView.setRows(rows, emptyText = "No movies have a rating that high.")
        if log:
            how = "weighted" if self.rankBy.value == "score" else "average"
            self.app.record("Top Rated: {} movies ({})".format(n, how))
        self.app.status("Showing {} movies.".format(len(rows)))

    def setQuery(self, n, how):
        self.count.set(str(n))
        self.rankBy.set("score" if how == "weighted" else "rating")
