"""One cart per user, holding dishes from one restaurant."""

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..models import CartItem, Confirmation, Dish, Order, Profile
from .delivery import eta_minutes, require_can_deliver
from .errors import NotFound, OrderError
from .safety import require_safe
from .views import CartView, LineView

MAX_QUANTITY = 50


def cart_items(session: Session, user_id: int) -> list[CartItem]:
    statement = select(CartItem).where(CartItem.user_id == user_id).order_by(CartItem.dish_id)
    return list(session.scalars(statement))


def drop_unused_previews(session: Session, user_id: int) -> None:
    """A preview describes one exact cart, so any change makes it worthless."""
    used = select(Order.confirmation_id).where(Order.user_id == user_id)
    session.execute(
        delete(Confirmation).where(Confirmation.user_id == user_id, Confirmation.id.not_in(used))
    )


def view_cart(session: Session, profile: Profile) -> CartView:
    items = cart_items(session, profile.user_id)
    if not items:
        return CartView(restaurant_id=None, restaurant_name=None, items=[], total=0, eta_minutes=None)

    restaurant = items[0].dish.restaurant
    lines = [
        LineView(
            dish_id=i.dish_id,
            name=i.dish.name,
            quantity=i.quantity,
            unit_price=i.dish.price,
            line_total=i.dish.price * i.quantity,
        )
        for i in items
    ]
    return CartView(
        restaurant_id=restaurant.id,
        restaurant_name=restaurant.name,
        items=lines,
        total=sum(line.line_total for line in lines),
        eta_minutes=eta_minutes(max(i.dish.prep_minutes for i in items), restaurant, profile),
    )


def check_quantity(quantity: int) -> None:
    if not 1 <= quantity <= MAX_QUANTITY:
        raise OrderError(f"Quantity must be between 1 and {MAX_QUANTITY}")


def add_to_cart(session: Session, profile: Profile, dish_id: str, quantity: int = 1) -> CartView:
    check_quantity(quantity)
    dish = session.get(Dish, dish_id)
    if dish is None:
        raise NotFound(f"No dish {dish_id}")
    require_safe(dish, profile)
    require_can_deliver(dish.restaurant, profile)

    items = cart_items(session, profile.user_id)
    if items and items[0].dish.restaurant_id != dish.restaurant_id:
        raise OrderError(
            f"Your cart has food from {items[0].dish.restaurant.name}. "
            "Clear the cart before ordering from another restaurant."
        )

    existing = session.get(CartItem, (profile.user_id, dish_id))
    if existing:
        check_quantity(existing.quantity + quantity)
        existing.quantity += quantity
    else:
        session.add(CartItem(user_id=profile.user_id, dish_id=dish_id, quantity=quantity))
    drop_unused_previews(session, profile.user_id)
    session.commit()
    return view_cart(session, profile)


def set_quantity(session: Session, profile: Profile, dish_id: str, quantity: int) -> CartView:
    """Change a quantity; 0 removes the dish."""
    item = session.get(CartItem, (profile.user_id, dish_id))
    if item is None:
        raise NotFound(f"{dish_id} is not in your cart")
    if quantity == 0:
        session.delete(item)
    else:
        check_quantity(quantity)
        item.quantity = quantity
    drop_unused_previews(session, profile.user_id)
    session.commit()
    return view_cart(session, profile)


def clear_cart(session: Session, profile: Profile) -> CartView:
    session.execute(delete(CartItem).where(CartItem.user_id == profile.user_id))
    drop_unused_previews(session, profile.user_id)
    session.commit()
    return view_cart(session, profile)
