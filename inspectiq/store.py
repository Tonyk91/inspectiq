"""Qdrant wrapper with a local/server toggle.

- QDRANT_URL set  -> connect to a Qdrant server (docker-compose).
- otherwise        -> embedded on-disk Qdrant, no server needed.

Both paths use the identical QdrantClient API, so the rest of the code is
agnostic to where the vectors live.
"""
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue,
)

from .config import QDRANT_URL, QDRANT_PATH, COLLECTION, EMBED_DIM


def get_client() -> QdrantClient:
    if QDRANT_URL:
        return QdrantClient(url=QDRANT_URL)
    return QdrantClient(path=QDRANT_PATH)


def ensure_collection(client: QdrantClient, recreate: bool = False) -> None:
    exists = client.collection_exists(COLLECTION)
    if exists and recreate:
        client.delete_collection(COLLECTION)
        exists = False
    if not exists:
        client.create_collection(
            collection_name=COLLECTION,
            vectors_config=VectorParams(size=EMBED_DIM, distance=Distance.COSINE),
        )


def upsert(client: QdrantClient, ids, vectors, payloads) -> None:
    points = [
        PointStruct(id=i, vector=v, payload=p)
        for i, v, p in zip(ids, vectors, payloads)
    ]
    client.upsert(collection_name=COLLECTION, points=points)


def search(client: QdrantClient, vector, top_k: int, doc_type: str | None = None):
    flt = None
    if doc_type:
        flt = Filter(must=[FieldCondition(key="doc_type",
                                          match=MatchValue(value=doc_type))])
    return client.query_points(
        collection_name=COLLECTION, query=vector, limit=top_k,
        query_filter=flt, with_payload=True,
    ).points
