"""
Pokémon Finder -- GIN446 team project (group 5), a Flask web app.

Content comes from PokéAPI (see api_client.py). The only data we store is
user accounts and their favorite Pokémon (see models.py). Every check on
what the user sends is in validators.py. Authentication is email + password
with Flask sessions.

Run locally:   flask run --debug    ->   http://127.0.0.1:5000
"""
import os
import math
import random
from functools import wraps

from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, abort)
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash

from models import db, User, Favorite
import api_client
from validators import (validate_signup, validate_login, validate_search,
                        validate_type_name, validate_pokemon_ref, validate_pokemon_id)

app = Flask(__name__)

# Render sets RENDER=true on its servers, so we know when we are live.
ON_RENDER = os.environ.get("RENDER") is not None

# SECRET_KEY signs the session cookie. On Render it MUST come from the
# environment: with a known key, anyone could make a cookie for any user.
app.secret_key = os.environ.get("SECRET_KEY")
if not app.secret_key:
    if ON_RENDER:
        raise RuntimeError("SECRET_KEY is not set. Add it in Render > your service > Environment.")
    app.secret_key = "dev-only-change-me"   # only on our laptops

# Session cookie settings
app.config["SESSION_COOKIE_HTTPONLY"] = True     # JavaScript in the page cannot read it
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"    # other websites cannot send it with a form POST
app.config["SESSION_COOKIE_SECURE"] = ON_RENDER  # live site: only sent over HTTPS


def database_uri():
    """PostgreSQL on Render (DATABASE_URL), else a local SQLite file."""
    url = os.environ.get("DATABASE_URL")
    if url:
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql://", 1)
        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
        return url
    return "sqlite:///" + os.path.abspath("app.db")


app.config["SQLALCHEMY_DATABASE_URI"] = database_uri()
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)
with app.app_context():
    db.create_all()


# ---------- login helpers -------------------
def current_user():
    """The User who is logged in, or None."""
    user_id = session.get("user_id")
    if user_id is None:
        return None
    return db.session.get(User, user_id)

def log_in(user):
    """Start a fresh session for this user."""
    session.clear()
    session["user_id"] = user.id
    session["user_email"] = user.email

def is_own_page(target):
    """True only for a page of our own site, like "/favorites" or "/pokemon/25"."""
    return (bool(target) and target.startswith("/")
            and not target.startswith("//") and "\\" not in target)

def safe_next(target):
    """Where to go after logging in: the page asked for, if it is one of ours."""
    return target if is_own_page(target) else url_for("home")

