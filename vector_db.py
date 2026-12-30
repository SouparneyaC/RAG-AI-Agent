from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from custom_type import DEFAULT_TOP_K, EMBED_DIM


class QdrantStorage:
    def __init__(self, url="http://localhost:6333", collection="docs", dim=EMBED_DIM):
        self.client = QdrantClient(url=url, timeout=30)
        self.collection = collection
        if not self.client.collection_exists(self.collection):
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
            )

    def upsert(self, ids, vectors, payloads):
        points = [
            PointStruct(id=point_id, vector=vector, payload=payload)
            for point_id, vector, payload in zip(ids, vectors, payloads, strict=True)
        ]
        self.client.upsert(self.collection, points=points)

    def search(self, query_vector, top_k: int = DEFAULT_TOP_K):
        results = self.client.query_points(
            collection_name=self.collection,
            query=query_vector,
            with_payload=True,
            limit=top_k,
        )

        contexts = []
        sources = []
        for point in results.points:
            payload = point.payload or {}
            text = payload.get("text")
            source = payload.get("source")
            if text:
                contexts.append(text)
                if source and source not in sources:
                    sources.append(source)

        return {"contexts": contexts, "sources": sources}
