"""Tests must never touch the real database or call a paid AI, whatever .env says."""

import os

import pytest

# Set before the app is imported; values from .env do not replace existing ones.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["GEMINI_API_KEY"] = ""
os.environ["OPENROUTER_API_KEY"] = ""


@pytest.fixture(autouse=True)
def fresh_rate_limits():
    from app import limits

    limits.clear()
