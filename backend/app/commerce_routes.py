"""REST addresses for food, cart and orders. Each one only calls a service."""

import asyncio
import json
from types import SimpleNamespace
from typing import Annotated

from fastapi import APIRouter, Query
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from .deps import CurrentUser, SessionDep
from .services import cart, catalog, history, orders
from .services.views import CartView, MenuView, OrderView, PreviewView, RestaurantView, Spice, UsualView

router = APIRouter(prefix="/api")
POLL_SECONDS = 3  # how often a live order is checked


class AddItem(BaseModel):
    dish_id: str = Field(examples=["D0001"])
    quantity: int = Field(default=1, examples=[1])


class Quantity(BaseModel):
    quantity: int = Field(ge=0, examples=[2])


class PlaceOrder(BaseModel):
    confirmation_id: str = Field(examples=["paste-from-preview"])
    confirm_high_value: bool = False


@router.get("/restaurants", tags=["food"])
def search(
    user: CurrentUser,
    session: SessionDep,
    query: str | None = None,
    cuisine: str | None = None,
    veg_only: bool = False,
    max_price: int | None = None,
    spice: Annotated[list[Spice] | None, Query(description="Pick one or more")] = None,
    min_rating: float | None = None,
    max_eta: int | None = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
) -> list[RestaurantView]:
    return catalog.search_restaurants(
        session, user.profile, query=query, cuisine=cuisine, veg_only=veg_only,
        max_price=max_price, spice=spice,
        min_rating=min_rating, max_eta=max_eta, limit=limit,
    )


@router.get("/restaurant-dishes", tags=["food"])
def restaurant_dishes(user: CurrentUser, session: SessionDep) -> dict[str, list[str]]:
    return catalog.safe_dish_names(session, user.profile)


@router.get("/restaurants/{restaurant_id}/menu", tags=["food"])
def menu(restaurant_id: str, user: CurrentUser, session: SessionDep) -> MenuView:
    return catalog.get_menu(session, user.profile, restaurant_id)


@router.get("/cart", tags=["cart"])
def read_cart(user: CurrentUser, session: SessionDep) -> CartView:
    return cart.view_cart(session, user.profile)


@router.post("/cart/items", tags=["cart"])
def add_item(body: AddItem, user: CurrentUser, session: SessionDep) -> CartView:
    return cart.add_to_cart(session, user.profile, body.dish_id, body.quantity)


@router.put("/cart/items/{dish_id}", tags=["cart"])
def change_item(dish_id: str, body: Quantity, user: CurrentUser, session: SessionDep) -> CartView:
    return cart.set_quantity(session, user.profile, dish_id, body.quantity)


@router.delete("/cart", tags=["cart"])
def empty_cart(user: CurrentUser, session: SessionDep) -> CartView:
    return cart.clear_cart(session, user.profile)


@router.post("/orders/preview", tags=["orders"])
def preview(user: CurrentUser, session: SessionDep) -> PreviewView:
    return orders.preview_order(session, user.profile)


@router.post("/orders", status_code=201, tags=["orders"])
def place(body: PlaceOrder, user: CurrentUser, session: SessionDep) -> OrderView:
    return orders.place_order(session, user.profile, body.confirmation_id, body.confirm_high_value)


@router.get("/orders", tags=["orders"])
def order_history(user: CurrentUser, session: SessionDep) -> list[OrderView]:
    return orders.list_orders(session, user.profile)


@router.get("/orders/usual", tags=["orders"])  # must come before /orders/{order_id}
def usual(user: CurrentUser, session: SessionDep) -> UsualView | None:
    return history.usual_order(session, user.profile)


@router.get("/orders/{order_id}/events", tags=["orders"])
def live(order_id: int, user: CurrentUser, session: SessionDep) -> StreamingResponse:
    """Server-Sent Events: one now, then one each time the status changes, until it ends."""
    owner = SimpleNamespace(user_id=user.id)  # all that tracking needs to check ownership
    first = orders.track_order(session, owner, order_id)  # a wrong id fails here, with 404

    def check():
        try:
            return orders.track_order(session, owner, order_id)
        finally:
            session.close()  # do not hold a database connection while waiting

    async def stream():
        order, sent = first, None
        while True:
            if order.status != sent:
                sent = order.status
                data = {"order_id": order.order_id, "status": sent, "restaurant_name": order.restaurant_name}
                yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
            if sent in ("DELIVERED", "CANCELLED"):
                return
            await asyncio.sleep(POLL_SECONDS)
            order = await run_in_threadpool(check)

    return StreamingResponse(stream(), media_type="text/event-stream")


@router.get("/orders/{order_id}", tags=["orders"])
def track(order_id: int, user: CurrentUser, session: SessionDep) -> OrderView:
    return orders.track_order(session, user.profile, order_id)


@router.post("/orders/{order_id}/cancel", tags=["orders"])
def cancel(order_id: int, user: CurrentUser, session: SessionDep) -> OrderView:
    return orders.cancel_order(session, user.profile, order_id)
