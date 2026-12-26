"""The database tables."""

from datetime import datetime, time, timezone

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


# ---------- people ----------

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str | None]  # empty for test users made by /api/eval/token
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    profile: Mapped["Profile"] = relationship(back_populates="user", cascade="all, delete-orphan")


class RecoveryCode(Base):
    """For "forgot password". Its own table, so an existing database just gains it."""

    __tablename__ = "recovery_codes"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    code_hash: Mapped[str]


class TokenVersion(Base):
    """Raised on a password reset, which ends every login made before it."""

    __tablename__ = "token_versions"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    version: Mapped[int]


class Identity(Base):
    """The name and photo a user chose to show. Its own table, so an existing database just gains it.

    The photo is a small JPEG kept here because free hosting loses files on restart.
    """

    __tablename__ = "identities"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    name: Mapped[str] = mapped_column(String(60), default="")
    image: Mapped[str | None]  # "data:image/jpeg;base64,..."


class Profile(Base):
    __tablename__ = "profiles"
    __table_args__ = (
        CheckConstraint("diet IN ('veg', 'jain', 'eggetarian', 'nonveg')", name="valid_diet"),
    )

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    diet: Mapped[str]
    allergens: Mapped[list[str]] = mapped_column(JSON, default=list)
    city: Mapped[str]
    address: Mapped[str] = mapped_column(default="")
    lat: Mapped[float]
    lng: Mapped[float]
    budget: Mapped[int | None]  # rupees

    user: Mapped[User] = relationship(back_populates="profile")


# ---------- catalogue (filled from the dataset) ----------

class Restaurant(Base):
    __tablename__ = "restaurants"

    id: Mapped[str] = mapped_column(String(8), primary_key=True)  # R001
    name: Mapped[str]
    city: Mapped[str] = mapped_column(index=True)
    cuisine: Mapped[str] = mapped_column(index=True)
    description: Mapped[str]  # untrusted text: some contain prompt injections
    lat: Mapped[float]
    lng: Mapped[float]
    rating: Mapped[float]
    opens_at: Mapped[time]  # Indian time
    closes_at: Mapped[time]  # can be earlier than opens_at (past midnight)
    is_open: Mapped[bool]
    price_band: Mapped[int]

    dishes: Mapped[list["Dish"]] = relationship(back_populates="restaurant")


class Dish(Base):
    __tablename__ = "dishes"

    id: Mapped[str] = mapped_column(String(8), primary_key=True)  # D0001
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"), index=True)
    name: Mapped[str]
    veg_type: Mapped[str]  # veg, egg or nonveg
    jain_friendly: Mapped[bool]
    spice_level: Mapped[int]
    allergens: Mapped[list[str]] = mapped_column(JSON)
    price: Mapped[int]  # whole rupees, so no rounding errors
    prep_minutes: Mapped[int]
    rating: Mapped[float]

    restaurant: Mapped[Restaurant] = relationship(back_populates="dishes")


# ---------- cart ----------
# One cart per user. All its dishes come from one restaurant.

class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (CheckConstraint("quantity > 0", name="positive_quantity"),)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    dish_id: Mapped[str] = mapped_column(ForeignKey("dishes.id"), primary_key=True)
    quantity: Mapped[int]

    dish: Mapped[Dish] = relationship()


# ---------- ordering ----------

class Confirmation(Base):
    """Made by preview_order. place_order will not work without a valid one."""

    __tablename__ = "confirmations"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    cart_hash: Mapped[str]  # fingerprint of the previewed cart
    total: Mapped[int]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (UniqueConstraint("confirmation_id", name="one_order_per_confirmation"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"))
    confirmation_id: Mapped[str] = mapped_column(ForeignKey("confirmations.id"))
    status: Mapped[str] = mapped_column(default="PLACED")
    total: Mapped[int]
    address: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    items: Mapped[list["OrderItem"]] = relationship(cascade="all, delete-orphan")


class OrderItem(Base):
    """A copy of name and price at order time, so old orders never change."""

    __tablename__ = "order_items"

    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), primary_key=True)
    dish_id: Mapped[str] = mapped_column(ForeignKey("dishes.id"), primary_key=True)
    name: Mapped[str]
    unit_price: Mapped[int]
    quantity: Mapped[int]
