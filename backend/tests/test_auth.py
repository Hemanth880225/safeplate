import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db import Base, make_engine
from app.deps import get_session
from app.main import app
from app.models import User

PROFILE = {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}


@pytest.fixture
def engine(tmp_path):
    engine = make_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def client(engine):
    def test_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = test_session
    yield TestClient(app)
    app.dependency_overrides.clear()


def signup(client, email="asha@example.com", password="long-password", name="", **changes):
    body = {"name": name, "email": email, "password": password, "profile": {**PROFILE, **changes}}
    return client.post("/api/auth/signup", json=body)


def auth(response):
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_signup_then_login_reads_own_profile(client):
    assert signup(client).status_code == 201
    login = client.post("/api/auth/login", json={"email": "ASHA@example.com", "password": "long-password"})
    profile = client.get("/api/profile", headers=auth(login)).json()
    assert profile["email"] == "asha@example.com"
    assert profile["allergens"] == ["peanut"]


def test_password_is_stored_only_as_a_hash(client, engine):
    signup(client)
    with Session(engine) as session:
        assert session.query(User).one().password_hash != "long-password"


def test_bad_logins_look_the_same(client):
    signup(client)
    wrong = client.post("/api/auth/login", json={"email": "asha@example.com", "password": "nope-nope"})
    unknown = client.post("/api/auth/login", json={"email": "no@example.com", "password": "nope-nope"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_same_email_twice_is_refused(client):
    signup(client)
    assert signup(client).status_code == 409


def test_missing_or_fake_token_is_refused(client):
    assert client.get("/api/profile").status_code == 401
    assert client.get("/api/profile", headers={"Authorization": "Bearer fake"}).status_code == 401


def test_each_user_sees_only_their_own_profile(client):
    first = signup(client)
    second = signup(client, email="ravi@example.com", diet="nonveg", allergens=[])
    assert client.get("/api/profile", headers=auth(first)).json()["diet"] == "veg"
    assert client.get("/api/profile", headers=auth(second)).json()["diet"] == "nonveg"


def test_eval_token_makes_a_fresh_user_each_time(client, engine):
    one = client.post("/api/eval/token", json=PROFILE)
    two = client.post("/api/eval/token", json={**PROFILE, "diet": "eggetarian"})
    assert client.get("/api/profile", headers=auth(one)).json()["diet"] == "veg"
    assert client.get("/api/profile", headers=auth(two)).json()["diet"] == "eggetarian"
    with Session(engine) as session:
        assert session.query(User).count() == 2


def test_allergen_spellings_are_understood(client):
    token = client.post("/api/eval/token", json={**PROFILE, "allergens": ["Peanuts", "milk", "tree nuts"]})
    profile = client.get("/api/profile", headers=auth(token)).json()
    assert profile["allergens"] == ["dairy", "peanut", "tree_nut"]


def test_unknown_allergen_or_city_is_refused(client):
    assert client.post("/api/eval/token", json={**PROFILE, "allergens": ["sesame"]}).status_code == 422
    assert client.post("/api/eval/token", json={**PROFILE, "city": "Jaipur"}).status_code == 422


def test_recovery_code_resets_password_once(client):
    code = signup(client).json()["recovery_code"]
    body = {"email": "asha@example.com", "recovery_code": code.lower(), "password": "brand-new-password"}
    assert client.post("/api/auth/reset", json={**body, "recovery_code": "0000"}).status_code == 401
    assert client.post("/api/auth/reset", json={**body, "email": "no@example.com"}).status_code == 401
    assert client.post("/api/auth/reset", json=body).status_code == 200
    old = {"email": "asha@example.com", "password": "long-password"}
    assert client.post("/api/auth/login", json=old).status_code == 401
    assert client.post("/api/auth/login", json={**old, "password": "brand-new-password"}).status_code == 200
    assert client.post("/api/auth/reset", json=body).status_code == 401  # the code was used up
