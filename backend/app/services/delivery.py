"""Is a restaurant open, and how long will the food take?"""

import math
from datetime import datetime, time, timedelta, timezone

from ..models import Profile, Restaurant
from .errors import OrderError

IST = timezone(timedelta(hours=5, minutes=30))  # India has no daylight saving
AVERAGE_SPEED_KMH = 20  # assumed speed of a delivery rider in city traffic


def now_ist() -> datetime:
    return datetime.now(IST)


def within_hours(opens: time, closes: time, now: time) -> bool:
    if opens <= closes:
        return opens <= now < closes
    return now >= opens or now < closes  # open past midnight, e.g. 18:00-02:00


def is_open_now(restaurant: Restaurant) -> bool:
    return restaurant.is_open and within_hours(restaurant.opens_at, restaurant.closes_at, now_ist().time())


def require_can_deliver(restaurant: Restaurant, profile: Profile) -> None:
    if restaurant.city != profile.city:
        raise OrderError(f"{restaurant.name} is in {restaurant.city}; you are in {profile.city}")
    if not is_open_now(restaurant):
        raise OrderError(f"{restaurant.name} is closed right now")


def distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Straight-line distance on a globe (haversine formula)."""
    lat1, lng1, lat2, lng2 = map(math.radians, (lat1, lng1, lat2, lng2))
    a = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    )
    return 2 * 6371 * math.asin(math.sqrt(a))


def eta_minutes(prep_minutes: int, restaurant: Restaurant, profile: Profile) -> int:
    km = distance_km(restaurant.lat, restaurant.lng, profile.lat, profile.lng)
    return prep_minutes + math.ceil(km / AVERAGE_SPEED_KMH * 60)
