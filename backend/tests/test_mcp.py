"""The MCP server, tested over real HTTP with the official MCP client."""

import asyncio
import socket
import threading
import time
from datetime import datetime

import httpx
import httpx2
import pytest
import uvicorn
from mcp.client import Client
from mcp.client.streamable_http import streamable_http_client
from sqlalchemy.orm import Session, sessionmaker

from app import main, mcp_server
from app.db import make_engine
from app.deps import get_session
from app.models import Dish, Restaurant
from app.services import delivery

PROFILE = {"diet": "veg", "allergens": ["peanut"], "city": "Pune"}
CONTRACT = {
    "search_restaurants", "get_menu", "add_to_cart", "view_cart",
    "preview_order", "place_order", "track_order", "cancel_order",
}


@pytest.fixture(scope="module")
def base_url(tmp_path_factory):
    engine = make_engine(f"sqlite:///{(tmp_path_factory.mktemp('mcp') / 'test.db').as_posix()}")

    def test_session():
        with Session(engine) as session:
            yield session

    noon = datetime(2026, 12, 25, 13, 0, tzinfo=delivery.IST)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(delivery, "now_ist", lambda: noon)
        patch.setattr(main, "engine", engine)
        patch.setattr(mcp_server, "SessionLocal", sessionmaker(bind=engine))
        main.app.dependency_overrides[get_session] = test_session

        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(main.app, port=port, log_level="warning"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        for _ in range(200):
            if server.started:
                break
            time.sleep(0.05)

        with Session(engine) as session:
            session.add(Restaurant(
                id="R1", name="Test Kitchen", city="Pune", cuisine="North Indian", description="x",
                lat=18.52, lng=73.85, rating=4.5, opens_at=datetime(2000, 1, 1, 10).time(),
                closes_at=datetime(2000, 1, 1, 23).time(), is_open=True, price_band=2,
            ))
            session.flush()
            for dish_id, allergens in [("SAFE", []), ("PEANUT", ["peanut"])]:
                session.add(Dish(
                    id=dish_id, restaurant_id="R1", name=dish_id, veg_type="veg",
                    jain_friendly=False, spice_level=2, allergens=allergens, price=200,
                    prep_minutes=15, rating=4.0,
                ))
            session.commit()

        yield f"http://127.0.0.1:{port}"
        server.should_exit = True
        thread.join(timeout=10)
        main.app.dependency_overrides.clear()
    engine.dispose()


def new_token(base_url):
    return httpx.post(f"{base_url}/api/eval/token", json=PROFILE).json()["token"]


def run_as(base_url, token, work):
    """Connect the way a real assistant does, then run work(client)."""

    async def go():
        async with httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}) as http:
            async with Client(streamable_http_client(f"{base_url}/mcp", http_client=http)) as client:
                return await work(client)

    return asyncio.run(go())


def test_no_token_is_refused(base_url):
    assert httpx.post(f"{base_url}/mcp", json={}).status_code == 401
    fake = {"Authorization": "Bearer fake"}
    assert httpx.post(f"{base_url}/mcp", json={}, headers=fake).status_code == 401


def test_contract_tools_have_schemas(base_url):
    async def work(client):
        return (await client.list_tools()).tools

    tools = run_as(base_url, new_token(base_url), work)
    assert CONTRACT <= {t.name for t in tools}
    assert all(t.input_schema and t.output_schema for t in tools)
    # The caller's identity is never something the AI can fill in.
    assert not any("user_id" in t.input_schema.get("properties", {}) for t in tools)


def test_order_from_search_to_cancel(base_url):
    async def work(client):
        async def call(name, **arguments):
            result = await client.call_tool(name, arguments)
            text = result.content[0].text if result.content else ""
            return result.is_error, result.structured_content, text

        _, found, _ = await call("search_restaurants")
        assert [d["dish_id"] for d in found["restaurants"][0]["matching_dishes"]] == ["SAFE"]

        _, menu, _ = await call("get_menu", restaurant_id="R1")
        assert [d["dish_id"] for d in menu["dishes"]] == ["SAFE"]

        is_error, _, text = await call("add_to_cart", dish_id="PEANUT")
        assert is_error and "allergic" in text

        await call("add_to_cart", dish_id="SAFE")
        _, cart, _ = await call("update_cart_item", dish_id="SAFE", quantity=2)
        assert cart["total"] == 400
        _, viewed, _ = await call("view_cart")
        assert viewed["total"] == 400

        is_error, _, text = await call("place_order", confirmation_id="made-up")
        assert is_error and "preview_order" in text

        _, preview, _ = await call("preview_order")
        _, order, _ = await call("place_order", confirmation_id=preview["confirmation_id"])
        assert order["status"] == "PLACED" and order["total"] == 400

        _, tracked, _ = await call("track_order", order_id=order["order_id"])
        assert tracked["order_id"] == order["order_id"]
        _, cancelled, _ = await call("cancel_order", order_id=order["order_id"])
        assert cancelled["status"] == "CANCELLED"
        return order["order_id"]

    order_id = run_as(base_url, new_token(base_url), work)

    async def intruder(client):
        return await client.call_tool("track_order", {"order_id": order_id})

    assert run_as(base_url, new_token(base_url), intruder).is_error


def test_search_at_night_says_the_places_are_closed(base_url, monkeypatch):
    night = datetime(2026, 12, 25, 3, 0, tzinfo=delivery.IST)
    monkeypatch.setattr(delivery, "now_ist", lambda: night)

    async def work(client):
        return (await client.call_tool("search_restaurants", {})).structured_content

    found = run_as(base_url, new_token(base_url), work)
    assert found["restaurants"] == []
    assert "Test Kitchen (opens 10:00)" in found["note"]
