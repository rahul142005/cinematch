"""Colours, fonts and ttk styles for the CineMatch window."""

import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

# ---------- colours ----------

BG = "#0F131C"          # window background
SIDEBAR = "#141A26"
PANEL = "#1A2130"       # cards, tables
PANEL_ALT = "#202939"   # zebra rows, inputs
LINE = "#2B3548"        # borders, neutral buttons
HOVER = "#2A3852"
BLUE = "#3A86C8"
ORANGE = "#E07A5F"
GREEN = "#5CC8A0"
RED = "#C0504A"
GOLD = "#F5C26B"
WHITE = "#F1F3F7"
MUTED = "#8E99AD"
FAINT = "#5E6A80"

# ---------- fonts ----------

_FAMILY = "TkDefaultFont"
_MONO = "TkFixedFont"
_PREFERRED = {
    "darwin": ["SF Pro Text", ".AppleSystemUIFont", "Helvetica Neue", "Helvetica"],
    "win32": ["Segoe UI", "Tahoma", "Arial"],
    "linux": ["Inter", "Noto Sans", "DejaVu Sans", "Liberation Sans", "Ubuntu", "Arial"],
}


def font(size = 10, bold = False):
    return (_FAMILY, size, "bold" if bold else "normal")


def isMac(root):
    return root.tk.call("tk", "windowingsystem") == "aqua"


def shortcutKey(root):
    """'Command' on macOS, 'Control' elsewhere."""
    return "Command" if isMac(root) else "Control"


def shortcutLabel(root):
    return "⌘" if isMac(root) else "Ctrl+"


def lighten(color, amount = 0.15):
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    r, g, b = (int(c + (255 - c) * amount) for c in (r, g, b))
    return "#{:02X}{:02X}{:02X}".format(r, g, b)


def enableHighDpi():
    """Sharp text on Windows laptops with display scaling (must run before tk.Tk())."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass


def initTheme(root):
    """Pick a font that exists on this computer and set up the ttk styles."""
    global _FAMILY
    available = set(tkfont.families(root))
    key = "darwin" if sys.platform == "darwin" else ("win32" if sys.platform == "win32" else "linux")
    for name in _PREFERRED[key]:
        if name in available:
            _FAMILY = name
            break
    else:
        _FAMILY = tkfont.nametofont("TkDefaultFont").actual("family")

    root.configure(bg = BG)
    root.option_add("*Font", font(10))
    _styleTtk(root)


def _styleTtk(root):
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure("Treeview", background = PANEL, foreground = WHITE, fieldbackground = PANEL,
                    rowheight = 34, borderwidth = 0, font = font(10))
    style.configure("Treeview.Heading", background = SIDEBAR, foreground = MUTED, relief = "flat",
                    borderwidth = 0, font = font(9, True), padding = (10, 9))
    style.map("Treeview.Heading", background = [("active", LINE)], foreground = [("active", WHITE)])
    style.map("Treeview", background = [("selected", BLUE)], foreground = [("selected", WHITE)])
    # some Tk versions ignore row tag colours unless this default mapping is filtered out
    for option in ("foreground", "background"):
        fixed = [e for e in style.map("Treeview", query_opt = option) if e[:2] != ("!disabled", "!selected")]
        style.map("Treeview", **{option: fixed})
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])   # no inner border

    style.configure("TCombobox", fieldbackground = PANEL_ALT, background = LINE, foreground = WHITE,
                    arrowcolor = WHITE, bordercolor = LINE, lightcolor = LINE, darkcolor = LINE,
                    selectbackground = PANEL_ALT, selectforeground = WHITE, padding = 5)
    style.map("TCombobox", fieldbackground = [("readonly", PANEL_ALT)], foreground = [("readonly", WHITE)],
              selectbackground = [("readonly", PANEL_ALT)], selectforeground = [("readonly", WHITE)],
              bordercolor = [("focus", BLUE)])
    root.option_add("*TCombobox*Listbox.background", PANEL_ALT)
    root.option_add("*TCombobox*Listbox.foreground", WHITE)
    root.option_add("*TCombobox*Listbox.selectBackground", BLUE)
    root.option_add("*TCombobox*Listbox.font", font(10))

    for orient in ("Vertical", "Horizontal"):
        style.configure(orient + ".TScrollbar", background = LINE, troughcolor = PANEL, bordercolor = PANEL,
                        arrowcolor = MUTED, relief = "flat", arrowsize = 12, gripcount = 0)
        style.map(orient + ".TScrollbar", background = [("active", MUTED)])

    style.configure("Splash.Horizontal.TProgressbar", troughcolor = PANEL, background = ORANGE,
                    bordercolor = PANEL, lightcolor = ORANGE, darkcolor = ORANGE)


def makeMenu(parent):
    return tk.Menu(parent, tearoff = 0, bg = PANEL_ALT, fg = WHITE, activebackground = BLUE,
                   activeforeground = WHITE, relief = "flat", bd = 0, font = font(10))
