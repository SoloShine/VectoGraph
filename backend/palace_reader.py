"""palace_reader.py — Read MemPalace data from ChromaDB + SQLite."""

import os
from collections import defaultdict
from pathlib import Path

from mempalace.palace import get_collection, get_closets_collection
from mempalace.knowledge_graph import KnowledgeGraph
from mempalace.searcher import search_memories
from mempalace.config import DEFAULT_PALACE_PATH


class PalaceReader:
    def __init__(self, palace_path: str = None):
        self.palace_path = palace_path or os.environ.get(
            "PALACE_PATH", DEFAULT_PALACE_PATH
        )
        self._kg = None

    @property
    def kg(self):
        if self._kg is None:
            kg_path = os.path.join(
                os.path.expanduser("~"), ".mempalace", "knowledge_graph.sqlite3"
            )
            if os.path.exists(kg_path):
                self._kg = KnowledgeGraph(kg_path)
        return self._kg

    def _col(self):
        return get_collection(self.palace_path, create=False)

    def stats(self) -> dict:
        col = self._col()
        total = col.count()
        wings = set()
        rooms = set()
        wing_data = defaultdict(lambda: defaultdict(int))

        offset = 0
        while offset < total:
            batch = col.get(limit=1000, offset=offset, include=["metadatas"])
            if not batch["ids"]:
                break
            for meta in batch["metadatas"]:
                w = meta.get("wing", "unknown")
                r = meta.get("room", "general")
                wings.add(w)
                rooms.add(r)
                wing_data[w][r] += 1
            offset += len(batch["ids"])

        wing_list = []
        for wing in sorted(wing_data):
            room_map = wing_data[wing]
            wing_list.append({
                "name": wing,
                "room_count": len(room_map),
                "drawer_count": sum(room_map.values()),
            })

        return {
            "total_drawers": total,
            "total_wings": len(wings),
            "total_rooms": len(rooms),
            "wings": wing_list,
        }

    def wings(self) -> list[dict]:
        return self.stats()["wings"]

    def rooms(self, wing: str) -> list[dict]:
        col = self._col()
        total = col.count()
        room_data = defaultdict(int)
        offset = 0
        while offset < total:
            batch = col.get(limit=1000, offset=offset, include=["metadatas"])
            if not batch["ids"]:
                break
            for meta in batch["metadatas"]:
                if meta.get("wing") == wing:
                    r = meta.get("room", "general")
                    room_data[r] += 1
            offset += len(batch["ids"])
        return [
            {"name": r, "drawer_count": c}
            for r, c in sorted(room_data.items(), key=lambda x: -x[1])
        ]

    def drawers(self, wing: str, room: str, page: int = 1, size: int = 20) -> dict:
        col = self._col()
        where = {"$and": [{"wing": wing}, {"room": room}]}
        all_items = col.get(where=where, include=["documents", "metadatas"])
        ids = all_items["ids"]
        docs = all_items["documents"]
        metas = all_items["metadatas"]
        total = len(ids)
        start = (page - 1) * size
        end = start + size
        items = []
        for i in range(start, min(end, total)):
            items.append({
                "id": ids[i],
                "content": docs[i] or "",
                "wing": metas[i].get("wing", "unknown"),
                "room": metas[i].get("room", "unknown"),
                "source_file": metas[i].get("source_file", ""),
                "filed_at": metas[i].get("filed_at", ""),
                "added_by": metas[i].get("added_by", ""),
                "chunk_index": metas[i].get("chunk_index"),
            })
        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "total_pages": (total + size - 1) // size,
        }

    def search(self, query: str, wing: str = None, room: str = None, limit: int = 10) -> dict:
        return search_memories(
            query, self.palace_path, wing=wing, room=room, n_results=limit
        )

    def graph_data(self) -> dict:
        kg = self.kg
        if kg is None:
            return {"entities": [], "triples": []}
        entities = []
        with kg._lock:
            conn = kg._conn()
            for row in conn.execute(
                "SELECT id, name, type, properties FROM entities"
            ).fetchall():
                entities.append({
                    "id": row["id"],
                    "name": row["name"],
                    "type": row["type"],
                    "properties": row["properties"],
                })
        triples = []
        with kg._lock:
            conn = kg._conn()
            for row in conn.execute("""
                SELECT t.*, s.name as sub_name, o.name as obj_name
                FROM triples t
                JOIN entities s ON t.subject = s.id
                JOIN entities o ON t.object = o.id
            """).fetchall():
                triples.append({
                    "subject": row["sub_name"],
                    "predicate": row["predicate"],
                    "object": row["obj_name"],
                    "valid_from": row["valid_from"],
                    "valid_to": row["valid_to"],
                    "confidence": row["confidence"],
                })
        return {"entities": entities, "triples": triples}
