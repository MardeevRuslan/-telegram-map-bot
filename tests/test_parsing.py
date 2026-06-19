import re

COORD_PATTERN = re.compile(
    r'(-?\d+\.?\d*)\s*[,;]\s*(-?\d+\.?\d*)(?:\s*-\s*(\w+))?'
)


def test_simple_coords():
    text = "55.7558, 37.6173"
    matches = COORD_PATTERN.findall(text)
    assert len(matches) == 1
    lat, lng, label = matches[0]
    assert float(lat) == 55.7558
    assert float(lng) == 37.6173
    assert label == ""


def test_negative_coords():
    text = "-33.8688, 151.2093"
    matches = COORD_PATTERN.findall(text)
    assert len(matches) == 1
    lat, lng, _ = matches[0]
    assert float(lat) == -33.8688


def test_semicolon_separator():
    text = "55.7558 ; 37.6173"
    matches = COORD_PATTERN.findall(text)
    assert len(matches) == 1


def test_whitespace_between_coords():
    text = "51.5074, -0.1278"
    matches = COORD_PATTERN.findall(text)
    assert len(matches) == 1
    lat, lng, _ = matches[0]
    assert float(lat) == 51.5074
    assert float(lng) == -0.1278


def test_multi_coords():
    text = "55.7558, 37.6173 and 48.8566, 2.3522"
    matches = COORD_PATTERN.findall(text)
    assert len(matches) == 2
    assert float(matches[0][0]) == 55.7558
    assert float(matches[1][0]) == 48.8566


def test_coords_with_labels():
    text = "55.7558, 37.6173 - МоСКВа"
    matches = COORD_PATTERN.findall(text)
    assert len(matches) == 1
    assert float(matches[0][0]) == 55.7558
    assert matches[0][2] == "МоСКВа"
    assert float(matches[0][1]) == 37.6173


def test_multi_coords_with_labels():
    text = "55.7558, 37.6173 - Москва и 48.8566, 2.3522 - Париж"
    matches = COORD_PATTERN.findall(text)
    assert len(matches) == 2
    assert matches[0][2] == "Москва"
    assert matches[1][2] == "Париж"


def test_mixed_with_and_without_labels():
    text = "55.7558, 37.6173 - Москва and 48.8566, 2.3522"
    matches = COORD_PATTERN.findall(text)
    assert len(matches) == 2
    assert matches[0][2] == "Москва"
    assert matches[1][2] == ""


def test_three_coords():
    text = "55.7558, 37.6173, 48.8566, 2.3522, 51.5074, -0.1278"
    matches = COORD_PATTERN.findall(text)
    assert len(matches) == 3


def test_no_coords():
    text = "Привет, как дела?"
    matches = COORD_PATTERN.findall(text)
    assert len(matches) == 0


def test_empty_string():
    text = ""
    matches = COORD_PATTERN.findall(text)
    assert len(matches) == 0


def test_invalid_format():
    text = "abc, def"
    matches = COORD_PATTERN.findall(text)
    assert len(matches) == 0


def test_inline_in_sentence():
    text = "Мои города: 55.7558, 37.6173 - Москва и 48.8566, 2.3522 - Париж"
    matches = COORD_PATTERN.findall(text)
    assert len(matches) == 2
    assert matches[0][2] == "Москва"
    assert matches[1][2] == "Париж"
