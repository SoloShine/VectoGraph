"""main.py — MemPalace Viewer FastAPI backend."""

import os
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from palace_reader import PalaceReader

app = FastAPI(title="MemPalace Viewer", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:1420"],
    allow_methods=["*"],
    allow_headers=["*"],
)

reader = PalaceReader()


@app.get("/api/stats")
def get_stats():
    return reader.stats()


@app.get("/api/wings")
def get_wings():
    return reader.wings()


@app.get("/api/wings/{wing}/rooms")
def get_rooms(wing: str):
    return reader.rooms(wing)


@app.get("/api/rooms/{wing}/{room}/drawers")
def get_drawers(
    wing: str,
    room: str,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
):
    return reader.drawers(wing, room, page, size)


@app.get("/api/search")
def search(
    q: str = Query(..., min_length=1),
    wing: str = Query(None),
    room: str = Query(None),
    limit: int = Query(10, ge=1, le=50),
):
    return reader.search(q, wing=wing, room=room, limit=limit)


@app.get("/api/graph")
def get_graph():
    return reader.graph_data()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
