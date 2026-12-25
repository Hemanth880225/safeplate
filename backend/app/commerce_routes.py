"""REST addresses for food, cart and orders. Each one only calls a service."""

from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from .deps import CurrentUser, SessionDep
from .services import cart, catalog, orders
from .services.views import CartView, MenuView, OrderView, PreviewView, RestaurantView

router = APIRouter(prefix="/api")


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
    min_spice: Annotated[int | None, Query(ge=0, le=5)] = None,
    max_spice: Annotated[int | None, Query(ge=0, le=5)] = None,
    min_rating: float | None = None,
    max_eta: int | None = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
) -> list[RestaurantView]:
    return catalog.search_restaurants(
        session, user.profile, query=query, cuisine=cuisine, veg_only=veg_only,
        max_price=max_price, min_spice=min_spice, max_spice=max_spice,
        min_rating=min_rating, max_eta=max_eta, limit=limit,
    )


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
def history(user: CurrentUser, session: SessionDep) -> list[OrderView]:
    return orders.list_orders(session, user.profile)


@router.get("/orders/{order_id}", tags=["orders"])
def track(order_id: int, user: CurrentUser, session: SessionDep) -> OrderView:
    return orders.track_order(session, user.profile, order_id)


@router.post("/orders/{order_id}/cancel", tags=["orders"])
def cancel(order_id: int, user: CurrentUser, session: SessionDep) -> OrderView:
    return orders.cancel_order(session, user.profile, order_id)
