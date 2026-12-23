from tkinter import messagebox

from ..theme import MUTED, ORANGE, RED
from ..widgets import DataTable, FlatButton, makeLabel
from .base import Page


class HistoryPage(Page):
    key = "history"
    pageTitle = "Search History"
    pageSubtitle = "Kept in a stack (newest on top) and saved between sessions. Double-click a search to run it again."

    def build(self):
        bar = self.actions
        FlatButton(bar, "Undo last search", self.undo, ORANGE, small = True).pack(side = "left", padx = (0, 8))
        FlatButton(bar, "Clear all", self.clearAll, RED, small = True).pack(side = "left")

        self.summary = makeLabel(self.content, "No searches yet.", 10, MUTED)
        self.summary.pack(anchor = "w", pady = (0, 10))
        self.tableView = self.table(
            DataTable, self.content, [("position", "#", 60, "center"), ("query", "Search", 600, "w")],
            actions = [("Run this search again", self.app.rerun)], exportName = "search_history",
            hint = "double-click a search to run it again",
            emptyText = "No searches yet. Your searches will be listed here.")
        self.tableView.pack(fill = "both", expand = True)

    def onShow(self):
        self.refresh()

    def refresh(self):
        history = self.app.history
        items = history.items(newestFirst = True)
        self.tableView.setRows([(i, query) for i, query in enumerate(items, start = 1)], accent = {0})
        if items:
            self.summary.config(text = "{} search{}   ·   top of the stack: {}".format(
                len(items), "" if len(items) == 1 else "es", history.peek()))
        else:
            self.summary.config(text = "No searches yet.")

    def undo(self):
        removed = self.app.history.pop()
        if removed is None:
            self.app.status("There are no searches to undo.", ORANGE)
            return
        self.app.saveHistory()
        self.refresh()
        self.app.status("Popped from the stack: " + removed)

    def clearAll(self):
        count = len(self.app.history)
        if count == 0:
            self.app.status("The history is already empty.", ORANGE)
            return
        if messagebox.askyesno("Clear history", "Remove all {} searches from the history?".format(count)):
            self.app.history.clear()
            self.app.saveHistory()
            self.refresh()
            self.app.status("History cleared.")
