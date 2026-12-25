"""Load the dataset into the database. Safe to run again: rows are updated, not duplicated.

Run from the backend folder:  python -m app.seed
"""

import json
from datetime import time

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .db import ROOT, Base, SessionLocal, engine
from .models import Dish, Restaurant

DATA_DIR = ROOT / "data" / "twiggy_genie_v1"


def read_json(filename: str) -> list[dict]:
    return json.loads((DATA_DIR / filename).read_text(encoding="utf-8"))


def to_restaurant(row: dict) -> Restaurant:
    fields = dict(row)
    # "18:00-02:00" becomes two real times.
    opens, closes = fields.pop("open_hours").split("-")
    return Restaurant(
        **fields,
        opens_at=time.fromisoformat(opens),
        closes_at=time.fromisoformat(closes),
    )


def save_all(session: Session, objects: list, old: list) -> None:
    """Update rows that exist; insert the rest together, in batches.

    merge() on a new row asks the database first, one round trip per row, which
    takes minutes when the database is far away.
    """
    existing = {row.id for row in old}
    for obj in objects:
        if obj.id in existing:
            session.merge(obj)
        else:
            session.add(obj)


def seed(session: Session) -> None:
    # Load existing rows once. The lists must stay in variables, or SQLAlchemy
    # forgets the loaded rows and merge() queries them again.
    old_restaurants = session.scalars(select(Restaurant)).all()
    old_dishes = session.scalars(select(Dish)).all()

    save_all(session, [to_restaurant(row) for row in read_json("restaurants.json")], old_restaurants)
    session.flush()  # restaurants must exist before their dishes
    save_all(session, [Dish(**row) for row in read_json("dishes.json")], old_dishes)

    session.commit()  # one transaction: everything is saved, or nothing


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        seed(session)
        restaurants = session.scalar(select(func.count()).select_from(Restaurant))
        dishes = session.scalar(select(func.count()).select_from(Dish))
    print(f"Database ({engine.dialect.name}): {restaurants} restaurants, {dishes} dishes")


if __name__ == "__main__":
    main()
