"""Sign up, log in and log out. Accounts are kept in a local SQLite file (users.db)."""
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import time
from contextlib import closing

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel

router = APIRouter(prefix="/auth")

DB_PATH = os.environ.get("SKAIDOC_DB", "users.db")
COOKIE = "skaidoc_session"
SESSION_SECONDS = 30 * 24 * 3600
WINDOW, MAX_FAILS = 15 * 60, 5
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

_fails: dict = {}  # (ip, email) -> times of recent wrong passwords


def db():
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    return con


with closing(db()) as con, con:
    con.execute(
        "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT NOT NULL,"
        " email TEXT NOT NULL UNIQUE, password TEXT NOT NULL, created REAL NOT NULL)"
    )
    con.execute(
        "CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY,"
        " user_id INTEGER NOT NULL, expires REAL NOT NULL)"
    )


def hash_password(password: str, salt: bytes = None) -> str:
    salt = salt or secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return salt.hex() + ":" + key.hex()


def password_ok(password: str, stored: str) -> bool:
    salt = bytes.fromhex(stored.split(":")[0])
    return hmac.compare_digest(hash_password(password, salt), stored)


_DUMMY = hash_password("not-a-real-password")


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def start_session(request: Request, response: Response, user_id: int):
    token = secrets.token_urlsafe(32)
    with closing(db()) as con, con:
        con.execute("DELETE FROM sessions WHERE expires < ?", (time.time(),))
        con.execute(
            "INSERT INTO sessions VALUES (?, ?, ?)",
            (token_hash(token), user_id, time.time() + SESSION_SECONDS),
        )
    response.set_cookie(
        COOKIE, token, max_age=SESSION_SECONDS, httponly=True, samesite="lax",
        secure="https" in (request.url.scheme, request.headers.get("x-forwarded-proto")),
    )


def current_user(request: Request):
    """The logged-in user as {name, email}, or None. Other tools can import this."""
    token = request.cookies.get(COOKIE)
    if not token:
        return None
    with closing(db()) as con:
        row = con.execute(
            "SELECT u.name, u.email FROM sessions s JOIN users u ON u.id = s.user_id"
            " WHERE s.token = ? AND s.expires > ?",
            (token_hash(token), time.time()),
        ).fetchone()
    return dict(row) if row else None


class SignupData(BaseModel):
    name: str
    email: str
    password: str


class LoginData(BaseModel):
    email: str
    password: str


@router.post("/signup")
def signup(data: SignupData, request: Request, response: Response):
    name, email = data.name.strip(), data.email.strip().lower()
    if not 1 <= len(name) <= 60:
        raise HTTPException(400, "Please enter your name (up to 60 characters).")
    if len(email) > 254 or not EMAIL_RE.match(email):
        raise HTTPException(400, "Please enter a valid email address.")
    if not 8 <= len(data.password) <= 128:
        raise HTTPException(400, "The password must be 8 to 128 characters long.")
    try:
        with closing(db()) as con, con:
            user_id = con.execute(
                "INSERT INTO users (name, email, password, created) VALUES (?, ?, ?, ?)",
                (name, email, hash_password(data.password), time.time()),
            ).lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(409, "An account with this email already exists. Please log in.")
    start_session(request, response, user_id)
    return {"name": name, "email": email}


@router.post("/login")
def login(data: LoginData, request: Request, response: Response):
    email = data.email.strip().lower()[:254]
    key = (request.client.host if request.client else "", email)
    now = time.time()
    recent = [t for t in _fails.get(key, []) if now - t < WINDOW]
    if len(recent) >= MAX_FAILS:
        raise HTTPException(429, "Too many wrong attempts. Try again in 15 minutes.")
    with closing(db()) as con:
        user = con.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    ok = len(data.password) <= 128 and password_ok(data.password[:128], user["password"] if user else _DUMMY)
    if not user or not ok:
        _fails[key] = recent + [now]
        raise HTTPException(401, "Wrong email or password.")
    _fails.pop(key, None)
    start_session(request, response, user["id"])
    return {"name": user["name"], "email": user["email"]}


@router.post("/logout")
def logout(request: Request, response: Response):
    token = request.cookies.get(COOKIE)
    if token:
        with closing(db()) as con, con:
            con.execute("DELETE FROM sessions WHERE token = ?", (token_hash(token),))
    response.delete_cookie(COOKIE)
    return {"ok": True}


@router.get("/me")
def me(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    return {"user": current_user(request)}
