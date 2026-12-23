"""Reusable widgets: buttons, inputs, cards, an autocomplete movie box and a sortable table."""

import csv
import tkinter as tk
from tkinter import filedialog, ttk

from ..config import EXPORT_DIR
from .theme import (BLUE, FAINT, GOLD, HOVER, LINE, MUTED, ORANGE, PANEL, PANEL_ALT, WHITE, font,
                    lighten, makeMenu)


# --------------------------------------------------
# small building blocks
# --------------------------------------------------

def makeLabel(parent, text, size = 10, color = WHITE, bold = False, **options):
    return tk.Label(parent, text = text, bg = parent.cget("bg"), fg = color, font = font(size, bold), **options)


def makeEntry(parent, variable, width = 30):
    return tk.Entry(parent, textvariable = variable, width = width, bg = PANEL_ALT, fg = WHITE,
                    insertbackground = WHITE, relief = "flat", font = font(11),
                    highlightthickness = 1, highlightbackground = LINE, highlightcolor = BLUE)


def makeSpinbox(parent, variable, low, high, step = 1, width = 6):
    return tk.Spinbox(parent, from_ = low, to = high, increment = step, textvariable = variable,
                      width = width, bg = PANEL_ALT, fg = WHITE, insertbackground = WHITE,
                      buttonbackground = LINE, relief = "flat", font = font(11),
                      highlightthickness = 1, highlightbackground = LINE, highlightcolor = BLUE)


def makeCombo(parent, variable, values, width = 14, onChange = None):
    box = ttk.Combobox(parent, textvariable = variable, values = values, state = "readonly", width = width)
    if onChange:
        box.bind("<<ComboboxSelected>>", lambda e: onChange())
    return box


def addPlaceholder(entry, variable, text):
    """Grey hint text shown inside an empty entry."""
    hint = tk.Label(entry.master, text = text, bg = PANEL_ALT, fg = FAINT, font = font(11), cursor = "xterm")
    hint.bind("<Button-1>", lambda e: entry.focus_set())

    def update(*args):
        if variable.get():
            hint.place_forget()
        else:
            hint.place(in_ = entry, x = 8, rely = 0.5, anchor = "w")

    variable.trace_add("write", update)
    entry.after_idle(update)
    return hint


class FlatButton(tk.Label):
    """A Label that behaves like a button (tk.Button ignores colours on macOS)."""

    def __init__(self, parent, text, command, color = BLUE, small = False, fg = WHITE):
        tk.Label.__init__(self, parent, text = text, bg = color, fg = fg, cursor = "hand2",
                          padx = 12 if small else 16, pady = 5 if small else 8, font = font(9 if small else 10, True))
        self.onClick = command
        self.color = color
        self.bind("<Button-1>", lambda e: self.onClick())
        self.bind("<Enter>", lambda e: self.config(bg = lighten(self.color)))
        self.bind("<Leave>", lambda e: self.config(bg = self.color))

    def setColor(self, color):
        self.color = color
        self.config(bg = color)


class LinkButton(tk.Label):
    """Text-only button, e.g. 'Export CSV'."""

    def __init__(self, parent, text, command, color = BLUE):
        tk.Label.__init__(self, parent, text = text, bg = parent.cget("bg"), fg = color, cursor = "hand2",
                          font = font(9, True))
        self.bind("<Button-1>", lambda e: command())
        self.bind("<Enter>", lambda e: self.config(fg = lighten(color, 0.35)))
        self.bind("<Leave>", lambda e: self.config(fg = color))


