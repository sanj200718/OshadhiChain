import pytest
from fastapi.testclient import TestClient

import gee
import main

client = TestClient(main.app)
SITE = {"location": "Vellore", "latitude": 12.9165, "longitude": 79.1325, "soil_ph": 6.2,
        "season_rainfall_mm": 600, "season_temp_c": 28, "soil_texture": "sandy loam"}


@pytest.fixture(autouse=True)
def reset(monkeypatch):
    main._hits.clear()
    monkeypatch.setattr(main, "init_earth_engine", lambda: None)  # no real Earth Engine in tests


def test_analyze():
    body = client.post("/api/analyze", json=SITE).json()
    assert (body["prototype_score"], body["category"]) == (87.8, "High")
    assert body["context"]["drainage"]["level"] == "Lower"


def test_optional_inputs_can_be_left_out():
    body = client.post("/api/analyze", json={k: v for k, v in SITE.items() if k != "soil_texture"}).json()
    assert body["prototype_score"] == 83.7
    assert body["parameter_scores"]["soil_texture"] is None


@pytest.mark.parametrize("change", [{"soil_ph": 20}, {"soil_texture": "marshmallow"}, {"sowing_month": 13}, {"location": ""}])
def test_rejects_bad_input(change):
    assert client.post("/api/analyze", json={**SITE, **change}).status_code == 422


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_unexpected_errors_are_not_leaked(monkeypatch):
    def boom(*args):
        raise RuntimeError("secret-detail")
    monkeypatch.setattr(gee, "soil", boom)
    response = client.get("/api/soil?latitude=1&longitude=2")
    assert response.status_code == 502 and "secret" not in response.text


def test_no_data_is_a_404_with_the_reason(monkeypatch):
    def nothing(*args):
        raise gee.LookupFailed("No soil estimate here.")
    monkeypatch.setattr(gee, "soil", nothing)
    response = client.get("/api/soil?latitude=1&longitude=2")
    assert response.status_code == 404 and response.json()["detail"] == "No soil estimate here."


def test_plot_is_parsed_and_passed_on(monkeypatch):
    seen = {}
    monkeypatch.setattr(gee, "terrain", lambda lat, lng, plot: seen.update(plot=plot) or {"ok": True})
    response = client.get("/api/terrain?latitude=12&longitude=79&plot=79.0,12.0;79.0009,12.0;79.0009,12.0009;79.0,12.0009")
    assert response.status_code == 200 and len(seen["plot"]) == 4


def test_oversized_plot_is_rejected():
    response = client.get("/api/ndvi?latitude=12&longitude=79&plot=79,12;80,12;80,13;79,13")
    assert response.status_code == 422 and "limit" in response.json()["detail"]


def test_climate_passes_the_sowing_month(monkeypatch):
    monkeypatch.setattr(gee, "climate", lambda lat, lng, month: {"month": month})
    assert client.get("/api/climate?latitude=1&longitude=2&sowing_month=10").json() == {"month": 10}
    assert client.get("/api/climate?latitude=1&longitude=2&sowing_month=13").status_code == 422


def test_rate_limit(monkeypatch):
    monkeypatch.setattr(main, "RATE_LIMIT_PER_IP", 1)
    monkeypatch.setattr(gee, "ndvi", lambda *a: {})
    client.get("/api/ndvi?latitude=1&longitude=2")
    assert client.get("/api/ndvi?latitude=1&longitude=2").status_code == 429
