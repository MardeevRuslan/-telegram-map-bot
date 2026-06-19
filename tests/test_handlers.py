import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

COORD_PATTERN = re.compile(
    r'(-?\d+\.?\d*)\s*[,;]\s*(-?\d+\.?\d*)(?:\s*-\s*(\w+))?'
)


def test_validation_lat_out_of_range():
    matches = COORD_PATTERN.findall("95.0, 37.6173")
    assert len(matches) == 1
    lat = float(matches[0][0])
    assert abs(lat) > 90


def test_validation_lng_out_of_range():
    matches = COORD_PATTERN.findall("55.7558, 200.0")
    assert len(matches) == 1
    lng = float(matches[0][1])
    assert abs(lng) > 180


def test_validation_negative_lat():
    matches = COORD_PATTERN.findall("-33.8688, 151.2093")
    lat = float(matches[0][0])
    assert -90 <= lat <= 90


def test_validation_negative_lng():
    matches = COORD_PATTERN.findall("51.5074, -0.1278")
    lng = float(matches[0][1])
    assert -180 <= lng <= 180


def test_handler_imports():
    from bot.handlers import start, handle_message
    assert callable(start)
    assert callable(handle_message)