class Segmented(tk.Frame):
    """Toggle group, e.g. [All selected | Any selected]."""

    def __init__(self, parent, options, value, onChange):
        tk.Frame.__init__(self, parent, bg = LINE, padx = 2, pady = 2)
        self.value = value
        self.onChange = onChange
        self.labels = {}
        for key, text in options:
            label = tk.Label(self, text = text, padx = 12, pady = 5, cursor = "hand2", font = font(9, True))
            label.pack(side = "left")
            label.bind("<Button-1>", lambda e, k = key: self.select(k))
            self.labels[key] = label
        self.paint()

    def paint(self):
        for key, label in self.labels.items():
            active = key == self.value
            label.config(bg = BLUE if active else LINE, fg = WHITE if active else MUTED)

    def set(self, key):
        self.value = key
        self.paint()

    def select(self, key):
        if key == self.value:
            return
        self.set(key)
        self.onChange(key)


class Card(tk.Frame):
    """Panel with padding; put controls or content inside .body."""

    def __init__(self, parent, title = None, padx = 18, pady = 14):
        tk.Frame.__init__(self, parent, bg = PANEL, highlightthickness = 1, highlightbackground = LINE)
        self.body = tk.Frame(self, bg = PANEL)
        self.body.pack(fill = "both", expand = True, padx = padx, pady = pady)
        if title:
            makeLabel(self.body, title.upper(), 9, MUTED, True).pack(anchor = "w", pady = (0, 8))


class StatCard(tk.Frame):
    def __init__(self, parent, label, value, color = WHITE, note = ""):
        tk.Frame.__init__(self, parent, bg = PANEL, highlightthickness = 1, highlightbackground = LINE)
        tk.Frame(self, bg = color, width = 4).pack(side = "left", fill = "y")
        inner = tk.Frame(self, bg = PANEL, padx = 18, pady = 14)
        inner.pack(side = "left", fill = "both", expand = True)
        makeLabel(inner, label.upper(), 9, MUTED, True).pack(anchor = "w")
        self.valueLabel = makeLabel(inner, value, 20, color, True, anchor = "w")
        self.valueLabel.pack(anchor = "w", fill = "x", pady = (4, 0))
        if note:
            makeLabel(inner, note, 9, FAINT).pack(anchor = "w")


class Chip(tk.Label):
    """Small rounded-looking tag, optionally clickable."""

    def __init__(self, parent, text, command = None, color = LINE, fg = WHITE):
        tk.Label.__init__(self, parent, text = text, bg = color, fg = fg, padx = 9, pady = 3, font = font(9),
                          cursor = "hand2" if command else "")
        if command:
            self.bind("<Button-1>", lambda e: command())
            self.bind("<Enter>", lambda e: self.config(bg = lighten(color)))
            self.bind("<Leave>", lambda e: self.config(bg = color))


def stars(rating, outOf = 5):
    """4.3 -> '★★★★☆' (rounded to the nearest whole star)."""
    full = int(round(float(rating)))
    return "★" * full + "☆" * (outOf - full)


# --------------------------------------------------
# movie title box with auto-complete
# --------------------------------------------------

