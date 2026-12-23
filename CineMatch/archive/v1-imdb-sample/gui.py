import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
import mrre


# --------------------------------------------------
# FILES AND DATA
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "movies.csv"

df = mrre.loadData(str(DATA_FILE))
genre_index = mrre.buildGenreIndex(df)
history = mrre.searchHistory()


# --------------------------------------------------
# COLOURS
# --------------------------------------------------

BG = "#151923"
PANEL = "#202735"
ACCENT = "#3D405B"
BLUE = "#2A6F97"
ORANGE = "#E07A5F"
WHITE = "#F1F1F1"
MUTED = "#AAB2C0"


# --------------------------------------------------
# MAIN WINDOW
# --------------------------------------------------

root = tk.Tk()
root.title("CineMatch | Movie Recommendation System")
root.geometry("1100x720")
root.minsize(850, 600)
root.configure(bg=BG)


# --------------------------------------------------
# STYLES
# --------------------------------------------------

style = ttk.Style()
style.theme_use("clam")

style.configure(
    "TNotebook",
    background=BG,
    borderwidth=0
)

style.configure(
    "TNotebook.Tab",
    background=PANEL,
    foreground=WHITE,
    padding=[18, 10],
    font=("Arial", 10, "bold")
)

style.map(
    "TNotebook.Tab",
    background=[("selected", BLUE)],
    foreground=[("selected", WHITE)]
)

style.configure(
    "Treeview",
    background=PANEL,
    foreground=WHITE,
    fieldbackground=PANEL,
    rowheight=30,
    borderwidth=0,
    font=("Arial", 10)
)

style.configure(
    "Treeview.Heading",
    background=ACCENT,
    foreground=WHITE,
    font=("Arial", 10, "bold"),
    padding=8
)

style.map(
    "Treeview",
    background=[("selected", BLUE)],
    foreground=[("selected", WHITE)]
)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def make_label(parent, text, size=11, color=WHITE, bold=False):
    return tk.Label(
        parent,
        text=text,
        bg=parent.cget("bg"),
        fg=color,
        font=("Arial", size, "bold" if bold else "normal")
    )


def make_button(parent, text, command, color=BLUE):
    return tk.Button(
        parent,
        text=text,
        command=command,
        bg=color,
        fg=WHITE,
        activebackground=ACCENT,
        activeforeground=WHITE,
        relief="flat",
        padx=14,
        pady=8,
        cursor="hand2",
        font=("Arial", 10, "bold")
    )


def make_tree(parent, columns):
    frame = tk.Frame(parent, bg=BG)

    tree = ttk.Treeview(
        frame,
        columns=columns,
        show="headings"
    )

    for column in columns:
        tree.heading(column, text=column)
        tree.column(column, width=150, anchor="center")

    scrollbar = ttk.Scrollbar(
        frame,
        orient="vertical",
        command=tree.yview
    )

    tree.configure(yscrollcommand=scrollbar.set)

    tree.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    frame.pack(fill="both", expand=True, padx=15, pady=10)

    return tree


def clear_tree(tree):
    for item in tree.get_children():
        tree.delete(item)


def show_movies(tree, data, columns):
    clear_tree(tree)

    for _, row in data.iterrows():
        values = []

        for column in columns:
            value = row[column]

            if column == "genres":
                value = mrre.formatGenres(str(value))

            elif column == "similarity":
                value = f"{float(value):.2f}"

            elif column == "rating":
                value = f"{float(value):.1f}"

            values.append(value)

        tree.insert("", "end", values=values)


def record_search(query):
    history.push(query)
    update_history()


def update_history():
    clear_tree(history_tree)

    for position, query in enumerate(
        reversed(history._items),
        start=1
    ):
        history_tree.insert(
            "",
            "end",
            values=(position, query)
        )

    if history._items:
        history_label.config(
            text=f"Total searches: {len(history)} | Latest: {history.peek()}"
        )
    else:
        history_label.config(text="No searches yet.")


# --------------------------------------------------
# HEADER
# --------------------------------------------------

header = tk.Frame(root, bg=BG)
header.pack(fill="x", padx=25, pady=20)

tk.Label(
    header,
    text="CINEMATCH",
    bg=BG,
    fg=WHITE,
    font=("Arial", 25, "bold")
).pack(side="left")

tk.Label(
    header,
    text="MOVIE RECOMMENDATION SYSTEM",
    bg=BG,
    fg=MUTED,
    font=("Arial", 9)
).pack(side="left", padx=15, pady=10)


# --------------------------------------------------
# NOTEBOOK / TABS
# --------------------------------------------------

notebook = ttk.Notebook(root)
notebook.pack(fill="both", expand=True, padx=20, pady=10)


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

dashboard = tk.Frame(notebook, bg=BG)
notebook.add(dashboard, text="Dashboard")

tk.Label(
    dashboard,
    text="Welcome to CineMatch",
    bg=BG,
    fg=WHITE,
    font=("Arial", 22, "bold")
).pack(anchor="w", padx=25, pady=(25, 5))

