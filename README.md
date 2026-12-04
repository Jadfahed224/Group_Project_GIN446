# Pokémon Finder

GIN446 team project, group 5. A small web app for looking up Pokémon.

Type a name, part of a name (like `char`) or a Pokédex number, and the app shows
the Pokémon that match. Each Pokémon has its own page with its picture, types,
height, weight, abilities, base stats and evolution line. You can also browse
all the Pokémon of one type or open a random one. People who sign up can save
the Pokémon they like and find them again later from any device.

- **Live site:** https://group-project-gin446.onrender.com/
- **Data:** [PokéAPI](https://pokeapi.co/) (free, no key needed)

## Team

| Member | Main responsibility |
|---|---|
| Jean El Beainy | PokéAPI client, search, type and Pokémon pages |
| Jad Fahed | Templates, CSS, phone layout, loading and error pages |
| Joseph Merza | Accounts, favorites, database and Render deployment |

## Features

- Search by full name, part of a name or Pokédex number. Symbols are ignored, so `Mr. Mime` finds Mr. Mime.
- Results show at most 20 Pokémon per page, with Previous and Next.
- Browse the 18 types, or open a random Pokémon.
- Pokémon page: picture, number, category, types, description, height (m), weight (kg),
  abilities (hidden ones are marked), base stats with their total, and the evolution
  line (branches like Eevee's included).
- Accounts: sign up with email and password, log in, log out.
- Favorites: save, list (newest first) and remove. Each user only sees their own list.
- Works on a phone. A loading message appears while data comes in, and there are clear
  pages for "no match", "not found" and "PokéAPI is not answering".

## How it works

```
Browser  <->  Flask (app.py)  <->  PokéAPI          (all Pokémon content)
                      |
                      +---------->  PostgreSQL      (user accounts and favorites)
```

The browser only talks to our Flask app. Flask calls PokéAPI with `requests`
(5 second timeout on every call) and keeps the answers in memory for one hour.
PokéAPI can only find a Pokémon by its exact name or number, so we download the
list of all species names once and search inside it ourselves.

## Run it on your laptop

1. Open this folder in VS Code.
2. Create and activate a virtual environment:
   - Windows: `python -m venv venv` then `venv\Scripts\activate`
   - macOS/Linux: `python3 -m venv venv` then `source venv/bin/activate`
3. `pip install -r requirements.txt`
4. Run the app: `flask run --debug`
5. Open `http://127.0.0.1:5000`.

Without `DATABASE_URL`, the app uses a local SQLite file (`app.db`). The tables are
created when the app starts. After changing `models.py`, run `python reset_db.py`
(this deletes the local data).

## Environment variables

| Name | Where | What it is |
|---|---|---|
| `SECRET_KEY` | Render (required) | Long random text that signs the session cookie. The app refuses to start on Render without it. Make one with `python -c "import secrets; print(secrets.token_hex(32))"`. |
| `DATABASE_URL` | Render | The PostgreSQL "Internal Database URL" from Render. |
| `RENDER` | Set by Render itself | Tells the app it is live: the session cookie is then only sent over HTTPS. |

Never push real values to GitHub. `.env` is in `.gitignore`.

## Deploy on Render

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`
- Add `SECRET_KEY` and `DATABASE_URL` under Environment.

On the free plan, Render puts the app to sleep after about 15 minutes without
visitors. The next visit wakes it up, which can take a while, and the in-memory
PokéAPI cache starts empty again. Favorites are not affected: they are in PostgreSQL.

## Routes

| Method | Path | Purpose | Login? |
|---|---|---|---|
| GET | `/` | Home: search box, type buttons, random button | No |
| GET | `/search?q=<text>&page=<n>` | Results for a name, part of a name or a number | No |
| GET | `/type/<name>?page=<n>` | All the Pokémon of one type | No |
| GET | `/pokemon/<name_or_id>` | Page of one Pokémon | No |
| GET | `/random` | Redirects to a random Pokémon | No |
| GET, POST | `/signup` | Sign up form, creates the account | No |
| GET, POST | `/login` | Log in form, starts the session | No |
| POST | `/logout` | Ends the session | Yes |
| GET | `/favorites` | My saved Pokémon | Yes |
| POST | `/favorites/add` | Saves a Pokémon (form field `pokemon_id`) | Yes |
| POST | `/favorites/remove/<id>` | Removes one of my favorites | Yes |

## Security

- Passwords are hashed with Werkzeug and never stored as plain text.
- Every input is checked on the server, in `validators.py`.
- Favorites are always looked up with the user id from the session, never from the form.
- After login, the app only redirects to pages of our own site.
- The session cookie is `HttpOnly` and `SameSite=Lax`, and also `Secure` on Render.

## Tests

With the virtual environment active, run each file on its own:

```
python test_pokeapi_routes.py        # search, types, Pokémon pages, errors, cache (needs internet)
python test_accounts_favorites.py    # sign up, log in, favorites, validators (no internet needed)
```

`test_accounts_favorites.py` uses a fake PokéAPI and an in-memory database, so it never
touches `app.db`.

## Project structure

```
app.py                       routes, login and favorites
api_client.py                every call to PokéAPI, the search and the cache
validators.py                every server-side check on user input
models.py                    database tables: User, Favorite
reset_db.py                  re-create the local tables
templates/                   pages (Jinja)
static/                      style.css and logo.svg
test_pokeapi_routes.py       tests for the Pokémon pages
test_accounts_favorites.py   tests for accounts and favorites
requirements.txt             packages, with fixed versions
Procfile                     start command (gunicorn)
```

## Credits

Pokémon data comes from [PokéAPI](https://pokeapi.co/). Pokémon and its names belong to
Nintendo, Game Freak and Creatures.
