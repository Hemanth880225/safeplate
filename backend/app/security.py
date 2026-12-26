"""Password hashing and login tokens."""

import hashlib
import logging
import os
import secrets
from datetime import timedelta

import bcrypt
import jwt

from .db import DATABASE_URL
from .models import utc_now

TOKEN_LIFETIME = timedelta(days=7)
ALGORITHM = "HS256"


def load_secret() -> str:
    secret = os.getenv("JWT_SECRET", "")
    if len(secret) >= 32:
        return secret
    # A real deployment must never run with a guessable or changing secret.
    if not DATABASE_URL.startswith("sqlite"):
        raise RuntimeError("Set JWT_SECRET (at least 32 characters)")
    logging.warning("JWT_SECRET not set: using a temporary one, so tokens stop working on restart")
    return secrets.token_urlsafe(48)


JWT_SECRET = load_secret()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


# Checked when the email is unknown, so both kinds of failed login take as long.
DUMMY_HASH = hash_password("not-a-real-password")


def password_matches(password: str, password_hash: str | None) -> bool:
    data = password.encode()
    if len(data) > 72:  # bcrypt's limit
        return False
    matches = bcrypt.checkpw(data, (password_hash or DUMMY_HASH).encode())
    return matches and password_hash is not None


def create_token(user_id: int) -> str:
    claims = {"sub": str(user_id), "exp": utc_now() + TOKEN_LIFETIME}
    return jwt.encode(claims, JWT_SECRET, algorithm=ALGORITHM)


def read_token(token: str) -> int | None:
    """The user id inside a valid token, or None if it is fake or expired."""
    try:
        claims = jwt.decode(
            token, JWT_SECRET, algorithms=[ALGORITHM], options={"require": ["sub", "exp"]}
        )
        return int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        return None


def new_recovery_code() -> str:
    """64 random bits, written as XXXX-XXXX-XXXX-XXXX."""
    text = secrets.token_hex(8).upper()
    return "-".join(text[i:i + 4] for i in range(0, 16, 4))


def hash_recovery_code(code: str) -> str:
    # A fast hash is enough here: the code is random, so it cannot be guessed.
    clean = "".join(c for c in code.upper() if c.isalnum())
    return hashlib.sha256(clean.encode()).hexdigest()
