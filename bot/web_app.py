import logging
import os
import threading
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from .storage import storage

log = logging.getLogger(__name__)

app = FastAPI()

TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "templates")


@app.get("/map")
async def show_map(id: str):
    log.info("GET /map?id=%s", id)
    data = storage.load(id)
    if not data:
        log.warning("Map %s not found for web", id)
        return HTMLResponse("<h2>Карта не найдена или устарела</h2>", status_code=404)
    html_path = os.path.join(TEMPLATE_DIR, "map.html")
    with open(html_path, encoding="utf-8") as f:
        html = f.read()
    log.info("Served map %s HTML", id)
    return HTMLResponse(html)


@app.get("/api/map/{map_id}")
async def get_points(map_id: str):
    log.info("GET /api/map/%s", map_id)
    data = storage.load(map_id)
    if not data:
        raise HTTPException(404, "Карта не найдена или устарела")
    log.info("Served map %s JSON with %d points", map_id, len(data["points"]))
    return data


def run_server(port: int = 8765):
    import uvicorn
    log.info("Starting uvicorn on 0.0.0.0:%d", port)
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info", access_log=True)
