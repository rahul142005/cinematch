"""Pop-up windows: loading splash and movie details."""

import tkinter as tk
from tkinter import ttk

from ..config import APP_NAME, APP_VERSION
from ..recommender import recommend
from .theme import BG, BLUE, GOLD, LINE, MUTED, ORANGE, PANEL, WHITE, font
from .widgets import Chip, FlatButton, makeLabel, stars


class Splash(tk.Toplevel):
    """Small window shown while the dataset and the movie graph are being built."""

    def __init__(self, root):
        tk.Toplevel.__init__(self, root, bg = PANEL)
        self.overrideredirect(True)
        width, height = 380, 170
        x = (self.winfo_screenwidth() - width) // 2
        y = (self.winfo_screenheight() - height) // 3
        self.geometry("{}x{}+{}+{}".format(width, height, x, y))
        box = tk.Frame(self, bg = PANEL, highlightthickness = 1, highlightbackground = LINE)
        box.pack(fill = "both", expand = True)
        logo = tk.Frame(box, bg = PANEL)
        logo.pack(pady = (30, 4))
        tk.Label(logo, text = "CINE", bg = PANEL, fg = WHITE, font = font(24, True)).pack(side = "left")
        tk.Label(logo, text = "MATCH", bg = PANEL, fg = ORANGE, font = font(24, True)).pack(side = "left")
        self.message = makeLabel(box, "Loading MovieLens data…", 10, MUTED)
        self.message.pack()
        self.bar = ttk.Progressbar(box, mode = "indeterminate", length = 260, style = "Splash.Horizontal.TProgressbar")
        self.bar.pack(pady = (14, 0))
        makeLabel(box, "v" + APP_VERSION, 8, MUTED).pack(side = "bottom", anchor = "e", padx = 10, pady = 6)
        self.bar.start(12)
        self.lift()
        self.update()

    def say(self, text):
        self.message.config(text = text)

    def close(self):
        self.bar.stop()
        self.destroy()


class MovieDialog(tk.Toplevel):
    """Everything about one movie, with shortcuts to the other pages."""

    def __init__(self, app, title):
        root = app.root
        tk.Toplevel.__init__(self, root, bg = BG)
        self.app = app
        movie = app.movieRow(title)
        self.title("{} - {}".format(movie["title"], APP_NAME))
        self.transient(root)
        self.resizable(False, False)
        self.bind("<Escape>", lambda e: self.destroy())

        body = tk.Frame(self, bg = BG, padx = 26, pady = 22)
        body.pack(fill = "both", expand = True)

        makeLabel(body, movie["title"], 16, WHITE, True, wraplength = 520, justify = "left").pack(anchor = "w")
        year = "" if movie["year"] != movie["year"] else "{:.0f}   ·   ".format(movie["year"])
        makeLabel(body, "{}{:,} ratings   ·   ranked #{:,} of {:,}".format(
            year, int(movie["votes"]), app.rankOf(movie["title"]), len(app.df)), 10, MUTED).pack(anchor = "w", pady = (2, 12))

        chips = tk.Frame(body, bg = BG)
        chips.pack(anchor = "w", pady = (0, 14))
        for genre in movie["genres"].split("|"):
            Chip(chips, genre, lambda g = genre: self.go(app.openGenre, g)).pack(side = "left", padx = (0, 6))

        scores = tk.Frame(body, bg = PANEL, highlightthickness = 1, highlightbackground = LINE, padx = 18, pady = 12)
        scores.pack(fill = "x")
        for column, (label, value, extra, color) in enumerate([
                ("AVERAGE RATING", "{:.2f}".format(movie["rating"]), stars(movie["rating"]), GOLD),
                ("WEIGHTED SCORE", "{:.2f}".format(movie["score"]), "adjusted for vote count", BLUE),
                ("GRAPH LINKS", str(app.graph.degree(movie["title"])), "similar movies linked", ORANGE)]):
            cell = tk.Frame(scores, bg = PANEL)
            cell.grid(row = 0, column = column, sticky = "w", padx = (0, 34))
            makeLabel(cell, label, 8, MUTED, True).pack(anchor = "w")
            makeLabel(cell, value, 18, color, True).pack(anchor = "w")
            makeLabel(cell, extra, 9, MUTED).pack(anchor = "w")

        makeLabel(body, "MOST SIMILAR", 9, MUTED, True).pack(anchor = "w", pady = (16, 6))
        similar = recommend(app.df, app.index, movie["title"], 5)
        for _, row in similar.iterrows():
            line = tk.Frame(body, bg = BG, cursor = "hand2")
            line.pack(fill = "x", pady = 1)
            name = makeLabel(line, "›  " + row["title"], 10, WHITE)
            name.pack(side = "left")
            detail = makeLabel(line, "{:.0f}% match   ★ {:.2f}".format(row["similarity"] * 100, row["rating"]), 9, MUTED)
            detail.pack(side = "right")
            for widget in (line, name, detail):
                widget.bind("<Button-1>", lambda e, t = row["title"]: self.reopen(t))
            name.bind("<Enter>", lambda e, w = name: w.config(fg = BLUE))
            name.bind("<Leave>", lambda e, w = name: w.config(fg = WHITE))

        buttons = tk.Frame(body, bg = BG)
        buttons.pack(fill = "x", pady = (18, 0))
        FlatButton(buttons, "Find similar movies", lambda: self.go(app.recommendFor, movie["title"]), ORANGE).pack(side = "left")
        FlatButton(buttons, "Explore in network", lambda: self.go(app.exploreFor, movie["title"])).pack(side = "left", padx = 8)
        FlatButton(buttons, "Copy title", lambda: app.copyTitle(movie["title"]), LINE).pack(side = "left")
        FlatButton(buttons, "Close", self.destroy, LINE).pack(side = "right")

        self.update_idletasks()
        x = root.winfo_rootx() + (root.winfo_width() - self.winfo_width()) // 2
        y = root.winfo_rooty() + (root.winfo_height() - self.winfo_height()) // 3
        self.geometry("+{}+{}".format(max(x, 0), max(y, 0)))
        self.focus_set()

    def go(self, action, value):
        self.destroy()
        action(value)

    def reopen(self, title):
        self.destroy()
        self.app.showDetails(title)
