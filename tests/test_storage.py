import time
from bot.storage import MapStorage


def test_save_and_load():
    s = MapStorage()
    map_id = s.save([(55.7558, 37.6173, "Москва")])
    assert map_id
    data = s.load(map_id)
    assert data is not None
    assert len(data["points"]) == 1
    assert data["points"][0]["lat"] == 55.7558
    assert data["points"][0]["label"] == "Москва"


def test_load_nonexistent():
    s = MapStorage()
    assert s.load("nonexistent") is None


def test_expired():
    s = MapStorage()
    s._maps["test"] = {"created": 0, "expires": time.time() - 1, "points": []}
    assert s.load("test") is None


def test_cleanup():
    s = MapStorage()
    s._maps["old"] = {"created": 0, "expires": time.time() - 1, "points": []}
    s._maps["fresh"] = {"created": time.time(), "expires": time.time() + 9999, "points": []}
    n = s.clean_all()
    assert n == 1
    assert "old" not in s._maps
    assert "fresh" in s._maps


def test_three_points():
    s = MapStorage()
    points = [
        (55.7558, 37.6173, "Москва"),
        (48.8566, 2.3522, "Париж"),
        (40.4168, -3.7038, "Мадрид"),
    ]
    map_id = s.save(points)
    data = s.load(map_id)
    assert len(data["points"]) == 3


def test_no_label():
    s = MapStorage()
    map_id = s.save([(55.7558, 37.6173, None)])
    data = s.load(map_id)
    assert data["points"][0]["label"] is None
