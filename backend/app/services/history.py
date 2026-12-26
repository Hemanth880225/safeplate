"""What the user usually orders, worked out from their past orders. Plain counting, no AI."""

from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Dish, Order, Profile, Restaurant
from .delivery import is_open_now
from .safety import problem_with
from .views import LineView, UsualView


def usual_order(session: Session, profile: Profile) -> UsualView | None:
    """The basket ordered most often (newest wins a tie) that is still safe to order."""
    statement = (
        select(Order)
        .where(Order.user_id == profile.user_id, Order.status != "CANCELLED")
        .order_by(Order.id.desc())
    )
    baskets = Counter(
        (order.restaurant_id, tuple(sorted((i.dish_id, i.quantity) for i in order.items)))
        for order in session.scalars(statement)
    )
    # most_common keeps the first-seen order for ties, and the newest orders come first.
    for (restaurant_id, basket), times in baskets.most_common():
        restaurant = session.get(Restaurant, restaurant_id)
        if restaurant is None or restaurant.city != profile.city:
            continue
        dishes = [(session.get(Dish, dish_id), quantity) for dish_id, quantity in basket]
        # Allergies or diet may have changed since it was ordered.
        if any(dish is None or problem_with(dish, profile) for dish, _ in dishes):
            continue
        lines = [
            LineView(dish_id=d.id, name=d.name, quantity=q, unit_price=d.price, line_total=d.price * q)
            for d, q in dishes
        ]
        return UsualView(
            restaurant_id=restaurant.id,
            restaurant_name=restaurant.name,
            items=lines,
            total=sum(line.line_total for line in lines),
            times_ordered=times,
            is_open=is_open_now(restaurant),
        )
    return None
