import tkinter as tk

from ..theme import BG, MUTED, WHITE
from ..widgets import makeLabel

PAD = 28   # space between the page content and the window edge


class Page(tk.Frame):
    """One screen of the app. Subclasses set key/pageTitle/pageSubtitle and fill self.content in build()."""

    key = ""
    pageTitle = ""
    pageSubtitle = ""

    def __init__(self, parent, app):
        tk.Frame.__init__(self, parent, bg = BG)
        self.app = app

        header = tk.Frame(self, bg = BG)
        header.pack(fill = "x", padx = PAD, pady = (22, 14))
        header.grid_columnconfigure(0, weight = 1)
        self.titleLabel = makeLabel(header, self.pageTitle, 20, WHITE, True)
        self.titleLabel.grid(row = 0, column = 0, sticky = "w")
        self.subtitleLabel = makeLabel(header, self.pageSubtitle, 10, MUTED)
        self.subtitleLabel.grid(row = 1, column = 0, sticky = "w", pady = (2, 0))
        self.actions = tk.Frame(header, bg = BG)        # top-right corner, for page-level buttons
        self.actions.grid(row = 0, column = 1, rowspan = 2, sticky = "e")

        self.content = tk.Frame(self, bg = BG)
        self.content.pack(fill = "both", expand = True, padx = PAD, pady = (0, 18))
        self.build()

    def build(self):
        pass

    def onShow(self):
        """Called every time the page is opened."""
        pass

    def table(self, cls, *args, **kwargs):
        """Create a DataTable wired to the app's movie menu and status bar."""
        kwargs.setdefault("notify", self.app.status)
        return cls(*args, **kwargs)