make_label(
    dashboard,
    "Explore movies, discover genres and find your next favourite film.",
    11,
    MUTED
).pack(anchor="w", padx=25, pady=5)

stats_frame = tk.Frame(dashboard, bg=BG)
stats_frame.pack(fill="x", padx=20, pady=25)

stats = [
    ("TOTAL MOVIES", len(df)),
    ("TOTAL GENRES", len(genre_index)),
    ("AVERAGE RATING", f"{df['rating'].mean():.2f}")
]

for title, value in stats:
    card = tk.Frame(
        stats_frame,
        bg=PANEL,
        padx=25,
        pady=25
    )
    card.pack(side="left", fill="both", expand=True, padx=8)

    tk.Label(
        card,
        text=title,
        bg=PANEL,
        fg=MUTED,
        font=("Arial", 10, "bold")
    ).pack()

    tk.Label(
        card,
        text=str(value),
        bg=PANEL,
        fg=WHITE,
        font=("Arial", 25, "bold")
    ).pack(pady=10)

tk.Label(
    dashboard,
    text="QUICK ACCESS",
    bg=BG,
    fg=WHITE,
    font=("Arial", 13, "bold")
).pack(anchor="w", padx=25, pady=10)

make_button(
    dashboard,
    "Explore Top Rated Movies",
    lambda: notebook.select(top_tab)
).pack(anchor="w", padx=25, pady=5)

make_button(
    dashboard,
    "Find Movie Recommendations",
    lambda: notebook.select(recommend_tab)
).pack(anchor="w", padx=25, pady=5)


# --------------------------------------------------
# TOP RATED MOVIES
# --------------------------------------------------

top_tab = tk.Frame(notebook, bg=BG)
notebook.add(top_tab, text="Top Rated")

tk.Label(
    top_tab,
    text="Top Rated Movies",
    bg=BG,
    fg=WHITE,
    font=("Arial", 20, "bold")
).pack(anchor="w", padx=20, pady=15)

top_controls = tk.Frame(top_tab, bg=BG)
top_controls.pack(fill="x", padx=20)

make_label(top_controls, "Number of movies:").pack(side="left")

top_number = tk.StringVar(value="10")

tk.Spinbox(
    top_controls,
    from_=1,
    to=len(df),
    textvariable=top_number,
    width=5,
    bg=PANEL,
    fg=WHITE,
    buttonbackground=ACCENT
).pack(side="left", padx=10)

top_tree = make_tree(
    top_tab,
    ("title", "genres", "rating")
)


def display_top(log=True):
    try:
        n = int(top_number.get())

        if n < 1 or n > len(df):
            raise ValueError

        result = mrre.topRated(df, n)

        show_movies(
            top_tree,
            result,
            ["title", "genres", "rating"]
        )

        if log:
            record_search(f"Top Rated: {n} movies")

    except ValueError:
        messagebox.showerror(
            "Invalid Input",
            "Enter a valid number of movies."
        )


make_button(
    top_controls,
    "Show Movies",
    display_top
).pack(side="left", padx=10)



# --------------------------------------------------
# GENRE SEARCH
# --------------------------------------------------

genre_tab = tk.Frame(notebook, bg=BG)
notebook.add(genre_tab, text="Genre Search")

tk.Label(
    genre_tab,
    text="Explore Movies by Genre",
    bg=BG,
    fg=WHITE,
    font=("Arial", 20, "bold")
).pack(anchor="w", padx=20, pady=15)

genre_controls = tk.Frame(genre_tab, bg=BG)
genre_controls.pack(fill="x", padx=20)

make_label(
    genre_controls,
    "Select genre:"
).pack(side="left")

genre_var = tk.StringVar()

genre_dropdown = ttk.Combobox(
    genre_controls,
    textvariable=genre_var,
    values=sorted(genre_index.keys()),
    state="readonly",
    width=25
)
genre_dropdown.pack(side="left", padx=10)

genre_tree = make_tree(
    genre_tab,
    ("title", "genres", "rating")
)


def search_genre():
    genre = genre_var.get()

    if not genre:
        messagebox.showwarning(
            "Select Genre",
            "Please select a genre first."
        )
        return

    result = mrre.filterByGenre(
        df,
        genre_index,
        genre
    )

    show_movies(
        genre_tree,
        result,
        ["title", "genres", "rating"]
    )

    record_search(f"Genre: {genre}")


make_button(
    genre_controls,
    "Search",
    search_genre
).pack(side="left", padx=10)


# --------------------------------------------------
# RECOMMENDATIONS
# --------------------------------------------------

recommend_tab = tk.Frame(notebook, bg=BG)
notebook.add(recommend_tab, text="Recommendations")

tk.Label(
    recommend_tab,
    text="Movie Recommendations",
    bg=BG,
    fg=WHITE,
    font=("Arial", 20, "bold")
).pack(anchor="w", padx=20, pady=15)

make_label(
    recommend_tab,
    "Enter a movie you like. CineMatch will find movies with similar genres.",
    10,
    MUTED
).pack(anchor="w", padx=20, pady=5)

