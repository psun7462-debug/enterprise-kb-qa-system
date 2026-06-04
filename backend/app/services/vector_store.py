from dataclasses import dataclass

import chromadb

from app.core.config import settings


@dataclass
class VectorSearchResult:
    vector_id: str
    content: str
    metadata: dict
    distance: float
    score: float


class VectorStoreService:
    def __init__(self) -> None:
        self.client = chromadb.PersistentClient(path=str(settings.chroma_path))
        self.collection = self.client.get_or_create_collection(name=settings.chroma_collection, metadata={"hnsw:space": "cosine"})

    def add_chunks(self, ids: list[str], embeddings: list[list[float]], documents: list[str], metadatas: list[dict]) -> None:
        if not ids:
            return
        self.collection.add(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)

    def search(self, query_embedding: list[float], user_id: int, knowledge_base_id: int, top_k: int) -> list[VectorSearchResult]:
        result = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where={"$and": [{"user_id": user_id}, {"knowledge_base_id": knowledge_base_id}]},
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

    def delete_ids(self, ids: list[str]) -> None:
        if ids:
            self.collection.delete(ids=ids)


vector_store_service = VectorStoreService()

