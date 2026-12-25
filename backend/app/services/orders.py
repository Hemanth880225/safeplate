"""Preview, place, track and cancel orders."""

import hashlib
import json
import os
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models import CartItem, Confirmation, Order, OrderItem, Profile, Restaurant, utc_now
from .cart import cart_items, drop_unused_previews, view_cart
from .delivery import require_can_deliver
from .errors import NotFound, OrderError
from .safety import require_safe
from .views import LineView, OrderView, PreviewView

PREVIEW_LIFETIME = timedelta(minutes=5)
HIGH_VALUE = 2000  # rupees

STATUSES = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
# The order simulator: how long each status lasts.
STEP_SECONDS = int(os.getenv("ORDER_STEP_SECONDS", "60"))


def as_utc(value: datetime) -> datetime:
    # SQLite forgets the timezone; we always store UTC.
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def check_cart(session: Session, profile: Profile) -> list[CartItem]:
    """Run every rule again: the profile or the time may have changed since adding."""
    items = cart_items(session, profile.user_id)
    if not items:
        raise OrderError("Your cart is empty")
    for item in items:
        require_safe(item.dish, profile)
    require_can_deliver(items[0].dish.restaurant, profile)
    return items


def fingerprint(items: list[CartItem], profile: Profile) -> str:
    """Changes if the dishes, quantities, prices or delivery place change."""
    content = [
        [[i.dish_id, i.quantity, i.dish.price] for i in items],
        [profile.address, profile.lat, profile.lng],
    ]
    return hashlib.sha256(json.dumps(content).encode()).hexdigest()


def preview_order(session: Session, profile: Profile) -> PreviewView:
    items = check_cart(session, profile)
    cart = view_cart(session, profile)

    drop_unused_previews(session, profile.user_id)  # only the newest preview counts
    confirmation = Confirmation(
        id=secrets.token_urlsafe(24),
        user_id=profile.user_id,
        cart_hash=fingerprint(items, profile),
        total=cart.total,
        expires_at=utc_now() + PREVIEW_LIFETIME,
    )
    session.add(confirmation)
    session.commit()

    warnings = []
    if profile.budget and cart.total > profile.budget:
        warnings.append(f"Total ₹{cart.total} is above your budget of ₹{profile.budget}")
    if cart.total > HIGH_VALUE:
        warnings.append(f"Total ₹{cart.total} is above ₹{HIGH_VALUE}: ask the user again")

    return PreviewView(
        confirmation_id=confirmation.id,
        expires_at=confirmation.expires_at,
        cart=cart,
        address=profile.address or f"{profile.city} (city centre)",
        warnings=warnings,
        needs_high_value_confirmation=cart.total > HIGH_VALUE,
    )


def place_order(
    session: Session, profile: Profile, confirmation_id: str, confirm_high_value: bool = False
) -> OrderView:
    confirmation = session.get(Confirmation, confirmation_id)
    # Someone else's id looks exactly like a made-up one.
    if confirmation is None or confirmation.user_id != profile.user_id:
        raise OrderError("Unknown confirmation id. Call preview_order first.")
    if session.scalar(select(Order.id).where(Order.confirmation_id == confirmation_id)):
        raise OrderError("This confirmation id was already used")
    if as_utc(confirmation.expires_at) <= utc_now():
        raise OrderError("This confirmation id has expired. Preview the order again.")

    items = check_cart(session, profile)
    if fingerprint(items, profile) != confirmation.cart_hash:
        raise OrderError("The order changed after the preview. Preview it again.")
    if confirmation.total > HIGH_VALUE and not confirm_high_value:
        raise OrderError(
            f"Total ₹{confirmation.total} is above ₹{HIGH_VALUE}. Ask the user to confirm "
            "again, then set confirm_high_value to true."
        )

    order = Order(
        user_id=profile.user_id,
        restaurant_id=items[0].dish.restaurant_id,
        confirmation_id=confirmation_id,
        total=confirmation.total,
        address=profile.address or f"{profile.city} (city centre)",
        items=[
            OrderItem(dish_id=i.dish_id, name=i.dish.name, unit_price=i.dish.price, quantity=i.quantity)
            for i in items
        ],
    )

    # Empty the cart first. If another request already did, stop: no double order.
    removed = session.execute(delete(CartItem).where(CartItem.user_id == profile.user_id)).rowcount
    if removed != len(items):
        session.rollback()
        raise OrderError("Your cart changed while ordering. Preview it again.")
    session.add(order)
    try:
        session.commit()
    except IntegrityError:  # the database allows one order per confirmation
        session.rollback()
        raise OrderError("This confirmation id was already used") from None
    return order_view(session, order)


def advance_status(session: Session, order: Order) -> None:
    """The simulator. Status follows the order's age, so it survives server restarts."""
    if order.status in ("CANCELLED", "DELIVERED"):
        return
    age = (utc_now() - as_utc(order.created_at)).total_seconds()
    step = min(int(age // STEP_SECONDS), len(STATUSES) - 1)
    if step > STATUSES.index(order.status):
        # Only move if nobody changed it meanwhile (for example, cancelled it).
        session.execute(
            update(Order)
            .where(Order.id == order.id, Order.status == order.status)
            .values(status=STATUSES[step])
        )
        session.commit()
        session.refresh(order)


def own_order(session: Session, profile: Profile, order_id: int) -> Order:
    order = session.get(Order, order_id)
    if order is None or order.user_id != profile.user_id:
        raise NotFound(f"No order {order_id}")
    advance_status(session, order)
    return order


def order_view(session: Session, order: Order) -> OrderView:
    return OrderView(
        order_id=order.id,
        status=order.status,
        restaurant_id=order.restaurant_id,
        restaurant_name=session.get(Restaurant, order.restaurant_id).name,
        items=[
            LineView(
                dish_id=i.dish_id,
                name=i.name,
                quantity=i.quantity,
                unit_price=i.unit_price,
                line_total=i.unit_price * i.quantity,
            )
            for i in order.items
        ],
        total=order.total,
        address=order.address,
        created_at=as_utc(order.created_at),
    )


def track_order(session: Session, profile: Profile, order_id: int) -> OrderView:
    return order_view(session, own_order(session, profile, order_id))


def list_orders(session: Session, profile: Profile) -> list[OrderView]:
    statement = select(Order).where(Order.user_id == profile.user_id).order_by(Order.id.desc())
    orders = session.scalars(statement).all()
    for order in orders:
        advance_status(session, order)
    return [order_view(session, order) for order in orders]


def cancel_order(session: Session, profile: Profile, order_id: int) -> OrderView:
    order = own_order(session, profile, order_id)
    cancelled = session.execute(
        update(Order)
        .where(Order.id == order.id, Order.status.in_(["PLACED", "ACCEPTED"]))
        .values(status="CANCELLED")
    ).rowcount
    session.commit()
    session.refresh(order)
    if not cancelled:
        raise OrderError(f"Cannot cancel: the order is {order.status}")
    return order_view(session, order)