class TitleInput(tk.Frame):
    """Entry with a drop-down of matching titles.

    Typing shows suggestions; Up/Down move through them, Enter or a click picks one,
    Enter with no list open runs onSubmit. The list floats over the page, so nothing jumps around.
    """

    def __init__(self, parent, search, label = None, onSubmit = None, placeholder = "", width = 30,
                 submitOnPick = True):
        tk.Frame.__init__(self, parent, bg = parent.cget("bg"))
        self.search = search                 # function(text) -> list of titles
        self.onSubmit = onSubmit
        self.submitOnPick = submitOnPick
        if label:
            makeLabel(self, label, 9, MUTED, True).pack(anchor = "w", pady = (0, 4))
        self.var = tk.StringVar()
        self.entry = makeEntry(self, self.var, width)
        self.entry.pack(fill = "x", ipady = 6)
        if placeholder:
            addPlaceholder(self.entry, self.var, placeholder)

        self.box = tk.Listbox(self.winfo_toplevel(), height = 6, bg = PANEL_ALT, fg = WHITE,
                              selectbackground = BLUE, selectforeground = WHITE, relief = "flat",
                              highlightthickness = 1, highlightbackground = BLUE, activestyle = "none",
                              exportselection = False, font = font(10))
        self.visible = False
        self.pressing = False   # mouse is down on the list: don't hide it yet

        self.entry.bind("<KeyRelease>", self.onType)
        self.entry.bind("<Return>", self.onReturn)
        self.entry.bind("<Down>", lambda e: self.move(1))
        self.entry.bind("<Up>", lambda e: self.move(-1))
        self.entry.bind("<Escape>", lambda e: self.hide())
        self.entry.bind("<FocusOut>", lambda e: self.after(180, self.hideIfIdle))
        self.box.bind("<ButtonPress-1>", lambda e: setattr(self, "pressing", True))
        self.box.bind("<ButtonRelease-1>", lambda e: self.pick())
        self.box.bind("<Motion>", self.onHover)

    # ---------- suggestions ----------

    def onType(self, event):
        if event.keysym in ("Return", "KP_Enter", "Down", "Up", "Escape", "Tab", "Shift_L", "Shift_R"):
            return
        text = self.var.get().strip()
        matches = self.search(text) if len(text) >= 2 else []
        if not matches or (len(matches) == 1 and matches[0] == text):
            self.hide()
            return
        self.box.delete(0, "end")
        for title in matches:
            self.box.insert("end", "  " + title)
        self.box.config(height = len(matches))
        self.box.place(in_ = self.entry, relx = 0, rely = 1, relwidth = 1, y = 2)
        self.box.lift()
        self.visible = True

    def onHover(self, event):
        row = self.box.nearest(event.y)
        self.box.selection_clear(0, "end")
        self.box.selection_set(row)

    def move(self, step):
        if not self.visible:
            return "break"
        size = self.box.size()
        current = self.box.curselection()
        row = (current[0] + step) if current else (0 if step > 0 else size - 1)
        row = max(0, min(size - 1, row))
        self.box.selection_clear(0, "end")
        self.box.selection_set(row)
        self.box.see(row)
        return "break"

    def onReturn(self, event = None):
        if self.visible and self.box.curselection():
            self.pick()
        else:
            self.hide()
            if self.onSubmit:
                self.onSubmit()
        return "break"

    def pick(self):
        self.pressing = False
        chosen = self.box.curselection()
        if not chosen:
            return
        self.var.set(self.box.get(chosen[0]).strip())
        self.hide()
        self.entry.focus_set()
        self.entry.icursor("end")
        if self.submitOnPick and self.onSubmit:
            self.onSubmit()

    def hide(self):
        if self.visible:
            self.box.place_forget()
            self.visible = False

    def hideIfIdle(self):
        try:
            focused = self.focus_get()
        except (KeyError, tk.TclError):   # focus is in a popup Tk does not know about
            focused = None
        if focused is not self.box and not self.pressing:
            self.hide()

    # ---------- value ----------

    def get(self):
        return self.var.get().strip()

    def set(self, text):
        self.var.set(text)
        self.hide()

    def focusInput(self):
        self.entry.focus_set()
        self.entry.select_range(0, "end")


# --------------------------------------------------
# sortable, striped table
# --------------------------------------------------

