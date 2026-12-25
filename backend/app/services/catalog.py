"""Searching restaurants and reading menus. Only safe dishes are ever shown."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models import Dish, Profile, Restaurant
from .delivery import eta_minutes, is_open_now
from .errors import NotFound
from .safety import problem_with
from .views import DishView, MenuView, RestaurantView

DISHES_PER_RESULT = 3


def dish_view(dish: Dish, restaurant: Restaurant, profile: Profile) -> DishView:
    return DishView(
        dish_id=dish.id,
        name=dish.name,
        price=dish.price,
        veg_type=dish.veg_type,
        jain_friendly=dish.jain_friendly,
        spice_level=dish.spice_level,
        allergens=dish.allergens,
        rating=dish.rating,
        eta_minutes=eta_minutes(dish.prep_minutes, restaurant, profile),
    )


def search_restaurants(
    session: Session,
    profile: Profile,
    *,
    query: str | None = None,
    cuisine: str | None = None,
    veg_only: bool = False,
    max_price: int | None = None,
    min_spice: int | None = None,
    max_spice: int | None = None,
    min_rating: float | None = None,
    max_eta: int | None = None,
    limit: int = 10,
) -> list[RestaurantView]:
    statement = (
        select(Restaurant)
        .where(Restaurant.city == profile.city)
        .options(selectinload(Restaurant.dishes))  # loads all dishes in one extra query
    )
    restaurants = session.scalars(statement).all()

    results = []
    for restaurant in restaurants:
        if not is_open_now(restaurant):
            continue
        if cuisine and restaurant.cuisine.lower() != cuisine.strip().lower():
            continue
        if min_rating is not None and restaurant.rating < min_rating:
            continue

        matches = []
        for dish in restaurant.dishes:
            if problem_with(dish, profile):
                continue
            if veg_only and dish.veg_type != "veg":
                continue
            if query and query.strip().lower() not in dish.name.lower():
                continue
            if max_price is not None and dish.price > max_price:
                continue
            if min_spice is not None and dish.spice_level < min_spice:
                continue
            if max_spice is not None and dish.spice_level > max_spice:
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


def get_menu(session: Session, profile: Profile, restaurant_id: str) -> MenuView:
    restaurant = session.get(Restaurant, restaurant_id)
    if restaurant is None or restaurant.city != profile.city:
        raise NotFound(f"No restaurant {restaurant_id} in {profile.city}")
    safe = [d for d in restaurant.dishes if not problem_with(d, profile)]
    return MenuView(
        restaurant_id=restaurant.id,
        name=restaurant.name,
        is_open=is_open_now(restaurant),
        dishes=[dish_view(d, restaurant, profile) for d in sorted(safe, key=lambda d: d.id)],
        hidden_unsafe_dishes=len(restaurant.dishes) - len(safe),
    )
