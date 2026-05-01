"""db_reader.py — Generic ChromaDB reader for VectoGraph."""

from collections import defaultdict

import chromadb


class DBReader:
    def __init__(self, chroma_path: str = "", chroma_host: str = "", chroma_port: int = 8000):
        self.chroma_path = chroma_path
        self.chroma_host = chroma_host
        self.chroma_port = chroma_port
        self._client = None
        self._schemas: dict[str, dict] = {}

    @property
    def client(self):
        if self._client is None:
            if self.chroma_host:
                self._client = chromadb.HttpClient(host=self.chroma_host, port=self.chroma_port)
            elif self.chroma_path:
                self._client = chromadb.PersistentClient(path=self.chroma_path)
            else:
                self._client = chromadb.PersistentClient()
        return self._client

    def reconfigure(self, chroma_path: str, chroma_host: str, chroma_port: int):
        self.chroma_path = chroma_path
        self.chroma_host = chroma_host
        self.chroma_port = chroma_port
        self._client = None
        self._schemas.clear()

    def collections(self) -> list[dict]:
        cols = self.client.list_collections()
        result = []
        for col in cols:
            c = self.client.get_collection(col.name)
            result.append({"name": col.name, "count": c.count()})
        return result

    def _col(self, name: str):
        return self.client.get_collection(name)

    def schema(self, collection: str) -> dict:
        if collection in self._schemas:
            return self._schemas[collection]
        col = self._col(collection)
        total = col.count()
        fields: dict[str, dict] = {}
        values: dict[str, set] = defaultdict(set)
        offset = 0
        while offset < total:
            batch = col.get(limit=1000, offset=offset, include=["metadatas"])
            if not batch["ids"]:
                break
            for meta in batch["metadatas"]:
                if not meta:
                    continue
                for k, v in meta.items():
                    if k.startswith("_"):
                        continue
                    if k not in fields:
                        fields[k] = {"type": type(v).__name__, "unique_count": 0}
                    if len(values[k]) < 200:
                        values[k].add(str(v))
            offset += len(batch["ids"])
        for k in fields:
            fields[k]["unique_count"] = len(values[k])
            fields[k]["sample_values"] = list(values[k])[:10]

        sorted_fields = sorted(
            fields.items(), key=lambda x: (x[1]["unique_count"], x[0])
        )
        string_fields = [
            (k, v) for k, v in sorted_fields
            if v["type"] == "str" and v["unique_count"] > 1
        ]
        group_field = string_fields[0][0] if len(string_fields) >= 1 else None
        category_field = string_fields[1][0] if len(string_fields) >= 2 else None

        schema_data = {
            "fields": {k: v for k, v in fields.items()},
            "suggested_group_field": group_field,
            "suggested_category_field": category_field,
        }
        self._schemas[collection] = schema_data
        return schema_data

    def stats(self, collection: str) -> dict:
        col = self._col(collection)
        total = col.count()
        schema = self.schema(collection)
        group_field = schema["suggested_group_field"]
        category_field = schema["suggested_category_field"]

        groups = set()
        categories = set()
        group_data: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))

        offset = 0
        while offset < total:
            batch = col.get(limit=1000, offset=offset, include=["metadatas"])
            if not batch["ids"]:
                break
            for meta in batch["metadatas"]:
                if not meta:
                    continue
                g = meta.get(group_field, "unknown") if group_field else "default"
                c = meta.get(category_field, "general") if category_field else "default"
                groups.add(g)
                categories.add(c)
                group_data[g][c] += 1
            offset += len(batch["ids"])

        group_list = []
        for g in sorted(group_data):
            cat_map = group_data[g]
            group_list.append({
                "name": g,
                "category_count": len(cat_map),
                "document_count": sum(cat_map.values()),
            })

        return {
            "total_documents": total,
            "total_groups": len(groups),
            "total_categories": len(categories),
            "groups": group_list,
        }

    def groups(self, collection: str) -> list[dict]:
        return self.stats(collection)["groups"]

    def categories(self, collection: str, group: str) -> list[dict]:
        col = self._col(collection)
        total = col.count()
        schema = self.schema(collection)
        group_field = schema["suggested_group_field"]
        category_field = schema["suggested_category_field"]

        cat_data: dict[str, int] = defaultdict(int)
        offset = 0
        while offset < total:
            batch = col.get(limit=1000, offset=offset, include=["metadatas"])
            if not batch["ids"]:
                break
            for meta in batch["metadatas"]:
                if not meta:
                    continue
                g = meta.get(group_field, "unknown") if group_field else "default"
                if g == group:
                    c = meta.get(category_field, "general") if category_field else "default"
                    cat_data[c] += 1
            offset += len(batch["ids"])

        return [
            {"name": c, "document_count": n}
            for c, n in sorted(cat_data.items(), key=lambda x: -x[1])
        ]

    def documents(
        self,
        collection: str,
        group: str,
        category: str,
        page: int = 1,
        size: int = 20,
    ) -> dict:
        col = self._col(collection)
        schema = self.schema(collection)
        group_field = schema["suggested_group_field"]
        category_field = schema["suggested_category_field"]

        conditions = []
        if group_field:
            conditions.append({group_field: group})
        if category_field:
            conditions.append({category_field: category})

        where = {"$and": conditions} if len(conditions) > 1 else conditions[0] if conditions else {}
        all_items = col.get(where=where, include=["documents", "metadatas"])
        ids = all_items["ids"]
        docs = all_items["documents"]
        metas = all_items["metadatas"]
        total = len(ids)
        start = (page - 1) * size
        end = start + size

        items = []
        for i in range(start, min(end, total)):
            meta = metas[i] or {}
            items.append({
                "id": ids[i],
                "content": docs[i] or "",
                "metadata": meta,
            })

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "total_pages": (total + size - 1) // size if total else 0,
        }

    def search(
        self,
        collection: str,
        query: str,
        group: str | None = None,
        category: str | None = None,
        limit: int = 10,
    ) -> dict:
        col = self._col(collection)
        schema = self.schema(collection)
        group_field = schema["suggested_group_field"]
        category_field = schema["suggested_category_field"]

        conditions = []
        if group and group_field:
            conditions.append({group_field: group})
        if category and category_field:
            conditions.append({category_field: category})
        where = {"$and": conditions} if len(conditions) > 1 else conditions[0] if conditions else None

        results = col.query(
            query_texts=[query],
            n_results=limit,
            where=where or None,
            include=["documents", "metadatas", "distances"],
        )

        items = []
        for i in range(len(results["ids"][0])):
            meta = results["metadatas"][0][i] or {}
            items.append({
                "text": results["documents"][0][i] or "",
                "metadata": meta,
                "similarity": 1 - results["distances"][0][i],
                "distance": results["distances"][0][i],
            })

        return {
            "query": query,
            "results": items,
        }
