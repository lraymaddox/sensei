"""The browser must not keep running an old script after the app is rebuilt."""
from fastapi.testclient import TestClient

from app import main


def test_page_and_static_files_tell_the_browser_to_check_for_a_newer_copy():
    client = TestClient(main.app)  # no lifespan, so no database is needed
    for path in ("/", "/static/app.js", "/static/style.css"):
        r = client.get(path)
        assert r.status_code == 200, path
        assert r.headers.get("cache-control") == "no-cache", path
    # An unchanged file is still answered cheaply.
    etag = client.get("/static/app.js").headers["etag"]
    assert client.get("/static/app.js", headers={"If-None-Match": etag}).status_code == 304
