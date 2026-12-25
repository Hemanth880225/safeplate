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


def seed(session: Session) -> None:
    # Load existing rows once, so merge() does not query the database row by row.
    # The lists must stay in variables, or SQLAlchemy forgets the loaded rows.
    old_restaurants = session.scalars(select(Restaurant)).all()
    old_dishes = session.scalars(select(Dish)).all()

    for row in read_json("restaurants.json"):
        session.merge(to_restaurant(row))
    session.flush()  # restaurants must exist before their dishes

    for row in read_json("dishes.json"):
        session.merge(Dish(**row))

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
