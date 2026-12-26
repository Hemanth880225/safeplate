"""The web page addresses. Skipped until the frontend has been built."""

import pytest
from fastapi.testclient import TestClient

from app.main import WEB, app

pytestmark = pytest.mark.skipif(not WEB.is_dir(), reason="run npm run build first")
BROWSER = {"Accept": "text/html"}


def test_page_addresses_open_the_app():
    api = TestClient(app)
    assert api.get("/login", headers=BROWSER).status_code == 200
    missing = api.get("/no-such-page", headers=BROWSER)
    assert missing.status_code == 404 and '<div id="root">' in missing.text
    assert api.get("/api/no-such-thing", headers=BROWSER).json() == {"detail": "Not Found"}
