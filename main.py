"""
main.py - GameVault Flask server
--------------------------------
Run with:  python main.py
Then open the forwarded port 5000 link in Codespaces.

Routes
    /                 console launcher (pick a console from a carousel)
    /games            catalogue with search + filters
    /game/<id>        details for one game and its consoles
    /consoles         old address - redirects to /
    /offline          page the service worker shows with no internet
    /serviceworker.js service worker served from the site root
"""

import re

from flask import Flask, redirect, render_template, request, send_from_directory, url_for

import database_manager as db

app = Flask(__name__)

MAX_SEARCH_LENGTH = 50
PER_PAGE = 24

SEARCH_PATTERN = re.compile(r"^[\w\s'’:!&.,\-]*$")


PLATFORM_BADGES = {
    "PC": ("PC", "pc"),
    "PlayStation 5": ("PS5", "sony"),
    "PlayStation 4": ("PS4", "sony"),
    "Xbox Series X|S": ("Xbox Series", "microsoft"),
    "Xbox One": ("Xbox One", "microsoft"),
    "Nintendo Switch": ("Switch", "nintendo"),
    "Nintendo Switch 2": ("Switch 2", "nintendo"),
    "Mobile (iOS/Android)": ("Mobile", "mobile"),
}


DEVICE_KINDS = {
    "PC": "pc",
    "PlayStation 5": "tower",
    "PlayStation 4": "slab",
    "Xbox Series X|S": "tower",
    "Xbox One": "slab",
    "Nintendo Switch": "hybrid",
    "Nintendo Switch 2": "hybrid2",
    "Mobile (iOS/Android)": "phone",
}


@app.context_processor
def template_helpers():
    """Makes these helpers available inside every Jinja2 template."""
    def badge(name):
        return PLATFORM_BADGES.get(name, (name, "other"))

    def slug(text):
        return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")

    def device(name):
        return DEVICE_KINDS.get(name, "pad")

    return {"badge": badge, "slug": slug, "device": device}


def read_filters(args):
    """
    Read the query-string values and VALIDATE every one of them.
    Anything unexpected is ignored and a friendly message is added,
    so bad input can never break the page or reach the database raw.
    """
    errors = []


    search = args.get("search", "").strip()
    if len(search) > MAX_SEARCH_LENGTH:
        errors.append(f"Search was shortened to {MAX_SEARCH_LENGTH} characters.")
        search = search[:MAX_SEARCH_LENGTH]
    if not SEARCH_PATTERN.match(search):
        errors.append("Search can only use letters, numbers, spaces and basic punctuation.")
        search = ""

  
    platform_id = None
    platform_raw = args.get("platform", "")
    if platform_raw:
        if platform_raw.isdigit() and db.platform_exists(int(platform_raw)):
            platform_id = int(platform_raw)
        else:
            errors.append("That console isn't in the catalogue, so it was ignored.")

   
    genre = args.get("genre", "")
    if genre and genre not in db.get_genres():
        errors.append("Unknown genre was ignored.")
        genre = ""

   
    max_rating = args.get("rating", "")
    if max_rating and max_rating not in db.AGE_RATINGS:
        errors.append("Unknown age rating was ignored.")
        max_rating = ""


    multiplayer_only = args.get("multiplayer") == "1"
    sort = args.get("sort", "title")
    if sort not in db.SORT_OPTIONS:
        sort = "title"

    filters = {
        "search": search,
        "platform_id": platform_id,
        "genre": genre,
        "max_rating": max_rating,
        "multiplayer_only": multiplayer_only,
        "sort": sort,
    }
    return filters, errors


def read_page(args):
    """Page number must be a whole number of at least 1."""
    raw = args.get("page", "1")
    return int(raw) if raw.isdigit() and int(raw) >= 1 else 1


@app.route("/")
def home():
    """Console launcher: a carousel of every platform plus 'All games'."""
    return render_template("home.html", platforms=db.get_platforms(),
                           total=db.count_games())


@app.route("/games")
def index():
    filters, errors = read_filters(request.args)
    page = read_page(request.args)
    games, total = db.search_games(**filters, page=page, per_page=PER_PAGE)

    total_pages = max(1, -(-total // PER_PAGE))  
    if page > total_pages:
        page = total_pages
        games, total = db.search_games(**filters, page=page, per_page=PER_PAGE)

    page_args = {k: v for k, v in request.args.items() if k != "page" and v}

    return render_template(
        "index.html",
        games=games,
        total=total,
        page=page,
        total_pages=total_pages,
        page_args=page_args,
        filters=filters,
        errors=errors,
        platforms=db.get_platforms(),
        genres=db.get_genres(),
        ratings=db.AGE_RATINGS,
    )


@app.route("/game/<int:game_id>")
def game_detail(game_id):
    game, platforms = db.get_game(game_id)
    if game is None:
        return render_template("404.html"), 404
    return render_template("game.html", game=game, platforms=platforms)


@app.route("/consoles")
def consoles():
   
    return redirect(url_for("home"), code=301)


@app.route("/offline")
def offline():
    return render_template("offline.html")


@app.route("/serviceworker.js")
def serviceworker():

    response = send_from_directory("static", "serviceworker.js",
                                   mimetype="application/javascript")
    response.headers["Cache-Control"] = "no-cache"
    return response


@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404


if __name__ == "__main__":
 
    app.run(host="0.0.0.0", port=5000, debug=True)