def login_required(view):
    """Put @login_required on a route: visitors are sent to the login page.
    After they log in, they come back to the page they were on."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            session.clear()
            flash("Log in to save Pokémon to your favorites.", "error")
            if request.method == "GET":
                next_page = request.path              # e.g. /favorites
            else:
                next_page = request.form.get("next")  # e.g. the Pokémon page where "Save" was pressed
            if not is_own_page(next_page):
                next_page = None
            return redirect(url_for("login", next=next_page))
        return view(*args, **kwargs)
    return wrapped


def nice(name):
    """'mr-mime' -> 'Mr Mime' (the same as the nice() macro in macros.html)."""
    return name.replace("-", " ").title()



# ---------- content from PokeAPI ----------------------------
PER_PAGE = 20   # at most 20 Pokémon on one results page


def paginate(items, page):
    """Return (the items of this page, the page number, the number of pages)."""
    total_pages = max(1, math.ceil(len(items) / PER_PAGE))
    page = min(max(page, 1), total_pages)   # keep page between 1 and total_pages
    start = (page - 1) * PER_PAGE
    return items[start:start + PER_PAGE], page, total_pages


@app.route("/")
def home():
    try:
        types = api_client.get_type_names()
    except api_client.PokeAPIError:
        types = []   # PokéAPI is down: still show the page, home.html explains why there are no types
    return render_template("home.html", types=types)


@app.route("/search")
def search():
    error, text = validate_search(request.args.get("q", ""))
    if error:
        flash(error)
        return redirect(url_for("home"))
    matches = api_client.search(text)
    page_items, page, total_pages = paginate(matches, request.args.get("page", 1, type=int))
    return render_template("results.html", query=text, total=len(matches),
                           pokemons=api_client.get_cards(page_items),
                           page=page, total_pages=total_pages)


@app.route("/type/<name>")
def type_page(name):
    error, name = validate_type_name(name, api_client.get_type_names())
    if error:
        abort(404)
    members = api_client.get_type_members(name)
    page_items, page, total_pages = paginate(members, request.args.get("page", 1, type=int))
    return render_template("type.html", type_name=name, total=len(members),
                           pokemons=api_client.get_cards(page_items),
                           page=page, total_pages=total_pages)


@app.route("/pokemon/<name_or_id>")
def pokemon_page(name_or_id):
    error, text = validate_pokemon_ref(name_or_id)
    if error:
        abort(404)
    species = api_client.find_species(text)
    if species is None:
        abort(404)
    data = api_client.get_pokemon_details(species["id"])
    if data is None:
        abort(404)
    favorite_ids = set()
    if current_user() is not None:
        saved = Favorite.query.filter_by(user_id=session["user_id"]).all()
        favorite_ids = {str(f.pokemon_id) for f in saved}
    return render_template("pokemon.html", pokemon=data, favorite_ids=favorite_ids)



@app.route("/random")
def random_pokemon():
    species = random.choice(api_client.get_species_list())
    return redirect(url_for("pokemon_page", name_or_id=species["id"]))


@app.errorhandler(400)
def bad_request(error):
    return render_template("400.html"), 400


@app.errorhandler(404)
def not_found(error):
    return render_template("404.html",
                           message="We could not find this page or this Pokémon."), 404


@app.errorhandler(api_client.PokeAPIError)
def pokeapi_down(error):
    return render_template("api_error.html"), 503


# ===================================================================
# ACCOUNTS AND FAVORITES (Joseph)
# ===================================================================
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        errors, email = validate_signup(request.form)
        if not errors and User.query.filter_by(email=email).first() is not None:
            errors["email"] = "This email already has an account."
        if errors:
            return render_template("signup.html", errors=errors, email=email)
        user = User(email=email, password_hash=generate_password_hash(request.form["password"]))
        db.session.add(user)
        db.session.commit()
        log_in(user)
        flash("Welcome! Your account is ready.", "success")
        return redirect(url_for("home"))
    return render_template("signup.html", errors={}, email="")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        errors, email = validate_login(request.form)
        if errors:
            return render_template("login.html", email=email, error="Type your email and your password.")
        user = User.query.filter_by(email=email).first()
        # One message for both cases, so nobody can test which emails have an account.
        if user is None or not check_password_hash(user.password_hash, request.form["password"]):
            return render_template("login.html", email=email, error="Wrong email or password. Check them and try again.")
        log_in(user)
        flash("Welcome back!", "success")
        return redirect(safe_next(request.form.get("next")))
    return render_template("login.html", error=None, email="")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("You are logged out.", "success")
    return redirect(url_for("home"))


# ---------- favorites (login required) -----------------------------
@app.route("/favorites")
@login_required
def favorites():
    rows = (Favorite.query.filter_by(user_id=session["user_id"])
            .order_by(Favorite.saved_at.desc(), Favorite.id.desc()).all())
    return render_template("favorites.html", favorites=rows)


@app.route("/favorites/add", methods=["POST"])
@login_required
def favorites_add():
    error, pokemon_id = validate_pokemon_id(request.form.get("pokemon_id"))
    species = api_client.find_species(pokemon_id) if error is None else None
    if species is None:
        abort(400)   # not a real Pokémon: nothing is saved
    user_id = session["user_id"]   # always the logged-in user, never an id from the form
    if Favorite.query.filter_by(user_id=user_id, pokemon_id=species["id"]).first():
        flash("Already in your favorites.", "error")
        return redirect(url_for("favorites"))
    db.session.add(Favorite(user_id=user_id,
                            pokemon_id=species["id"],
                            pokemon_name=species["name"],
                            sprite_url=f"{api_client.SPRITE_URL}/{species['id']}.png"))
    try:
        db.session.commit()
    except IntegrityError:
        # Two clicks at the same time: the unique rule in models.py stops the second one.
        db.session.rollback()
        flash("Already in your favorites.", "error")
        return redirect(url_for("favorites"))
    flash(f"{nice(species['name'])} is saved in your favorites.", "success")
    return redirect(url_for("favorites"))


@app.route("/favorites/remove/<int:fav_id>", methods=["POST"])
@login_required
def favorites_remove(fav_id):
    # Look for the favorite by its id AND the logged-in user: nobody can remove someone else's.
    fav = Favorite.query.filter_by(id=fav_id, user_id=session["user_id"]).first()
    if fav is None:
        abort(404)
    name = fav.pokemon_name
    db.session.delete(fav)
    db.session.commit()
    flash(f"{nice(name)} was removed from your favorites.", "success")
    return redirect(url_for("favorites"))

if __name__ == "__main__":
    app.run(debug=True)