class DataTable(tk.Frame):
    """Treeview with zebra rows, hover highlight, click-to-sort headings,
    an empty-state message, a right-click menu and CSV export.

    columns = [(key, heading, width, anchor), ...]
    actions = [(menu label, function(row dict)), ...]  - right-click menu; the first is also the double-click action
    """

    FIRST_DESCENDING = ("rating", "votes", "match", "score")   # best-first on the first click
    ZEBRA = ("even", "odd", "hover")
    PODIUM = {1: "gold", 2: "silver", 3: "bronze"}

    def __init__(self, parent, columns, height = 12, actions = None, onSelect = None, hint = "",
                 footer = True, emptyText = "Nothing to show yet.", exportName = "results", notify = None):
        tk.Frame.__init__(self, parent, bg = parent.cget("bg"))
        self.columnKeys = [c[0] for c in columns]
        self.headings = {c[0]: c[1].upper() for c in columns}
        self.anchors = {c[0]: c[3] for c in columns}
        self.emptyText = emptyText
        self.hint = hint
        self.exportName = exportName
        self.actions = actions or []
        self.onSelect = onSelect
        self.notify = notify
        self.hovered = None

        self.footer = None
        if footer:
            bar = tk.Frame(self, bg = self.cget("bg"))
            bar.pack(side = "bottom", fill = "x", pady = (8, 0))
            self.footer = makeLabel(bar, "", 9, MUTED, anchor = "w")
            self.footer.pack(side = "left")
            LinkButton(bar, "⤓  Export CSV", self.export).pack(side = "right")

        wrap = tk.Frame(self, bg = PANEL, highlightthickness = 1, highlightbackground = LINE)
        wrap.pack(fill = "both", expand = True)
        self.tree = ttk.Treeview(wrap, columns = self.columnKeys, show = "headings", height = height,
                                 selectmode = "browse")
        for key, _heading, width, anchor in columns:
            self.tree.column(key, width = width, minwidth = 40, anchor = anchor,
                             stretch = key in ("title", "genres", "query", "shared"))
        scroll = ttk.Scrollbar(wrap, orient = "vertical", command = self.tree.yview)
        self.tree.configure(yscrollcommand = scroll.set)
        self.tree.pack(side = "left", fill = "both", expand = True)
        scroll.pack(side = "right", fill = "y")

        self.emptyLabel = tk.Label(wrap, text = emptyText, bg = PANEL, fg = MUTED, font = font(11))

        self.tree.tag_configure("even", background = PANEL)
        self.tree.tag_configure("odd", background = PANEL_ALT)
        self.tree.tag_configure("hover", background = HOVER)
        self.tree.tag_configure("gold", foreground = GOLD)
        self.tree.tag_configure("silver", foreground = "#D5DBE8")
        self.tree.tag_configure("bronze", foreground = "#E3A877")
        self.tree.tag_configure("accent", foreground = ORANGE)
        self.tree.bind("<Motion>", self.onMotion)
        self.tree.bind("<Leave>", lambda e: self.setHover(None))
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.onSelect(self.selected()) if self.onSelect else None)
        if self.actions:
            self.tree.bind("<Double-1>", self.onDouble)
            self.tree.bind("<Return>", lambda e: self.runAction(0))
            for button in ("<Button-3>", "<Button-2>", "<Control-Button-1>"):   # right-click on every platform
                self.tree.bind(button, self.showMenu)
        self.resetHeadings()
        self.refresh()

    # ---------- headings and sorting ----------

    def resetHeadings(self):
        for key in self.columnKeys:
            self.tree.heading(key, text = self.headings[key], anchor = self.anchors[key],
                              command = lambda k = key: self.sortBy(k, k in self.FIRST_DESCENDING))

    def sortBy(self, column, reverse):
        rows = [(self.tree.set(item, column), item) for item in self.tree.get_children("")]

        def keyOf(row):
            text = row[0].replace("★", "").replace("%", "").replace(",", "").strip()
            try:
                return (0, float(text), "")
            except ValueError:
                return (1, 0.0, text.lower())

        rows.sort(key = keyOf, reverse = reverse)
        for position, (_, item) in enumerate(rows):
            self.tree.move(item, "", position)
        self.restripe()
        self.resetHeadings()
        self.tree.heading(column, text = self.headings[column] + ("  ▼" if reverse else "  ▲"),
                          command = lambda: self.sortBy(column, not reverse))

    # ---------- rows ----------

    def extraTags(self, item):
        tags = self.tree.item(item, "tags")
        if isinstance(tags, str):          # some Tk versions return one tag as a plain string
            tags = tags.split()
        return [t for t in tags if t not in self.ZEBRA]

    def restripe(self):
        for position, item in enumerate(self.tree.get_children()):
            zebra = "odd" if position % 2 else "even"
            self.tree.item(item, tags = tuple(self.extraTags(item) + [zebra]))
        self.hovered = None

    def setHover(self, item):
        if item == self.hovered:
            return
        if self.hovered and self.tree.exists(self.hovered):
            zebra = "odd" if self.tree.index(self.hovered) % 2 else "even"
            self.tree.item(self.hovered, tags = tuple(self.extraTags(self.hovered) + [zebra]))
        self.hovered = item
        if item:
            self.tree.item(item, tags = tuple(self.extraTags(item) + ["hover"]))

    def onMotion(self, event):
        self.setHover(self.tree.identify_row(event.y) or None)

    def clear(self, emptyText = None):
        if emptyText is not None:
            self.emptyText = emptyText
        self.deleteAll()
        self.refresh()

    def deleteAll(self):
        self.hovered = None
        children = self.tree.get_children()
        if children:
            self.tree.delete(*children)

    def setRows(self, rows, accent = None, emptyText = None):
        """rows = list of value tuples in column order. accent = set of row positions to colour."""
        if emptyText is not None:
            self.emptyText = emptyText
        self.deleteAll()
        rankColumn = self.columnKeys.index("rank") if "rank" in self.columnKeys else None
        for position, values in enumerate(rows):
            tags = ["odd" if position % 2 else "even"]
            if rankColumn is not None and values[rankColumn] in self.PODIUM:
                tags.insert(0, self.PODIUM[values[rankColumn]])
            if accent and position in accent:
                tags.insert(0, "accent")
            self.tree.insert("", "end", values = values, tags = tuple(tags))
        self.resetHeadings()
        self.refresh()
        self.tree.yview_moveto(0)

    def refresh(self):
        count = len(self.tree.get_children())
        if count == 0:
            self.emptyLabel.config(text = self.emptyText)
            self.emptyLabel.place(relx = 0.5, rely = 0.5, anchor = "center")
        else:
            self.emptyLabel.place_forget()
        if self.footer is not None:
            text = "{:,} result{}".format(count, "" if count == 1 else "s")
            if self.hint and count:
                text += "   ·   " + self.hint
            self.footer.config(text = text)

    def rowCount(self):
        return len(self.tree.get_children())

    def selected(self):
        chosen = self.tree.selection()
        if not chosen:
            return None
        return dict(zip(self.columnKeys, self.tree.item(chosen[0], "values")))

    # ---------- actions ----------

    def onDouble(self, event):
        if self.tree.identify_region(event.x, event.y) == "heading":
            return
        self.runAction(0)

    def runAction(self, number):
        row = self.selected()
        if row and number < len(self.actions):
            self.actions[number][1](row)

    def showMenu(self, event):
        item = self.tree.identify_row(event.y)
        if not item:
            return
        self.tree.selection_set(item)
        self.tree.focus(item)
        menu = makeMenu(self)
        for number, (label, _) in enumerate(self.actions):
            if label == "-":
                menu.add_separator()
            else:
                menu.add_command(label = label, command = lambda n = number: self.runAction(n))
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def export(self):
        if self.rowCount() == 0:
            return
        EXPORT_DIR.mkdir(parents = True, exist_ok = True)
        path = filedialog.asksaveasfilename(parent = self, title = "Export table as CSV",
                                            initialdir = str(EXPORT_DIR), initialfile = self.exportName + ".csv",
                                            defaultextension = ".csv", filetypes = [("CSV file", "*.csv")])
        if not path:
            return
        with open(path, "w", newline = "", encoding = "utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow([self.headings[k].title() for k in self.columnKeys])
            for item in self.tree.get_children():
                writer.writerow([str(v).replace("★", "").strip() for v in self.tree.item(item, "values")])
        if self.notify:
            self.notify("Exported {:,} rows to {}".format(self.rowCount(), path))
