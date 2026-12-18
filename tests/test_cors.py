from fastapi.testclient import TestClient

from chemstock.main import DESKTOP_ORIGINS, app

client = TestClient(app)

PREFLIGHT = {
    "Access-Control-Request-Method": "POST",
    "Access-Control-Request-Headers": "authorization, content-type",
}


def test_windows_app_origin_may_call_the_api() -> None:
    origin = "http://tauri.localhost"
    assert origin in DESKTOP_ORIGINS

    response = client.options("/auth/login", headers={"Origin": origin, **PREFLIGHT})

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
    allowed_headers = response.headers["access-control-allow-headers"].lower()
    assert "authorization" in allowed_headers


def test_simple_request_from_the_windows_app_gets_the_cors_header() -> None:
    response = client.get("/health", headers={"Origin": "http://tauri.localhost"})

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://tauri.localhost"


def test_other_websites_get_no_cors_permission() -> None:
    response = client.options(
        "/auth/login", headers={"Origin": "https://evil.example", **PREFLIGHT}
    )

    assert "access-control-allow-origin" not in response.headers


def test_cors_never_allows_cookies() -> None:
    response = client.get("/health", headers={"Origin": "http://tauri.localhost"})

    assert "access-control-allow-credentials" not in response.headers
