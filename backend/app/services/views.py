"""The shapes we send back. Restaurant descriptions are left out on purpose:
they are untrusted text, and some contain instructions aimed at the AI."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


Spice = Literal["low", "medium", "high", "extra"]


class DishView(BaseModel):
    dish_id: str
    name: str
    price: int
    veg_type: str
    jain_friendly: bool
    spice_level: int
    spice: Spice
    allergens: list[str]
    rating: float
    eta_minutes: int


class RestaurantView(BaseModel):
    restaurant_id: str
    name: str
    cuisine: str
    rating: float
    price_band: int
    eta_minutes: int
    matching_dishes: list[DishView]


class MenuView(BaseModel):
    restaurant_id: str
    name: str
    cuisine: str
    rating: float
    opens_at: str  # "10:00"
    closes_at: str
    is_open: bool
    dishes: list[DishView]
    hidden_unsafe_dishes: int


class LineView(BaseModel):
    dish_id: str
    name: str
    quantity: int
    unit_price: int
    line_total: int


class CartView(BaseModel):
    restaurant_id: str | None
    restaurant_name: str | None
    items: list[LineView]
    total: int
    eta_minutes: int | None


class PreviewView(BaseModel):
    confirmation_id: str
    expires_at: datetime
    cart: CartView
    address: str
    warnings: list[str]
    needs_high_value_confirmation: bool


class OrderView(BaseModel):
    order_id: int
    status: str
    restaurant_id: str
    restaurant_name: str
    items: list[LineView]
    total: int
    address: str
    created_at: datetime


class UsualView(BaseModel):
    restaurant_id: str
    restaurant_name: str
    items: list[LineView]
    total: int  # at today's prices
    times_ordered: int
    is_open: bool
