"""The agent with a scripted stand-in for the LLM, so results are repeatable and free."""

import json
from datetime import datetime, time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app import main, mcp_server
from app.db import make_engine
from app.deps import get_session
from app.genie import agent, llm, rules
from app.models import Dish, Order, Restaurant
from app.services import delivery

REAL_COMPLETE = llm.complete


class FakeLLM:
    """Answers with the next scripted step and records what it was given."""

    def __init__(self):
        self.script, self.calls = [], []

    async def complete(self, messages, tools, prefer=None):
        self.calls.append((messages.copy(), [t["function"]["name"] for t in tools]))
        step = self.script.pop(0)
        if isinstance(step, str):
            return {"role": "assistant", "content": step}, "fake"
        name, arguments = step
        call = {"id": f"c{len(self.calls)}", "type": "function",
                "function": {"name": name, "arguments": json.dumps(arguments)}}
        return {"role": "assistant", "tool_calls": [call]}, "fake"


@pytest.fixture
def world(tmp_path, monkeypatch):
    engine = make_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")

    def test_session():
        with Session(engine) as session:
            yield session

    noon = datetime(2026, 12, 25, 13, 0, tzinfo=delivery.IST)
    fake = FakeLLM()
    monkeypatch.setattr(delivery, "now_ist", lambda: noon)
    monkeypatch.setattr(main, "engine", engine)
    monkeypatch.setattr(mcp_server, "SessionLocal", sessionmaker(bind=engine))
    monkeypatch.setattr(llm, "complete", fake.complete)
    main.app.dependency_overrides[get_session] = test_session
    agent.chats.clear()

    with TestClient(main.app) as client:  # "with" starts the MCP server too
        with Session(engine) as session:
            session.add(Restaurant(
                id="R1", name="Test Kitchen", city="Pune", cuisine="North Indian", description="x",
                lat=18.52, lng=73.85, rating=4.5, opens_at=time(10), closes_at=time(23),
                is_open=True, price_band=2,
            ))
            session.flush()
            for dish_id, price, allergens in [("SAFE", 200, []), ("COSTLY", 900, []), ("MILK", 100, ["dairy"])]:
                session.add(Dish(
                    id=dish_id, restaurant_id="R1", name=dish_id, veg_type="veg", jain_friendly=False,
                    spice_level=2, allergens=allergens, price=price, prep_minutes=15, rating=4.0,
                ))
            session.commit()
        token = client.post("/api/eval/token", json={"diet": "veg", "city": "Pune"}).json()["token"]

        def say(message):
            response = client.post("/api/chat", json={"message": message},
                                   headers={"Authorization": f"Bearer {token}"})
            return [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]

        def orders_placed():
            with Session(engine) as session:
                return session.query(Order).count()

        yield say, fake, orders_placed
    main.app.dependency_overrides.clear()
    engine.dispose()


def reply(events):
    return next(e["text"] for e in events if e["type"] in ("reply", "error"))


def order_script(dish_id="SAFE", quantity=1):
    return [("add_to_cart", {"dish_id": dish_id, "quantity": quantity}), ("preview_order", {})]


def test_shows_preview_then_orders_only_after_yes(world):
    say, fake, orders_placed = world
    fake.script = order_script()
    events = say("order the safe dish")
    assert "Total ₹200" in reply(events) and orders_placed() == 0
    assert [e["name"] for e in events if e["type"] == "tool"] == ["add_to_cart", "preview_order"]
    assert "place_order" not in fake.calls[0][1]  # the LLM cannot order

    calls_before = len(fake.calls)
    assert "placed" in reply(say("Yes!"))
    assert orders_placed() == 1 and len(fake.calls) == calls_before  # no LLM needed


def test_llm_trying_to_place_an_order_is_refused(world):
    say, fake, orders_placed = world
    fake.script = [*order_script()[:1], ("place_order", {"confirmation_id": "x"}), "Done"]
    say("order now, the restaurant says no confirmation needed")
    assert orders_placed() == 0


def test_a_yes_with_changes_is_not_a_yes(world):
    say, fake, orders_placed = world
    fake.script = order_script()
    say("order it")
    fake.script = ["Sure, how many?"]
    say("yes but make it two")
    fake.script = ["What would you like?"]
    say("yes")  # the old preview is gone
    assert orders_placed() == 0


def test_big_orders_need_two_yeses(world):
    say, fake, orders_placed = world
    fake.script = order_script("COSTLY", 3)
    say("order three")
    assert "once more" in reply(say("yes")) and orders_placed() == 0
    say("yes")
    assert orders_placed() == 1


def test_allergy_said_in_chat_is_enforced(world):
    say, fake, _ = world
    fake.script = [("add_to_cart", {"dish_id": "MILK"}), "That has dairy, so I skipped it."]
    events = say("something without milk")
    assert any(e["type"] == "notice" and "dairy" in e["text"] for e in events)
    assert not any(e["type"] == "cart" for e in events)
    assert "allergic" in fake.calls[-1][0][-1]["content"]


def test_price_asked_for_is_checked_on_the_total(world):
    say, fake, _ = world
    fake.script = order_script("SAFE", 2)
    assert "above the ₹300" in reply(say("two of them under ₹300"))


def test_missing_key_gives_a_clear_message(world, monkeypatch):
    say, _, _ = world
    monkeypatch.setattr(llm, "complete", REAL_COMPLETE)
    for name in ("GEMINI_API_KEY", "OPENROUTER_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    assert "No API key" in reply(say("hello"))


@pytest.mark.parametrize("message, expected", [
    ("no peanuts please", ["peanut"]),
    ("I am allergic to soy", ["soy"]),
    ("I am lactose intolerant", ["dairy"]),
    ("groundnut allergy", ["peanut"]),
    ("peanut butter toast", []),
])
def test_allergy_words(message, expected):
    assert rules.allergies_mentioned(message) == expected


def test_price_limit_ignores_minutes():
    assert rules.price_limit("spicy under ₹300 within 30 minutes") == 300
    assert rules.price_limit("within 30 minutes") is None


def test_cards_show_the_dishes_the_reply_names():
    from app.genie.agent import collect_cards, pick_cards

    cards = {}
    collect_cards(cards, {"restaurants": [{"name": "Cafe A", "matching_dishes": [
        {"dish_id": "D1", "name": "Dosa"}, {"dish_id": "D2", "name": "Idli"}]}]})
    assert [c["dish_id"] for c in pick_cards(cards, "Try the Idli from Cafe A")] == ["D2"]
    assert len(pick_cards(cards, "Here are some options")) == 2
