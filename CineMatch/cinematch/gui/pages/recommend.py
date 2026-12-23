import tkinter as tk
from tkinter import messagebox

from ... import recommender
from ..theme import GOLD, LINE, MUTED, ORANGE, PANEL, WHITE
from ..widgets import Card, Chip, DataTable, FlatButton, LinkButton, TitleInput, makeLabel, makeSpinbox, stars
from .base import Page

EMPTY = "Type a movie above to get recommendations."


class RecommendPage(Page):
    key = "recommend"
    pageTitle = "Movie Recommendations"
    pageSubtitle = "Pick a movie you like. CineMatch finds films with the most similar genres (Jaccard similarity)."

    def build(self):
        app = self.app
        bar = Card(self.content, padx = 16, pady = 12)
        bar.pack(fill = "x", pady = (0, 12))
        bar.body.grid_columnconfigure(0, weight = 1)
        self.input = TitleInput(bar.body, app.searchTitles, "MOVIE YOU LIKE", onSubmit = self.run,
                                placeholder = "Start typing a title…", width = 44)
        self.input.grid(row = 0, column = 0, sticky = "ew")
        count = tk.Frame(bar.body, bg = PANEL)
        count.grid(row = 0, column = 1, sticky = "sw", padx = (16, 0))
        makeLabel(count, "RESULTS", 9, MUTED, True).pack(anchor = "w", pady = (0, 4))
        self.count = tk.StringVar(value = "10")
        spin = makeSpinbox(count, self.count, 1, 50, 1, 4)
        spin.pack(ipady = 5)
        spin.bind("<Return>", lambda e: self.run())
        FlatButton(bar.body, "Find similar movies", self.run, ORANGE).grid(row = 0, column = 2, sticky = "sw", padx = (16, 0))

        # ---------- the chosen movie ----------
        self.seed = Card(self.content, padx = 16, pady = 12)
        self.seedTitle = makeLabel(self.seed.body, "", 14, WHITE, True)
        self.seedTitle.grid(row = 0, column = 0, sticky = "w")
        self.seedInfo = makeLabel(self.seed.body, "", 10, MUTED)
        self.seedInfo.grid(row = 1, column = 0, sticky = "w", pady = (2, 6))
        self.seedChips = tk.Frame(self.seed.body, bg = PANEL)
        self.seedChips.grid(row = 2, column = 0, sticky = "w")
        links = tk.Frame(self.seed.body, bg = PANEL)
        links.grid(row = 0, column = 1, rowspan = 3, sticky = "e")
        self.seed.body.grid_columnconfigure(0, weight = 1)
        LinkButton(links, "Details", lambda: app.showDetails(self.current)).pack(anchor = "e")
        LinkButton(links, "Explore in network  →", lambda: app.exploreFor(self.current)).pack(anchor = "e", pady = (6, 0))
        self.current = None

        self.tableView = self.table(
            DataTable, self.content,
            [("rank", "#", 50, "center"), ("title", "Title", 320, "w"), ("match", "Match", 80, "center"),
             ("shared", "Shared genres", 300, "w"), ("rating", "Rating", 90, "center")],
            actions = app.movieActions(), exportName = "recommendations", emptyText = EMPTY,
            hint = "double-click a movie to use it as the new starting point")
        self.tableView.pack(fill = "both", expand = True)

    def onShow(self):
        if not self.input.get():
            self.input.focusInput()

    def setMovie(self, title):
        self.input.set(title)

    def run(self):
        app = self.app
        self.input.hide()
        text = self.input.get()
        if not text:
            app.status("Type a movie title first.", ORANGE)
            self.input.focusInput()
            return
        try:
            n = int(self.count.get())
            if n < 1:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid input", "Results must be a whole number of 1 or more.")
            return
        movie = app.findMovie(text)
        if movie is None:
            self.seed.pack_forget()
            self.current = None
            self.tableView.clear("No movie matches '{}'. Try fewer letters and pick from the list.".format(text))
            app.status("Movie not found. Try fewer letters, then pick from the suggestions.", ORANGE)
            return

        result = recommender.recommend(app.df, app.index, movie["title"], n)
        self.input.set(movie["title"])
        self.current = movie["title"]
        self.showSeed(movie)
        rows = [(i, r["title"], "{:.0f}%".format(r["similarity"] * 100), r["shared"], app.fmtRating(r["rating"]))
                for i, (_, r) in enumerate(result.iterrows(), start = 1)]
        self.tableView.setRows(rows, emptyText = "No similar movies found.")
        app.record("Recommend: " + movie["title"])
        app.status("Found {} movies similar to {}.".format(len(rows), movie["title"]))

    def showSeed(self, movie):
        year = "" if movie["year"] != movie["year"] else "{:.0f}   ·   ".format(movie["year"])
        self.seedTitle.config(text = "Because you liked  " + movie["title"])
        self.seedInfo.config(fg = GOLD, text = "{}{}  {:.2f}   ·   {:,} ratings".format(
            year, stars(movie["rating"]), movie["rating"], int(movie["votes"])))
        for chip in self.seedChips.winfo_children():
            chip.destroy()
        for genre in movie["genres"].split("|"):
            Chip(self.seedChips, genre, lambda g = genre: self.app.openGenre(g), color = LINE).pack(side = "left", padx = (0, 6))
        if not self.seed.winfo_manager():
            self.seed.pack(fill = "x", pady = (0, 12), before = self.tableView)
