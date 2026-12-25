"""Decisions Genie makes in code, without asking the LLM."""

import re

from ..schemas import ALLERGEN_ALIASES, ALLERGENS

# The whole message must be one of these. "yes but make it two" is not a yes.
YES = {
    "yes", "yes please", "y", "confirm", "confirm order", "yes confirm", "place order",
    "place the order", "yes place it", "go ahead", "haan", "ha", "avunu", "sare",
}
NO = {"no", "no thanks", "cancel", "stop", "dont order", "don't order", "vaddu", "nahi"}

ALLERGY_WORDS = {name.replace("_", " "): [name] for name in ALLERGENS}
ALLERGY_WORDS.update({word.replace("_", " "): names for word, names in ALLERGEN_ALIASES.items()})
ALLERGY_WORDS.update({"groundnut": ["peanut"], "groundnuts": ["peanut"], "lactose intolerant": ["dairy"]})


def normalise(message: str) -> str:
    return " ".join(re.sub(r"[^\w\s']", " ", message.lower()).split())


def is_yes(message: str) -> bool:
    return normalise(message) in YES


def is_no(message: str) -> bool:
    return normalise(message) in NO


def allergies_mentioned(message: str) -> list[str]:
    """Allergens named as something to avoid. When unsure we block more, not less."""
    text = normalise(message)
    found: set[str] = set()
    for word, names in ALLERGY_WORDS.items():
        w = re.escape(word)
        avoid = rf"\b(no|without|allergic to|allergy to|avoid) {w}\b|\b{w} (allergy|free)\b"
        if re.search(avoid, text) or (word == "lactose intolerant" and word in text):
            found.update(names)
    return sorted(found)


def price_limit(message: str) -> int | None:
    """"under ₹300" or "below rs 300" gives 300."""
    match = re.search(r"\b(?:under|below|within|less than|max)\s*(?:₹|rs\.?|inr)?\s*(\d{2,6})\b(?!\s*min)", message.lower())
    return int(match.group(1)) if match else None
