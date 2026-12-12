# GameVault – Video Game Catalogue PWA

Year 12 Software Engineering – AT1 Progressive Web App (Pathway A: Python Flask + SQLite3)

GameVault is a catalogue of **12,934 video games**: 34 entered and checked by hand, plus 12,900 imported from the *Video Game Sales 2024* dataset (VGChartz data, published on Kaggle). Users can search by title or developer and filter by **console**, **genre**, **age rating** and **multiplayer**, and sort the results 24 per page. Each game shows every platform it was released on.

## Run it in Codespaces

```bash
python -m pip install -r requirements.txt
sqlite3 database/data_source.db < database/my_queries.sql   # (re)build the database
python main.py
```

Open the **Ports** tab → forwarded port **5000**. Stop with `Ctrl+C`.

## Project structure

```
main.py                  Flask routes + input validation
database_manager.py      All SQLite3 queries (parameterised)
requirements.txt
folders.txt              Folder list used by the Bash loop
scripts/build_big_sql.py Record of how the 12,900 imported games were turned into SQL
setup_commands.sh        Bash commands used to set up the project
database/
    my_queries.sql       CREATE TABLE, INSERT and test SELECT statements
    data_source.db       SQLite3 database (built from my_queries.sql)
templates/               Jinja2 HTML: layout, home (launcher), index (catalogue), game, offline, 404, _devices (console drawings)
static/
    css/style.css        Responsive, accessible styles
    js/app.js            Service worker registration, auto-filter, validation, shortcuts
    js/launcher.js       Console carousel on the home page
    manifest.json        PWA manifest
    serviceworker.js     Caching + offline fallback (served at /serviceworker.js)
    icons/               App icons (192, 512, maskable)
working_documents/       Diary, timeline, testing table, DB plan, presentation notes
```

## Pages

| Address | What it shows |
|---|---|
| `/` | **Console launcher** – a carousel of the 8 consoles + "All games", like a games-console menu. Arrow keys / swipe / click to move, Enter to choose. Shows the game count, a clock and online status. |
| `/games` | The catalogue with search, filters, sorting and pages (`/games?platform=2` = PS5 games) |
| `/game/<id>` | One game's details and consoles |
| `/consoles` | Old address – redirects to `/` |

Keyboard shortcuts on every page: **Esc** = back to consoles, **/** = search.

## Search / filter features

| Feature | How it works |
|---|---|
| Text search | `title LIKE ? OR developer LIKE ?` |
| Console filter | Sub-query on the `game_platforms` link table |
| Genre filter | `genre = ?` |
| Age rating filter | Shows that rating and everything below it |
| Multiplayer only | `multiplayer = 1` |
| Sort | Whitelisted ORDER BY options (title, newest, oldest, most consoles) |
| Pages | `LIMIT ? OFFSET ?` – 24 games per page, plus a `COUNT(*)` query for the total |

## Data notes

- **Box art:** about 10,700 games show a cover image. The images are *linked* from VGChartz (the `image_url` column), not copied into this project. If a game has no image, or the image can't load (e.g. offline), the coloured letter tile shows instead.

- Imported games have **no age rating, multiplayer info or description** (the dataset doesn't include them), so those are `NULL` and show as "Not rated" / "Unknown". The age-rating and multiplayer filters only return games where that information is known.
- The dataset was collected in January 2024, so imported games' platform lists stop there (e.g. no Switch 2 or PS5 ports released later). Only the 34 hand-checked games include Switch 2.

