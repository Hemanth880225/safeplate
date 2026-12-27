"""Rate limits, logins ended by a password reset, and browser security headers."""

from test_auth import auth, client, engine, signup  # noqa: F401 (client and engine are fixtures)


def test_password_guessing_is_slowed(client):
    signup(client)
    wrong = {"email": "asha@example.com", "password": "not-the-password"}
    statuses = [client.post("/api/auth/login", json=wrong).status_code for _ in range(12)]
    assert statuses[:10] == [401] * 10 and statuses[10:] == [429, 429]


def test_a_password_reset_ends_older_logins(client):
    account = signup(client)
    old = auth(account)
    body = {"email": "asha@example.com", "password": "brand-new-password",
            "recovery_code": account.json()["recovery_code"]}
    new = auth(client.post("/api/auth/reset", json=body))
    assert client.get("/api/profile", headers=old).status_code == 401
    assert client.get("/api/profile", headers=new).status_code == 200
    login = client.post("/api/auth/login", json={"email": body["email"], "password": body["password"]})
    assert client.get("/api/profile", headers=auth(login)).status_code == 200


def test_health_answers_get_and_head(client):
    """Uptime monitors such as UptimeRobot check with HEAD."""
    get = client.get("/api/health")
    assert get.status_code == 200 and get.json() == {"status": "ok"}
    assert client.head("/api/health").status_code == 200


def test_security_headers_are_sent(client):
    headers = client.get("/api/health").headers
    assert headers["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in headers["content-security-policy"]
