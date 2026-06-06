from dataclasses import dataclass, field
import json
import time

import chromadb

from app.core.config import settings


@dataclass
class VectorSearchResult:
    vector_id: str
    content: str
    metadata: dict
    distance: float
    score: float
    rank_features: dict[str, float] = field(default_factory=dict)


class VectorStoreService:
    def __init__(self) -> None:
        self.client = chromadb.PersistentClient(path=str(settings.chroma_path))
        self.collection = self.client.get_or_create_collection(name=settings.chroma_collection, metadata={"hnsw:space": "cosine"})
        self._list_cache: dict[str, tuple[float, list[VectorSearchResult]]] = {}

    def add_chunks(self, ids: list[str], embeddings: list[list[float]], documents: list[str], metadatas: list[dict]) -> None:
        if not ids:
            return
        self.collection.add(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)
        self._list_cache.clear()

    def search(
        self,
        query_embedding: list[float],
        user_id: int,
        knowledge_base_id: int,
        top_k: int,
        metadata_filter: dict | None = None,
    ) -> list[VectorSearchResult]:
        if top_k <= 0:
            return []
        result = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=self._build_where(user_id, knowledge_base_id, metadata_filter),
            include=["documents", "metadatas", "distances"],
        )
        ids = result.get("ids", [[]])[0]
        docs = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        items: list[VectorSearchResult] = []
        for vector_id, content, metadata, distance in zip(ids, docs, metadatas, distances, strict=False):
            distance_value = float(distance)
            score = max(0.0, 1.0 - distance_value)
            items.append(VectorSearchResult(vector_id=vector_id, content=content, metadata=metadata or {}, distance=distance_value, score=score))
        return items

    def list_chunks(
        self,
        user_id: int,
        knowledge_base_id: int,
        limit: int = 1000,
        metadata_filter: dict | None = None,
    ) -> list[VectorSearchResult]:
        cache_key = self._list_cache_key(user_id, knowledge_base_id, limit, metadata_filter)
        cached = self._list_cache.get(cache_key)
        if cached and time.monotonic() - cached[0] < 30:
            return cached[1]

        result = self.collection.get(
            where=self._build_where(user_id, knowledge_base_id, metadata_filter),
            limit=limit,
            include=["documents", "metadatas"],
        )
        ids = result.get("ids", [])
        docs = result.get("documents", [])
        metadatas = result.get("metadatas", [])
        items = [
            VectorSearchResult(
                vector_id=vector_id,
                content=content,
                metadata=metadata or {},
                distance=1.0,
                score=0.0,
            )
            for vector_id, content, metadata in zip(ids, docs, metadatas, strict=False)
        ]
        self._list_cache[cache_key] = (time.monotonic(), items)
        return items

    def delete_ids(self, ids: list[str]) -> None:
        if ids:
            self.collection.delete(ids=ids)
            self._list_cache.clear()

    def warmup(self) -> None:
        try:
            if self.collection.count() <= 0:
                return
            sample = self.collection.get(limit=1, include=["embeddings"])
            embeddings = sample.get("embeddings")
            if embeddings is None or len(embeddings) == 0:
                return
            query_embedding = embeddings[0]
            if hasattr(query_embedding, "tolist"):
                query_embedding = query_embedding.tolist()
            self.collection.query(query_embeddings=[query_embedding], n_results=1, include=["documents"])
        except Exception:
            pass

    def _list_cache_key(self, user_id: int, knowledge_base_id: int, limit: int, metadata_filter: dict | None) -> str:
        return json.dumps(
            {
                "user_id": user_id,
                "knowledge_base_id": knowledge_base_id,
                "limit": limit,
                "metadata_filter": metadata_filter or {},
            },
            ensure_ascii=False,
            sort_keys=True,
        )

    def _build_where(self, user_id: int, knowledge_base_id: int, metadata_filter: dict | None = None) -> dict:
        clauses: list[dict] = [{"user_id": user_id}, {"knowledge_base_id": knowledge_base_id}]
        metadata_filter = metadata_filter or {}

        document_ids = [int(item) for item in metadata_filter.get("document_ids", []) if item is not None]
        if len(document_ids) == 1:
            clauses.append({"document_id": document_ids[0]})
        elif len(document_ids) > 1:
            clauses.append({"document_id": {"$in": document_ids}})

        file_types = [str(item).lower().strip() for item in metadata_filter.get("file_types", []) if str(item).strip()]
        if len(file_types) == 1:
            clauses.append({"file_type": file_types[0]})
        elif len(file_types) > 1:
            clauses.append({"file_type": {"$in": file_types}})

        categories = [str(item).strip() for item in metadata_filter.get("categories", []) if str(item).strip()]
        if len(categories) == 1:
            clauses.append({"category": categories[0]})
        elif len(categories) > 1:
            clauses.append({"category": {"$in": categories}})

        created_after_ts = metadata_filter.get("created_after_ts")
        if created_after_ts is not None:
            clauses.append({"created_at_ts": {"$gte": float(created_after_ts)}})
        created_before_ts = metadata_filter.get("created_before_ts")
        if created_before_ts is not None:
            clauses.append({"created_at_ts": {"$lte": float(created_before_ts)}})

        return clauses[0] if len(clauses) == 1 else {"$and": clauses}


vector_store_service = VectorStoreService()
