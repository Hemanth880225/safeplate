from datetime import time

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import Base, make_engine
from app.models import CartItem, Confirmation, Dish, Order, Restaurant, User, utc_now
from app.seed import seed


@pytest.fixture
def session(tmp_path):
    # Every test gets its own empty SQLite database, never the real one.
    engine = make_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        seed(session)
        yield session
    engine.dispose()


def count(session, model):
    return session.scalar(select(func.count()).select_from(model))


def test_seeding_twice_does_not_duplicate(session):
    seed(session)
    assert count(session, Restaurant) == 120
    assert count(session, Dish) == 3000


def test_late_night_hours_are_kept(session):
    late = session.scalars(select(Restaurant).where(Restaurant.opens_at == time(18, 0))).all()
    assert len(late) == 12
    assert all(r.closes_at == time(2, 0) for r in late)


def test_cart_rejects_unknown_dish(session):
    session.add(User(id=1, email="a@example.test"))
    session.flush()
    session.add(CartItem(user_id=1, dish_id="D9999", quantity=1))
    with pytest.raises(IntegrityError):
        session.flush()


def test_one_confirmation_cannot_make_two_orders(session):
    session.add(User(id=1, email="a@example.test"))
    session.flush()
    session.add(Confirmation(id="c1", user_id=1, cart_hash="x", total=100, expires_at=utc_now()))
    session.flush()
    order = dict(user_id=1, restaurant_id="R001", confirmation_id="c1", total=100, address="x")
    session.add(Order(**order))
    session.flush()
    session.add(Order(**order))
    with pytest.raises(IntegrityError):
        session.flush()
