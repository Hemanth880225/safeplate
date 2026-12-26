"""The name and photo a user chooses to show."""

from base64 import b64encode

from test_auth import client, engine, signup  # noqa: F401 (client and engine are fixtures)

JPEG = "data:image/jpeg;base64," + b64encode(b"\xff\xd8\xff" + b"0" * 20).decode()


def bearer(response):
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_name_from_signup_and_photo_belong_to_one_user(client):
    asha = bearer(signup(client, name="  Asha   Rao "))
    ravi = bearer(signup(client, email="ravi@example.com"))
    assert client.get("/api/me", headers=asha).json() == {"name": "Asha Rao", "image": None}

    client.put("/api/me", json={"name": "Asha", "image": JPEG}, headers=asha)
    assert client.get("/api/me", headers=asha).json() == {"name": "Asha", "image": JPEG}
    assert client.get("/api/me", headers=ravi).json() == {"name": "", "image": None}


def test_only_small_jpegs_are_accepted(client):
    headers = bearer(signup(client))
    page = "data:image/jpeg;base64," + b64encode(b"<script>alert(1)</script>").decode()
    for bad in ["https://example.com/a.jpg", page, JPEG + "A" * 90_000]:
        assert client.put("/api/me", json={"image": bad}, headers=headers).status_code == 422
    assert client.get("/api/me").status_code == 401
