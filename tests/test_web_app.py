import pytest
from fastapi.testclient import TestClient
from bot.web_app import app
from bot.storage import storage


@pytest.fixture(autouse=True)
def clean_storage():
    storage._maps.clear()


def test_api_valid_map():
    map_id = storage.save([(55.7558, 37.6173, "Москва")])
    client = TestClient(app)
    resp = client.get(f"/api/map/{map_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["points"]) == 1
    assert data["points"][0]["lat"] == 55.7558


def test_api_not_found():
    client = TestClient(app)
    resp = client.get("/api/map/nonexistent")
    assert resp.status_code == 404


def test_map_html():
    map_id = storage.save([(55.7558, 37.6173, "Москва")])
    client = TestClient(app)
    resp = client.get(f"/map?id={map_id}")
    assert resp.status_code == 200
    assert "leaflet" in resp.text.lower()


def test_map_html_missing_id():
    client = TestClient(app)
    resp = client.get("/map")
    assert resp.status_code == 422


def test_map_html_nonexistent():
    client = TestClient(app)
    resp = client.get("/map?id=nonexistent")
    assert resp.status_code == 404


def test_api_three_points():
    map_id = storage.save([
        (55.7558, 37.6173, "Москва"),
        (48.8566, 2.3522, "Париж"),
        (40.4168, -3.7038, "Мадрид"),
    ])
    client = TestClient(app)
    resp = client.get(f"/api/map/{map_id}")
    assert resp.status_code == 200
    assert len(resp.json()["points"]) == 3
