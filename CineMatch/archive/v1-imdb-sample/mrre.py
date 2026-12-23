import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


class searchHistory:
    def __init__(self):
        self._items = []
    def push(self, query):
        self._items.append(query)
    def pop(self):
        if self._items:
            return self._items.pop()
        return None
    def peek(self):
        if self._items:
            return self._items[-1]
        return None
    def __len__(self):
        return len(self._items)


def buildGenreIndex(df):
    index = {}
    for title, genres in zip(df["title"], df["genres"]):
        for g in genres.split("|"):
            index.setdefault(g.strip(), set()).add(title)
    return index

def loadData(path = "movies.csv"): 
    df = pd.read_csv(path, sep = None, engine = "python")
    df = df.dropna(subset = ["title", "genres", "rating"]).drop_duplicates("title")
    df["rating"] = pd.to_numeric(df["rating"], errors = "coerce")
    df = df.dropna(subset = ["rating"])
    df["title"] = df["title"].str.strip()
    return df.reset_index(drop = True)

def topRated(df, n = 10, minRating = 0.0): 
    result = df[df["rating"] >= minRating].nlargest(n, "rating")[["title", "genres", "rating"]].copy()
    result["genres"] = result["genres"].apply(formatGenres)
    return result

def filterByGenre(df, index, genre): 
    key = genre.strip().title()
    if key not in index: 
        return df.iloc[0:0]
    return df[df["title"].isin(index[key])].sort_values("rating", ascending = False)

def recommend(df, index, likedTitle, n = 5):
    row = df[df["title"].str.lower() == likedTitle.strip().lower()]
    if row.empty: 
        return None
    base = set(row.iloc[0]["genres"].split("|"))
    scored = []
    for _, r in df.iterrows():
        if r["title"] == row.iloc[0]["title"]: 
            continue
        other = set(r["genres"].split("|"))
        score = len(base & other) / len(base | other)
        if score > 0: 
            scored.append((round(score, 2), r["rating"], r["title"]))
    scored.sort(reverse = True)
    out = pd.DataFrame(scored[:n], columns = ["similarity", "rating", "title"])
    return out[["title", "similarity", "rating"]]

def chartTop(df, n = 10, path = "topMovies.png"):
    t = topRated(df, n).iloc[::-1]
    plt.figure(figsize = (9, 5))
    plt.barh(t["title"], t["rating"], color = "#2A6F97")
    plt.xlim(7, 10)
    plt.xlabel("Rating")
    plt.title("Top " + str(n) + " highest rated movies")
    plt.tight_layout()
    plt.savefig(path, dpi = 250)
    plt.close()

def chartGenreAvg(df, path = "genreAvgRating.png"):
    ex = df.assign(genre = df["genres"].str.split("|")).explode("genre")
    avg = ex.groupby("genre")["rating"].mean().sort_values()
    plt.figure(figsize = (9, 5))
    plt.barh(avg.index, avg.values, color = "#E07A5F")
    plt.xlim(7, 9.5)
    plt.xlabel("Average rating")
    plt.title("Average rating by genre")
    plt.tight_layout()
    plt.savefig(path, dpi = 250)
    plt.close()

def chartGenreCount(index, path = "genreCount.png"):
    genreCounts = {}
    for g, t in index.items():
        genreCounts[g] = len(t)
    counts = pd.Series(genreCounts)
    counts = counts.sort_values(ascending = False)
    plt.figure(figsize = (9, 5))
    plt.bar(counts.index, counts.values, color = "#3D405B")
    plt.xticks(rotation = 45, ha = "right")
    plt.ylabel("Number of movies")
    plt.title("Movies per genre")
    plt.tight_layout()
    plt.savefig(path, dpi = 250)
    plt.close()

def formatGenres(genres):
    return " | ".join(g.strip() for g in genres.split("|"))


def main():
    df = loadData()
    index = buildGenreIndex(df)
    history = searchHistory()

    print("Top 5 movies")
    print(topRated(df, 5).to_string(index = False))
    history.push("Genre: Sci-Fi")
    print()

    print("Sci-Fi movies")
    print(filterByGenre(df, index, "sci-fi")[["title", "rating"]].to_string(index = False))
    history.push("Recommend: Inception")
    print()

    print("Because you liked Inception")
    print(recommend(df, index, "Inception").to_string(index = False))
    print()

    print("Last search: {} | searches stored: {}".format(history.peek(), len(history)))
    print("Undo -> {} | now at: {}".format(history.pop(), history.peek()))
    
    chartTop(df)
    chartGenreAvg(df)
    chartGenreCount(index)
    print("Charts saved.")


if __name__ == "__main__": 
    d = loadData()
    i = buildGenreIndex(d)
    assert filterByGenre(d, i, "nonexistent").empty
    assert recommend(d, i, "No such movies") is None
    assert recommend(d, i, "Inception")["title"].iloc[0] != "Inception"
    main()
