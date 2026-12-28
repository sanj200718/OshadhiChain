import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parents[1]))
import main  # noqa: E402

client = TestClient(main.app)
SITE = {"location": "Vellore", "latitude": 12.9165, "longitude": 79.1325, "soil_ph": 6.2,
        "annual_rainfall_mm": 1137.51, "avg_temp_c": 26.98,
        "soil_moisture_pct": 23.61, "ndvi": 0.2688}


@pytest.fixture(autouse=True)
def reset():
    main._hits.clear()


def test_vellore_reference_score():
    body = client.post("/api/analyze", json=SITE).json()
    assert (body["prototype_score"], body["category"]) == (70.5, "Moderate")


def test_context_inputs_are_optional():
    site = {k: v for k, v in SITE.items() if k not in ("soil_moisture_pct", "ndvi")}
    body = client.post("/api/analyze", json=site).json()
    assert body["prototype_score"] == 70.5
    assert body["parameter_scores"]["soil_moisture"] is None


def test_rejects_out_of_range_input():
    assert client.post("/api/analyze", json={**SITE, "soil_ph": 20}).status_code == 422


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_earth_engine_errors_are_not_leaked(monkeypatch):
    def boom():
        raise RuntimeError("secret-detail")
    monkeypatch.setattr(main, "init_earth_engine", boom)
    response = client.get("/api/satellite-soil-ph?latitude=1&longitude=2")
    assert response.status_code == 502 and "secret" not in response.text


def test_rate_limit(monkeypatch):
    monkeypatch.setattr(main, "RATE_LIMIT_PER_IP", 1)
    monkeypatch.setattr(main, "init_earth_engine", lambda: 1 / 0)
    client.get("/api/satellite-ndvi")
    assert client.get("/api/satellite-ndvi").status_code == 429
