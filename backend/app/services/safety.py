"""Allergy and diet rules. Plain code, so no prompt can talk its way past them."""

from ..models import Dish, Profile
from .errors import OrderError


def problem_with(dish: Dish, profile: Profile) -> str | None:
    """Why this user must not get this dish, or None if it is fine."""
    clashes = sorted(set(dish.allergens) & set(profile.allergens))
    if clashes:
        return f"contains {', '.join(clashes)}, which you are allergic to"

    diet_ok = {
        "veg": dish.veg_type == "veg",
        "jain": dish.veg_type == "veg" and dish.jain_friendly,
        "eggetarian": dish.veg_type in ("veg", "egg"),
        "nonveg": True,
    }
    # An unknown diet value is refused, never allowed by accident.
    if not diet_ok.get(profile.diet, False):
        return f"does not fit your {profile.diet} diet"
    return None


def require_safe(dish: Dish, profile: Profile) -> None:
    problem = problem_with(dish, profile)
    if problem:
        raise OrderError(f"{dish.name} {problem}")
