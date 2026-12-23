import math
import tkinter as tk

from ... import recommender
from ..theme import BG, BLUE, GREEN, LINE, MUTED, ORANGE, PANEL, WHITE, font
from ..widgets import Card, DataTable, FlatButton, TitleInput
from .base import Page

EMPTY = "Pick a movie above to see its neighbours in the graph."
EDGE = "#4A5A7A"


def shorten(text, limit):
    return text if len(text) <= limit else text[:limit - 1] + "…"


class NetworkPage(Page):
    key = "network"
    pageTitle = "Movie Network"
    pageSubtitle = ""

    def build(self):
        app = self.app
        self.subtitleLabel.config(text = "A graph of {:,} movies and {:,} links. Each movie is linked to the films "
                                         "with the most similar genres.".format(app.graph.nodeCount(), app.graph.edgeCount()))
        self.view = None

        bar = Card(self.content, padx = 16, pady = 12)
        bar.pack(fill = "x", pady = (0, 12))
        bar.body.grid_columnconfigure(0, weight = 1)
        bar.body.grid_columnconfigure(1, weight = 1)
        self.fromInput = TitleInput(bar.body, app.searchTitles, "FROM MOVIE", onSubmit = self.neighbours,
                                    placeholder = "Movie to explore from…")
        self.fromInput.grid(row = 0, column = 0, sticky = "new", padx = (0, 14))
        self.toInput = TitleInput(bar.body, app.searchTitles, "TO MOVIE  (only for Find connection)",
                                  onSubmit = self.path, placeholder = "Second movie…")
        self.toInput.grid(row = 0, column = 1, sticky = "new", padx = (0, 14))
        buttons = tk.Frame(bar.body, bg = PANEL)
        buttons.grid(row = 0, column = 2, sticky = "s")
        FlatButton(buttons, "Explore neighbours", self.neighbours, ORANGE).pack(side = "left")
        FlatButton(buttons, "Find connection", self.path).pack(side = "left", padx = (8, 0))

        body = tk.Frame(self.content, bg = BG)
        body.pack(fill = "both", expand = True)
        body.grid_columnconfigure(0, weight = 5)
        body.grid_columnconfigure(1, weight = 4, minsize = 320)
        body.grid_rowconfigure(0, weight = 1)
        self.tableView = self.table(
            DataTable, body,
            [("step", "#", 44, "center"), ("title", "Title", 230, "w"), ("link", "Link", 90, "center"),
             ("match", "Match", 70, "center"), ("rating", "Rating", 80, "center")],
            actions = [("Explore from this movie", lambda row: self.exploreFrom(row["title"]))] + app.movieActions(),
            exportName = "network", emptyText = EMPTY, hint = "double-click to explore from a movie")
        self.tableView.grid(row = 0, column = 0, sticky = "nsew", padx = (0, 14))
        self.canvas = tk.Canvas(body, bg = PANEL, highlightthickness = 1, highlightbackground = LINE)
        self.canvas.grid(row = 0, column = 1, sticky = "nsew")
        self.canvas.bind("<Configure>", lambda e: self.draw())

    def onShow(self):
        if not self.fromInput.get():
            self.fromInput.focusInput()

    # ---------- actions ----------

    def exploreFrom(self, title):
        self.fromInput.set(title)
        self.neighbours()

    def neighbours(self):
        app = self.app
        text = self.fromInput.get()
        if not text:
            app.status("Type a movie in the From box first.", ORANGE)
            self.fromInput.focusInput()
            return
        movie = app.findMovie(text)
        if movie is None:
            self.showNothing("No movie matches '{}'.".format(text))
            app.status("Movie not found. Pick one from the suggestions.", ORANGE)
            return
        title = movie["title"]
        result = recommender.graphRecommend(app.graph, app.df, title, 15)
        self.fromInput.set(title)
        rows = [(i, r["title"], "Direct" if r["depth"] == 1 else "2 steps",
                 "{:.0f}%".format(r["score"] * 100), app.fmtRating(r["rating"]))
                for i, (_, r) in enumerate(result.iterrows(), start = 1)]
        self.tableView.setRows(rows, emptyText = "This movie has no links.")
        self.view = {"mode": "ego", "center": title, "items": app.graph.neighbors(title)[:8],
                     "total": app.graph.degree(title)}
        self.draw()
        app.record("Network: " + title)
        app.status("{} is linked to {} movies. Click a dot in the picture to move there.".format(title, self.view["total"]))

    def path(self):
        app = self.app
        a = app.findMovie(self.fromInput.get())
        b = app.findMovie(self.toInput.get())
        if a is None or b is None:
            app.status("Enter two movies (From and To) and pick them from the suggestions.", ORANGE)
            (self.fromInput if a is None else self.toInput).focusInput()
            return
        self.fromInput.set(a["title"])
        self.toInput.set(b["title"])
        route = app.graph.shortestPath(a["title"], b["title"])
        if route is None:
            self.showNothing("No connection found between these two movies.")
            app.status("These two movies are not connected in the graph.", ORANGE)
            return
        rows, weights = [], [None]
        for position, title in enumerate(route):
            if position == 0:
                link, match = "Start", "-"
            else:
                weight = app.graph.adj[route[position - 1]][title]
                weights.append(weight)
                link = "Goal" if position == len(route) - 1 else "Step {}".format(position)
                match = "{:.0f}%".format(weight * 100)
            rows.append((position + 1, title, link, match, app.fmtRating(app.ratingOf[title])))
        self.tableView.setRows(rows, accent = {0, len(rows) - 1})
        self.view = {"mode": "path", "titles": route, "weights": weights}
        self.draw()
        app.record("Path: {} -> {}".format(a["title"], b["title"]))
        steps = len(route) - 1
        app.status("Connected in {} step{}.".format(steps, "" if steps == 1 else "s"))

    def showNothing(self, message):
        self.view = None
        self.tableView.clear(message)
        self.draw()

    def setPath(self, start, goal):
        self.fromInput.set(start)
        self.toInput.set(goal)

    # ---------- picture ----------

    def node(self, x, y, radius, color, title):
        """A clickable dot: clicking it explores the graph from that movie."""
        tag = "node{}".format(len(self.canvas.find_all()))
        self.canvas.create_oval(x - radius, y - radius, x + radius, y + radius, fill = color,
                                outline = PANEL, width = 2, tags = (tag, "node"))
        self.canvas.tag_bind(tag, "<Button-1>", lambda e: self.exploreFrom(title))
        self.canvas.tag_bind(tag, "<Enter>", lambda e: self.canvas.config(cursor = "hand2"))
        self.canvas.tag_bind(tag, "<Leave>", lambda e: self.canvas.config(cursor = ""))

    def draw(self):
        canvas = self.canvas
        canvas.delete("all")
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width < 60 or height < 60:
            return
        view = self.view
        if view is None:
            canvas.create_text(width / 2, height / 2 - 10, text = "◎", fill = LINE, font = font(36))
            canvas.create_text(width / 2, height / 2 + 30, text = "The network picture appears here.",
                               fill = MUTED, font = font(11))
            return
        if view["mode"] == "ego":
            self.drawEgo(view, width, height)
        else:
            self.drawPath(view, width, height)

    def drawEgo(self, view, width, height):
        canvas = self.canvas
        cx, cy = width / 2, height / 2
        rx, ry = max(width / 2 - 110, 40), max(height / 2 - 60, 40)
        items = view["items"]
        for i, (title, weight) in enumerate(items):
            angle = -math.pi / 2 + 2 * math.pi * i / max(len(items), 1)
            x, y = cx + rx * math.cos(angle), cy + ry * math.sin(angle)
            canvas.create_line(cx, cy, x, y, fill = EDGE, width = 1 + 3 * weight)
            canvas.create_text((cx + x) / 2, (cy + y) / 2, text = "{:.0f}%".format(weight * 100),
                               fill = MUTED, font = font(8))
            self.node(x, y, 8, BLUE, title)
            cosine, sine = math.cos(angle), math.sin(angle)
            if cosine > 0.3:
                tx, ty, anchor = x + 13, y, "w"
            elif cosine < -0.3:
                tx, ty, anchor = x - 13, y, "e"
            else:
                tx, ty, anchor = x, (y - 13 if sine < 0 else y + 13), ("s" if sine < 0 else "n")
            canvas.create_text(tx, ty, text = shorten(title, 20), fill = WHITE, anchor = anchor, font = font(9))
        canvas.create_oval(cx - 18, cy - 18, cx + 18, cy + 18, fill = ORANGE, outline = PANEL, width = 3)
        canvas.create_text(cx, cy + 32, text = shorten(view["center"], max(int(width / 8), 12)),
                           fill = WHITE, font = font(10, True))
        canvas.create_text(12, height - 12, anchor = "sw", fill = MUTED, font = font(8),
                           text = "Closest {} of {} direct links  ·  click a dot to move".format(len(items), view["total"]))

    def drawPath(self, view, width, height):
        canvas = self.canvas
        titles, weights = view["titles"], view["weights"]
        count = len(titles)
        top, bottom, x = 40, height - 40, 50
        gap = min((bottom - top) / max(count - 1, 1), 80)
        startY = top if count > 1 else height / 2
        for i, title in enumerate(titles):
            y = startY + i * gap
            if i > 0:
                canvas.create_line(x, y - gap, x, y, fill = EDGE, width = 1 + 3 * weights[i])
                canvas.create_text(x + 16, y - gap / 2, text = "{:.0f}% match".format(weights[i] * 100),
                                   fill = MUTED, anchor = "w", font = font(8))
            color = ORANGE if i == 0 else (GREEN if i == count - 1 else BLUE)
            self.node(x, y, 9, color, title)
            canvas.create_text(x + 22, y, text = shorten(title, max(int((width - 80) / 7.5), 12)), fill = WHITE,
                               anchor = "w", font = font(10, color != BLUE))
