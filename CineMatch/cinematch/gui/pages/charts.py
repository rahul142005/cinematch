import os
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox

from PIL import Image, ImageTk

from ... import charts
from ...config import CHART_DIR
from ..theme import LINE, MUTED, ORANGE, PANEL, font
from ..widgets import FlatButton, LinkButton
from .base import Page

CHARTS = [("top", "Top rated movies"), ("avg", "Average rating by genre"),
          ("count", "Movies per genre"), ("dist", "Rating distribution")]


def openFolder(path):
    path = str(path)
    if sys.platform == "win32":
        os.startfile(path)   # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


class ChartsPage(Page):
    key = "charts"
    pageTitle = "Data Visualisation"
    pageSubtitle = "Charts are drawn from the dataset and saved as PNG files in output/charts."

    def build(self):
        self.source = None
        self.photo = None
        self.currentKey = None
        LinkButton(self.actions, "Open charts folder  ↗", self.openFolder).pack(anchor = "e")

        bar = tk.Frame(self.content, bg = self.content.cget("bg"))
        bar.pack(fill = "x", pady = (0, 12))
        self.buttons = {}
        for key, text in CHARTS:
            button = FlatButton(bar, text, lambda k = key: self.showChart(k), LINE)
            button.pack(side = "left", padx = (0, 8))
            self.buttons[key] = button

        self.area = tk.Frame(self.content, bg = PANEL, highlightthickness = 1, highlightbackground = LINE)
        self.area.pack(fill = "both", expand = True)
        self.label = tk.Label(self.area, bg = PANEL, fg = MUTED, font = font(11), text = "Choose a chart above.")
        self.label.place(relx = 0.5, rely = 0.5, anchor = "center")
        self.area.bind("<Configure>", lambda e: self.fit())

    def onShow(self):
        if self.currentKey is None:
            self.showChart("top")

    def showChart(self, key):
        app = self.app
        path = CHART_DIR / (key + ".png")
        try:
            if key == "top":
                charts.chartTop(app.df, 15, path = path, theme = "dark")
            elif key == "avg":
                charts.chartGenreAvg(app.df, path = path, theme = "dark")
            elif key == "count":
                charts.chartGenreCount(app.index, path = path, theme = "dark")
            else:
                charts.chartRatingDistribution(app.df, path = path, theme = "dark")
            self.source = Image.open(path)
            self.source.load()
        except Exception as error:
            messagebox.showerror("Chart error", str(error))
            return
        self.currentKey = key
        for name, button in self.buttons.items():
            button.setColor(ORANGE if name == key else LINE)
        self.fit()
        app.status("Chart saved to " + str(path))

    def fit(self):
        """Scale the PNG to fit the area, keeping its shape."""
        if self.source is None:
            return
        width = max(self.area.winfo_width() - 24, 200)
        height = max(self.area.winfo_height() - 24, 120)
        scale = min(width / self.source.width, height / self.source.height)
        size = (max(int(self.source.width * scale), 1), max(int(self.source.height * scale), 1))
        self.photo = ImageTk.PhotoImage(self.source.resize(size, getattr(Image, "Resampling", Image).LANCZOS))
        self.label.config(image = self.photo, text = "")

    def openFolder(self):
        CHART_DIR.mkdir(parents = True, exist_ok = True)
        try:
            openFolder(CHART_DIR)
        except Exception:
            self.app.status("Charts are in " + str(CHART_DIR))
