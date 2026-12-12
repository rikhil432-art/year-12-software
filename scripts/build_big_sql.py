"""Records how database/my_queries.sql was generated: the 34 hand-checked games + 5000 games from the VGChartz 2024 dataset (vgchartz-2024.csv). Kept as evidence; you do not need to run it."""
import re, sqlite3, sys, unicodedata
import pandas as pd

VG_CSV, OLD_DB, OUT_SQL = sys.argv[1], sys.argv[2], sys.argv[3]
N_NEW = 5000

PMAP = {'PC': 1, 'PS5': 2, 'PS4': 3, 'XS': 4, 'XOne': 5, 'NS': 6, 'And': 8, 'iOS': 8, 'Mob': 8}
GENRE_MAP = {'Role-Playing': 'RPG', 'Platform': 'Platformer', 'Misc': 'Other'}


TITLE_FIXES = {
    "Battlefield VI": "Battlefield 2042",
    "Call of Duty: Black Ops IIII": "Call of Duty: Black Ops 4",
}


def clean_title(t):
    t = str(t).strip()
    t = TITLE_FIXES.get(t, t)
    t = re.sub(r"(\w)\?(s|t|ll|re|ve|d|m)\b", r"\1'\2", t)
    t = t.replace(" ? ", " - ")
    t = re.sub(r"\s+", " ", t)
    return t


ROMAN = {"ii": "2", "iii": "3", "iiii": "4", "iv": "4", "v": "5", "vi": "6"}


def key(t):
    """Matching key: accents removed, & -> and, roman numerals -> digits, punctuation dropped."""
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower().replace("&", " and ")
    words = [ROMAN.get(w, w) for w in re.findall(r"[a-z0-9]+", t)]
    return "".join(words)


def q(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "NULL"
    if isinstance(v, (int,)):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"



old = sqlite3.connect(OLD_DB)
old.row_factory = sqlite3.Row
manual = [dict(r) for r in old.execute("SELECT * FROM games ORDER BY game_id")]
manual_links = old.execute("SELECT game_id, platform_id FROM game_platforms ORDER BY game_id, platform_id").fetchall()
manual_keys = {key(g['title']) for g in manual}
# alternative names used in the dataset for some hand-made games
manual_keys |= {key(x) for x in ["Pokemon Scarlet / Violet", "Pokemon Scarlet", "Pokemon Violet",
                                  "FIFA 25", "Grand Theft Auto 5", "Pokémon Scarlet and Violet"]}

df = pd.read_csv(VG_CSV)

d = df[df.console.isin(PMAP) & df.release_date.notna() & df.genre.notna()
       & (df.release_date <= "2024-02-29")].copy()
d['title'] = d.title.map(clean_title)
d = d[~d.title.str.contains(r"\?.", regex=True)]          
d['pid'] = d.console.map(PMAP)
d['k'] = d.title.map(key)
d = d[~d.k.isin(manual_keys) & (d.k != "")]

g = d.groupby('k').agg(
    title=('title', 'first'),
    sales=('total_sales', 'sum'),
    critic=('critic_score', 'max'),
    n=('pid', 'nunique'),
    first_date=('release_date', 'min'),
    genre=('genre', lambda s: s.mode().iloc[0]),
    developer=('developer', lambda s: s.dropna().iloc[0] if s.notna().any() else None),
    publisher=('publisher', lambda s: s.dropna().iloc[0] if s.notna().any() else None),
    pids=('pid', lambda s: sorted(set(s))),
)
g = g.sort_values(['sales', 'critic', 'n', 'first_date'], ascending=[False, False, False, False]).head(N_NEW)
g = g.sort_values('title', key=lambda s: s.str.lower())


out = []
w = out.append
w(open(OUT_SQL + ".header").read())

w("-- ------------------------------------------------------------------")
w("-- DATA: games 1-34 were entered and checked by hand")
w("-- ------------------------------------------------------------------")
w("INSERT INTO games (game_id, title, genre, developer, publisher, release_year, age_rating, multiplayer, description, source) VALUES")
rows = []
for m in manual:
    rows.append(f"    ({m['game_id']}, {q(m['title'])}, {q(m['genre'])}, {q(m['developer'])}, NULL, "
                f"{m['release_year']}, {q(m['age_rating'])}, {m['multiplayer']}, {q(m['description'])}, 'manual')")
w(",\n".join(rows) + ";\n")
w("INSERT INTO game_platforms (game_id, platform_id) VALUES")
w(",\n".join(f"    ({a},{b})" for a, b in manual_links) + ";\n")

w("-- ------------------------------------------------------------------")
w(f"-- DATA: games 35-{34 + len(g)} imported from the VGChartz 2024 dataset")
w("-- (title, genre, developer, publisher, first release year, platforms).")
w("-- Age rating, multiplayer and description are NULL = not recorded.")
w("-- ------------------------------------------------------------------")
links = []
gid = 35
batch = []
def flush():
    if batch:
        w("INSERT INTO games (game_id, title, genre, developer, publisher, release_year, age_rating, multiplayer, description, source) VALUES")
        w(",\n".join(batch) + ";\n")
        batch.clear()
for _, r in g.iterrows():
    genre = GENRE_MAP.get(r.genre, r.genre)
    dev = r.developer or r.publisher or "Unknown"
    batch.append(f"    ({gid}, {q(r.title)}, {q(genre)}, {q(dev)}, {q(r.publisher)}, "
                 f"{int(r.first_date[:4])}, NULL, NULL, NULL, 'vgchartz')")
    for p in r.pids:
        links.append((gid, p))
    gid += 1
    if len(batch) == 400:
        flush()
flush()
for i in range(0, len(links), 400):
    w("INSERT INTO game_platforms (game_id, platform_id) VALUES")
    w(",\n".join(f"    ({a},{b})" for a, b in links[i:i + 400]) + ";\n")

w(open(OUT_SQL + ".footer").read())
open(OUT_SQL, "w").write("\n".join(out))
print("manual", len(manual), "imported", len(g), "links", len(links) + len(manual_links))
