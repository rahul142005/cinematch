import tkinter as tk

from ... import recommender
from ..theme import BG, BLUE, GREEN, LINE, MUTED, ORANGE, WHITE
from ..widgets import Card, Chip, DataTable, FlatButton, StatCard, TitleInput, makeLabel
from .base import Page


class DashboardPage(Page):
    key = "dashboard"
    pageTitle = "Welcome to CineMatch"
    pageSubtitle = "Explore ratings, browse genres and find your next favourite film."

    def build(self):
        app, df = self.app, self.app.df

        # ---------- quick search ----------
        search = Card(self.content, padx = 18, pady = 14)
        search.pack(fill = "x", pady = (0, 14))
        makeLabel(search.body, "What did you watch and love?", 12, WHITE, True).pack(anchor = "w")
        makeLabel(search.body, "Type a few letters, pick a title, and CineMatch suggests what to watch next.",
                  9, MUTED).pack(anchor = "w", pady = (0, 8))
        row = tk.Frame(search.body, bg = search.body.cget("bg"))
        row.pack(fill = "x")
        self.quick = TitleInput(row, app.searchTitles, onSubmit = self.go,
                                placeholder = "e.g. Inception, Toy Story, The Matrix…", width = 50)
        self.quick.pack(side = "left", fill = "x", expand = True)
        FlatButton(row, "Find similar movies", self.go, ORANGE).pack(side = "left", padx = (10, 0))

        # ---------- numbers ----------
        stats = recommender.genreStats(df)
        best = stats[stats["movies"] >= 20]["avgRating"].idxmax()
        cards = tk.Frame(self.content, bg = BG)
        cards.pack(fill = "x", pady = (0, 16))
        items = [("Movies", "{:,}".format(len(df)), WHITE, "with {}+ ratings each".format(app.minRatings)),
                 ("User ratings", "{:,}".format(int(df["votes"].sum())), BLUE, "from MovieLens users"),
                 ("Average rating", "{:.2f} / 5".format(df["rating"].mean()), ORANGE, "across all movies"),
                 ("Best genre", best, GREEN, "{:.2f} average".format(stats.loc[best, "avgRating"]))]
        for column, (label, value, color, note) in enumerate(items):
            cards.grid_columnconfigure(column, weight = 1, uniform = "stat")
            StatCard(cards, label, value, color, note).grid(row = 0, column = column, sticky = "nsew",
                                                            padx = (0 if column == 0 else 12, 0))

        # ---------- top 5 and genres ----------
        body = tk.Frame(self.content, bg = BG)
        body.pack(fill = "both", expand = True)
        body.grid_columnconfigure(0, weight = 3)
        body.grid_columnconfigure(1, weight = 2, minsize = 260)
        body.grid_rowconfigure(1, weight = 1)

        makeLabel(body, "Top 5 by weighted score", 12, WHITE, True).grid(row = 0, column = 0, sticky = "w", pady = (0, 8))
        table = DataTable(body, [("rank", "#", 44, "center"), ("title", "Title", 300, "w"),
                                 ("genres", "Genres", 200, "w"), ("rating", "Rating", 80, "center")],
                          height = 5, footer = False, actions = app.movieActions())
        table.grid(row = 1, column = 0, sticky = "nsew", padx = (0, 18))
        top = recommender.topRated(df, 5, rankBy = "score")
        table.setRows([(i, r["title"], r["genres"], app.fmtRating(r["rating"]))
                       for i, (_, r) in enumerate(top.iterrows(), start = 1)])

        makeLabel(body, "Browse a genre", 12, WHITE, True).grid(row = 0, column = 1, sticky = "w", pady = (0, 8))
        genres = Card(body, padx = 14, pady = 12)
        genres.grid(row = 1, column = 1, sticky = "nsew")
        self.chipBox = genres.body
        self.chips = []
        for genre, count in stats["movies"].items():
            chip = Chip(self.chipBox, "{}  {}".format(genre, count), lambda g = genre: app.openGenre(g), color = LINE)
            self.chips.append(chip)
        self.chipBox.bind("<Configure>", lambda e: self.flowChips(e.width))

        makeLabel(self.content, "Tip: right-click any movie for more options · double-click to find similar films",
                  9, MUTED).pack(anchor = "w", pady = (10, 0))

    def flowChips(self, width):
        """Lay the genre chips out in rows that fit the card width."""
        x = y = 0
        rowHeight = 0
        for chip in self.chips:
            w, h = chip.winfo_reqwidth(), chip.winfo_reqheight()
            if x and x + w > width:
                x, y = 0, y + rowHeight + 6
                rowHeight = 0
            chip.place(x = x, y = y)
            x += w + 6
            rowHeight = max(rowHeight, h)
        needed = y + rowHeight
        if int(self.chipBox.cget("height")) != needed:
            self.chipBox.config(height = needed)   # grow the card so no chip is cut off

    def go(self):
        text = self.quick.get()
        if not text:
            self.app.status("Type a movie title first.", ORANGE)
            self.quick.focusInput()
            return
        self.app.recommendFor(text)

    def onShow(self):
        self.quick.focusInput()
