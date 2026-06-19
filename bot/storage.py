import json
import logging
import os
import time
import uuid

log = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
DATA_FILE = os.path.join(DATA_DIR, "maps.json")
TTL_HOURS = 24


def _path():
    os.makedirs(DATA_DIR, exist_ok=True)
    return DATA_FILE


class MapStorage:
    def __init__(self):
        self._maps: dict = {}
        self._load()
        self._cleanup()

    def save(self, points: list[tuple[float, float, str | None]]) -> str:
        self._cleanup()
        map_id = uuid.uuid4().hex[:12]
        log.info("Saving map %s with %d points", map_id, len(points))
        now = time.time()
        self._maps[map_id] = {
            "created": now,
            "expires": now + TTL_HOURS * 3600,
            "points": [
                {"lat": lat, "lng": lng, "label": label}
                for lat, lng, label in points
            ],
        }
        self._persist()
        return map_id

    def load(self, map_id: str) -> dict | None:
        data = self._maps.get(map_id)
        if not data:
            self._load()
            data = self._maps.get(map_id)
        if not data:
            log.warning("Map %s not found", map_id)
            return None
        if time.time() > data["expires"]:
            log.info("Map %s expired, removing", map_id)
            del self._maps[map_id]
            self._persist()
            return None
        log.debug("Map %s loaded successfully", map_id)
        return data

    def clean_all(self) -> int:
        n = self._cleanup()
        self._persist()
        log.info("Cleaned %d expired maps", n)
        return n

    def _cleanup(self) -> int:
        now = time.time()
        before = len(self._maps)
        self._maps = {k: v for k, v in self._maps.items() if v["expires"] > now}
        return before - len(self._maps)

    def _load(self):
        path = _path()
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                self._maps = json.load(f)
            log.info("Loaded %d maps from %s", len(self._maps), path)
        else:
            log.info("No maps file found at %s, starting fresh", path)

    def _persist(self):
        path = _path()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self._maps, f, indent=2, ensure_ascii=False)
        log.debug("Persisted %d maps to %s", len(self._maps), path)


storage = MapStorage()
