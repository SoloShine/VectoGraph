"""kg_reader.py — Standalone knowledge graph reader for VectoGraph."""

import sqlite3
import threading


class KGReader:
    def __init__(self, kg_path: str = ""):
        self.kg_path = kg_path
        self._lock = threading.Lock()

    def reconfigure(self, kg_path: str):
        self.kg_path = kg_path

    @property
    def available(self) -> bool:
        if not self.kg_path:
            return False
        import os
        return os.path.exists(self.kg_path)

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.kg_path)
        conn.row_factory = sqlite3.Row
        return conn

    def graph_data(
        self,
        entity_type: str | None = None,
        search: str | None = None,
        min_confidence: float | None = None,
    ) -> dict:
        if not self.available:
            return {"entities": [], "triples": []}

        with self._lock:
            conn = self._conn()
            entities = self._fetch_entities(conn, entity_type, search)
            entity_names = {e["name"] for e in entities}
            triples = self._fetch_triples(conn, entity_names, min_confidence)
            conn.close()

        return {"entities": entities, "triples": triples}

    def _fetch_entities(
        self,
        conn: sqlite3.Connection,
        entity_type: str | None,
        search: str | None,
    ) -> list[dict]:
        query = "SELECT id, name, type, properties FROM entities WHERE 1=1"
        params: list = []
        if entity_type:
            query += " AND type = ?"
            params.append(entity_type)
        if search:
            query += " AND name LIKE ?"
            params.append(f"%{search}%")

        entities = []
        for row in conn.execute(query, params).fetchall():
            entities.append({
                "id": str(row["id"]),
                "name": row["name"],
                "type": row["type"],
                "properties": row["properties"] or "",
            })
        return entities

    def _fetch_triples(
        self,
        conn: sqlite3.Connection,
        entity_names: set[str],
        min_confidence: float | None,
    ) -> list[dict]:
        query = """
            SELECT t.predicate, t.valid_from, t.valid_to, t.confidence,
                   s.name as sub_name, o.name as obj_name
            FROM triples t
            JOIN entities s ON t.subject = s.id
            JOIN entities o ON t.object = o.id
            WHERE 1=1
        """
        params: list = []
        if min_confidence is not None:
            query += " AND t.confidence >= ?"
            params.append(min_confidence)

        triples = []
        for row in conn.execute(query, params).fetchall():
            sub_name = row["sub_name"]
            obj_name = row["obj_name"]
            if sub_name in entity_names or obj_name in entity_names:
                triples.append({
                    "subject": sub_name,
                    "predicate": row["predicate"],
                    "object": obj_name,
                    "valid_from": row["valid_from"],
                    "valid_to": row["valid_to"],
                    "confidence": row["confidence"],
                })
        return triples

    def entity_types(self) -> list[str]:
        if not self.available:
            return []
        with self._lock:
            conn = self._conn()
            rows = conn.execute("SELECT DISTINCT type FROM entities ORDER BY type").fetchall()
            conn.close()
        return [row["type"] for row in rows]