recommend_controls = tk.Frame(recommend_tab, bg=BG)
recommend_controls.pack(fill="x", padx=20, pady=15)

make_label(
    recommend_controls,
    "Movie title:"
).pack(side="left")

movie_var = tk.StringVar()

movie_entry = tk.Entry(
    recommend_controls,
    textvariable=movie_var,
    width=35,
    bg=PANEL,
    fg=WHITE,
    insertbackground=WHITE,
    relief="flat",
    font=("Arial", 11)
)
movie_entry.pack(side="left", padx=10, ipady=7)

recommend_tree = make_tree(
    recommend_tab,
    ("title", "similarity", "rating")
)


def get_recommendations():
    title = movie_var.get().strip()

    if not title:
        messagebox.showwarning(
            "Missing Title",
            "Please enter a movie title."
        )
        return

    result = mrre.recommend(
        df,
        genre_index,
        title
    )

    if result is None:
        clear_tree(recommend_tree)

        messagebox.showerror(
            "Movie Not Found",
            f"'{title}' was not found in the database."
        )
        return

    if result.empty:
        clear_tree(recommend_tree)

        messagebox.showinfo(
            "No Recommendations",
            "No similar movies were found."
        )
        return

    show_movies(
        recommend_tree,
        result,
        ["title", "similarity", "rating"]
    )

    record_search(f"Recommend: {title}")


make_button(
    recommend_controls,
    "Find Similar Movies",
    get_recommendations
).pack(side="left", padx=10)

movie_entry.bind(
    "<Return>",
    lambda event: get_recommendations()
)


# --------------------------------------------------
# CHARTS
# --------------------------------------------------

charts_tab = tk.Frame(notebook, bg=BG)
notebook.add(charts_tab, text="Charts")

tk.Label(
    charts_tab,
    text="Movie Data Visualisation",
    bg=BG,
    fg=WHITE,
    font=("Arial", 20, "bold")
).pack(anchor="w", padx=20, pady=15)

chart_controls = tk.Frame(charts_tab, bg=BG)
chart_controls.pack(fill="x", padx=20, pady=10)

chart_display = tk.Label(
    charts_tab,
    bg=BG,
    fg=WHITE,
    text="Select a chart to view."
)
chart_display.pack(fill="both", expand=True, padx=10, pady=10)

chart_image = None


def display_chart(chart_type):
    global chart_image

    chart_paths = {
        "Top Rated": BASE_DIR / "topMovies.png",
        "Genre Average": BASE_DIR / "genreAvgRating.png",
        "Genre Count": BASE_DIR / "genreCount.png"
    }

    try:
        if chart_type == "Top Rated":
            mrre.chartTop(
                df,
                path=str(chart_paths[chart_type])
            )

        elif chart_type == "Genre Average":
            mrre.chartGenreAvg(
                df,
                path=str(chart_paths[chart_type])
            )

        elif chart_type == "Genre Count":
            mrre.chartGenreCount(
                genre_index,
                path=str(chart_paths[chart_type])
            )

        chart_image = tk.PhotoImage(
            file=str(chart_paths[chart_type])
        )

        chart_display.config(
            image=chart_image,
            text=""
        )

    except Exception as error:
        messagebox.showerror(
            "Chart Error",
            str(error)
        )


make_button(
    chart_controls,
    "Top Rated Movies",
    lambda: display_chart("Top Rated")
).pack(side="left", padx=5)

make_button(
    chart_controls,
    "Average Genre Rating",
    lambda: display_chart("Genre Average"),
    ORANGE
).pack(side="left", padx=5)

make_button(
    chart_controls,
    "Movies per Genre",
    lambda: display_chart("Genre Count"),
    ACCENT
).pack(side="left", padx=5)


# --------------------------------------------------
# SEARCH HISTORY
# --------------------------------------------------

history_tab = tk.Frame(notebook, bg=BG)
notebook.add(history_tab, text="Search History")

tk.Label(
    history_tab,
    text="Search History",
    bg=BG,
    fg=WHITE,
    font=("Arial", 20, "bold")
).pack(anchor="w", padx=20, pady=15)

history_label = tk.Label(
    history_tab,
    text="No searches yet.",
    bg=BG,
    fg=MUTED,
    font=("Arial", 10)
)
history_label.pack(anchor="w", padx=20, pady=5)

history_tree = make_tree(
    history_tab,
    ("position", "query")
)


def undo_search():
    if len(history) == 0:
        messagebox.showinfo(
            "Search History",
            "There are no searches to undo."
        )
        return

    removed = history.pop()
    update_history()

    messagebox.showinfo(
        "Search History",
        f"Removed: {removed}"
    )


make_button(
    history_tab,
    "Undo Last Search",
    undo_search,
    ORANGE
).pack(anchor="w", padx=20, pady=10)


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

footer = tk.Label(
    root,
    text="CineMatch | Powered by Python, Pandas and Matplotlib",
    bg=BG,
    fg=MUTED,
    font=("Arial", 9)
)
footer.pack(pady=8)


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

display_top(log=False)
update_history()
root.mainloop()