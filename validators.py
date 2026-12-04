"""validators.py  --  every check on what the user sends, done on the server.

Checks in the browser (required, maxlength...) only help the user.
The real checks are here, and they run before anything is sent to
PokéAPI or saved in the database (proposal, sections 6 and 13).

Each function returns (error message or None, cleaned value).
"""
import re

EMAIL = re.compile(r"^[\w.+-]+@[\w-]+\.[\w.-]+$")
NUMBER = re.compile(r"^[0-9]{1,5}$")          # only 0-9, so "²" or "٢" are refused
POKEMON_NAME = re.compile(r"^[a-z0-9-]{1,30}$")  # PokéAPI names: "pikachu", "mr-mime", "porygon-z"


# ---------- accounts --------------------------------------------------
def validate_signup(form):
    """Email: required, looks like an email, 120 characters or less.
    Password: at least 8 characters, and the two password fields must match.
    (app.py also checks that the email is new.)"""
    errors = {}
    email = form.get("email", "").strip().lower()
    password = form.get("password", "")
    confirm = form.get("confirm", "")
    if email == "":
        errors["email"] = "Email is required."
    elif len(email) > 120:
        errors["email"] = "Email must be 120 characters or less."
    elif not EMAIL.match(email):
        errors["email"] = "Enter a valid email address."
    if len(password) < 8:
        errors["password"] = "Your password needs at least 8 characters."
    if confirm != password:
        errors["confirm"] = "The two passwords are not the same."
    return errors, email


def validate_login(form):
    """Email and password must both be filled in."""
    errors = {}
    email = form.get("email", "").strip().lower()
    password = form.get("password", "")
    if email == "":
        errors["email"] = "Email is required."
    if password == "":
        errors["password"] = "Password is required."
    return errors, email


# ---------- Pokémon content -------------------------------------------
def validate_search(raw):
    """Search text: trimmed, lowercase, between 1 and 30 characters."""
    text = (raw or "").strip().lower()
    if text == "":
        return "Type a name or a number to search.", text
    if len(text) > 30:
        return "Search text must be 30 characters or less.", text
    return None, text


def validate_type_name(raw, known_types):
    """Type name: must be one of the 18 types we got from PokéAPI /type."""
    name = (raw or "").strip().lower()
    if name not in known_types:
        return "This is not a Pokémon type.", name
    return None, name


def validate_pokemon_ref(raw):
    """A Pokédex number ("25", "025") or a PokéAPI name ("pikachu", "mr-mime").
    This only checks the shape. app.py then looks for it in our species list,
    and anything that is not there gives our 404 page."""
    text = (raw or "").strip().lower()
    if NUMBER.match(text) or POKEMON_NAME.match(text):
        return None, text
    return "This is not a Pokédex number or a Pokémon name.", text


def validate_pokemon_id(raw):
    """The pokemon_id sent by the "Save to favorites" form: a whole number.
    Returns the number as an int. (app.py then checks that it is a real
    Pokémon and that it is not already in the user's favorites.)"""
    text = (raw or "").strip()
    if not NUMBER.match(text):
        return "This is not a Pokédex number.", None
    return None, int(text)
