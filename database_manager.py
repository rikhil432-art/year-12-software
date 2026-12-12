"""
database_manager.py
-------------------
All the SQLite3 code for GameVault lives here, so main.py only deals
with web routes. Every query uses ? placeholders (parameterised
queries) so user input is never pasted straight into SQL - this
prevents SQL injection.
"""

import sqlite3
from contextlib import closing
from pathlib import Path


DB_PATH = Path(__file__).parent / "database" / "data_source.db"


SORT_OPTIONS = {
    "title": "g.title COLLATE NOCASE ASC",
    "newest": "g.release_year DESC, g.title COLLATE NOCASE ASC",
    "oldest": "g.release_year ASC, g.title COLLATE NOCASE ASC",
    "platforms": "platform_count DESC, g.title COLLATE NOCASE ASC",
}

AGE_RATINGS = ["G", "PG", "M", "MA15+", "R18+"]


def get_connection():
    """Open a connection that returns rows as dictionaries (row['title'])."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_platforms():
    """All consoles with how many games each has (for dropdown + Consoles page)."""
    with closing(get_connection()) as conn:  
        return conn.execute(
            """
            SELECT p.platform_id, p.name, p.manufacturer, p.platform_type,
                   p.release_year, COUNT(gp.game_id) AS game_count
            FROM platforms p
            LEFT JOIN game_platforms gp ON p.platform_id = gp.platform_id
            GROUP BY p.platform_id
            ORDER BY p.platform_id
            """
        ).fetchall()


def count_games():
    """Total number of games (shown on the launcher's 'All games' item)."""
    with closing(get_connection()) as conn:
        return conn.execute("SELECT COUNT(*) FROM games").fetchone()[0]


def get_genres():
    """List of distinct genres for the genre dropdown."""
    with closing(get_connection()) as conn:
        rows = conn.execute("SELECT DISTINCT genre FROM games ORDER BY genre").fetchall()
        return [row["genre"] for row in rows]


def search_games(search="", platform_id=None, genre="", max_rating="",
                 multiplayer_only=False, sort="title", page=1, per_page=24):
    """
    Main catalogue query. Builds the WHERE clause from whichever
    filters the user picked. Each filter adds a condition string AND
    its value to a separate list, so values always go through ?.

    With 5000+ games we don't send them all at once. LIMIT/OFFSET
    returns one page, and a separate COUNT(*) query tells us how many
    matches there are in total (for "Page 2 of 40").
    Returns (games_on_this_page, total_matches).
    """
    conditions = []
    params = []

    if search:
        conditions.append("(g.title LIKE ? OR g.developer LIKE ?)")
        params.extend([f"%{search}%", f"%{search}%"])

   
    if platform_id:
        conditions.append(
            "g.game_id IN (SELECT game_id FROM game_platforms WHERE platform_id = ?)"
        )
        params.append(platform_id)

    if genre:
        conditions.append("g.genre = ?")
        params.append(genre)


    if max_rating in AGE_RATINGS:
        allowed = AGE_RATINGS[: AGE_RATINGS.index(max_rating) + 1]
        conditions.append(f"g.age_rating IN ({','.join('?' * len(allowed))})")
        params.extend(allowed)


    if multiplayer_only:
        conditions.append("g.multiplayer = 1")

    where_sql = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    order_sql = SORT_OPTIONS.get(sort, SORT_OPTIONS["title"])

   
    count_sql = f"SELECT COUNT(*) FROM games g {where_sql}"

    sql = f"""
        SELECT g.game_id, g.title, g.genre, g.developer, g.release_year,
               g.age_rating, g.multiplayer, g.image_url,
               GROUP_CONCAT(p.name, ', ') AS platforms,
               COUNT(p.platform_id)       AS platform_count
        FROM games g
        JOIN game_platforms gp ON g.game_id = gp.game_id
        JOIN platforms p       ON p.platform_id = gp.platform_id
        {where_sql}
        GROUP BY g.game_id
        ORDER BY {order_sql}
        LIMIT ? OFFSET ?
    """
    offset = (page - 1) * per_page
    with closing(get_connection()) as conn:
        total = conn.execute(count_sql, params).fetchone()[0]
        games = conn.execute(sql, params + [per_page, offset]).fetchall()
        return games, total


def get_game(game_id):
    """One game plus a list of its platforms, or None if the id doesn't exist."""
    with closing(get_connection()) as conn:
        game = conn.execute("SELECT * FROM games WHERE game_id = ?", (game_id,)).fetchone()
        if game is None:
            return None, []
        platforms = conn.execute(
            """
            SELECT p.platform_id, p.name, p.manufacturer
            FROM platforms p
            JOIN game_platforms gp ON p.platform_id = gp.platform_id
            WHERE gp.game_id = ?
            ORDER BY p.platform_id
            """,
            (game_id,),
        ).fetchall()
        return game, platforms


def platform_exists(platform_id):
    """Used to validate the platform dropdown value."""
    with closing(get_connection()) as conn:
        row = conn.execute(
            "SELECT 1 FROM platforms WHERE platform_id = ?", (platform_id,)
        ).fetchone()
        return row is not None
