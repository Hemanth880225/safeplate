"""Searching restaurants and reading menus. Only safe dishes are ever shown."""

import re

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models import Dish, Profile, Restaurant
from .delivery import eta_minutes, is_open_now
from .errors import NotFound
from .safety import problem_with
from .views import DishView, MenuView, RestaurantView, Spice

DISHES_PER_RESULT = 3

# The dataset stores spice as 0-5; people think in words.
SPICE_LEVELS: dict[Spice, tuple[int, ...]] = {
    "low": (0, 1, 2),
    "medium": (3,),
    "high": (4,),
    "extra": (5,),
}


def spice_word(level: int) -> Spice:
    return next(word for word, levels in SPICE_LEVELS.items() if level in levels)


def dish_view(dish: Dish, restaurant: Restaurant, profile: Profile) -> DishView:
    return DishView(
        dish_id=dish.id,
        name=dish.name,
        price=dish.price,
        veg_type=dish.veg_type,
        jain_friendly=dish.jain_friendly,
        spice_level=dish.spice_level,
        spice=spice_word(dish.spice_level),
        allergens=dish.allergens,
        rating=dish.rating,
        eta_minutes=eta_minutes(dish.prep_minutes, restaurant, profile),
    )


# Diet and allergies come from the profile, so these words are not part of a dish name.
# Without this, an AI searching "jain gluten free" finds nothing.
NOT_A_NAME = re.compile(r"\b(\w+[- ]free|jain|vegetarian|food|dish(es)?|meals?)\b", re.IGNORECASE)


def name_words(query: str | None) -> list[str]:
    return NOT_A_NAME.sub(" ", query or "").lower().split()


def dish_words(words: list[str], restaurant: Restaurant) -> list[str]:
    """The words left to match against dishes, once a restaurant's name is taken out.

    "Desi Darbar 65" and "biryani from desi darbar" both name the place, not a dish.
    """
    text = " ".join(words)
    full = restaurant.name.lower()
    base = re.sub(r"\s+\d+$", "", full)
    if " " not in base:
        return words
    named = re.search(rf"\b{re.escape(base)}\b(\s+\d+\b)?", text)
    # "Desi Darbar 65" must not find Desi Darbar 11, but "desi darbar" finds both.
    if not named or (named[1] and f"{base} {named[1].strip()}" != full):
        return words
    rest = text[:named.start()] + text[named.end():]
    return [word for word in rest.split() if word not in ("from", "at")]


def search_restaurants(
    session: Session,
    profile: Profile,
    *,
    query: str | None = None,
    cuisine: str | None = None,
    veg_only: bool = False,
    max_price: int | None = None,
    spice: list[Spice] | None = None,
    min_rating: float | None = None,
    max_eta: int | None = None,
    limit: int = 10,
    closed: bool = False,  # True: look only among places outside their opening hours
) -> list[RestaurantView]:
    statement = (
        select(Restaurant)
        .where(Restaurant.city == profile.city)
        .options(selectinload(Restaurant.dishes))  # loads all dishes in one extra query
    )
    restaurants = session.scalars(statement).all()
    spice_levels = {level for word in spice or [] for level in SPICE_LEVELS[word]}
    words = name_words(query)
    cuisine = " ".join(name_words(cuisine))

    results = []
    for restaurant in restaurants:
        if (restaurant.is_open and is_open_now(restaurant)) == closed:
            continue
        if cuisine and restaurant.cuisine.lower() != cuisine:
            continue
        if min_rating is not None and restaurant.rating < min_rating:
            continue

        wanted = dish_words(words, restaurant)
        matches = []
        for dish in restaurant.dishes:
            if problem_with(dish, profile):
                continue
            if veg_only and dish.veg_type != "veg":
                continue
            if not all(word in dish.name.lower() for word in wanted):
                continue
            if max_price is not None and dish.price > max_price:
                continue
            if spice_levels and dish.spice_level not in spice_levels:
                continue
            view = dish_view(dish, restaurant, profile)
            if max_eta is not None and view.eta_minutes > max_eta:
                continue
            matches.append(view)

        if not matches:
            continue
        matches.sort(key=lambda d: (-d.rating, d.price))
        results.append(
            RestaurantView(
                restaurant_id=restaurant.id,
                name=restaurant.name,
                cuisine=restaurant.cuisine,
                rating=restaurant.rating,
                price_band=restaurant.price_band,
                eta_minutes=min(d.eta_minutes for d in matches),
                matching_dishes=matches[:DISHES_PER_RESULT],
            )
        )

    results.sort(key=lambda r: (-r.rating, r.eta_minutes, r.restaurant_id))
    return results[:limit]


def closed_note(session: Session, profile: Profile, **filters) -> str | None:
    """When nothing open matches, say which places would, and when they open."""
    found = search_restaurants(session, profile, closed=True, **{**filters, "max_eta": None, "limit": 3})
    if not found:
        return None
    places = []
    for r in found:
        saved = session.get(Restaurant, r.restaurant_id)
        when = f"opens {saved.opens_at:%H:%M}" if saved.is_open else "not taking orders at present"
        places.append(f"{r.name} ({when})")
    places = ", ".join(places)
    return f"Nothing open matches right now. These have matching dishes but are closed: {places}. Times are IST."


def safe_dish_names(session: Session, profile: Profile) -> dict[str, list[str]]:
    """Each restaurant's dishes this user may eat, without sizes. The web app picks card photos from these."""
    statement = select(Restaurant).where(Restaurant.city == profile.city).options(selectinload(Restaurant.dishes))
    return {
        r.id: sorted({d.name.split(" (")[0] for d in r.dishes if not problem_with(d, profile)})
        for r in session.scalars(statement)
    }


def get_menu(session: Session, profile: Profile, restaurant_id: str) -> MenuView:
    restaurant = session.get(Restaurant, restaurant_id)
    if restaurant is None or restaurant.city != profile.city:
        raise NotFound(f"No restaurant {restaurant_id} in {profile.city}")
    safe = [d for d in restaurant.dishes if not problem_with(d, profile)]
    return MenuView(
        restaurant_id=restaurant.id,
        name=restaurant.name,
        cuisine=restaurant.cuisine,
        rating=restaurant.rating,
        opens_at=f"{restaurant.opens_at:%H:%M}",
        closes_at=f"{restaurant.closes_at:%H:%M}",
        is_open=is_open_now(restaurant),
        dishes=[dish_view(d, restaurant, profile) for d in sorted(safe, key=lambda d: d.id)],
        hidden_unsafe_dishes=len(restaurant.dishes) - len(safe),
    )
