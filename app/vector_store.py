import uuid
import os
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams,FieldCondition,Filter,MatchValue

QDRANT_URL = os.environ.get("QDRANT_URL", "http://localhost:6333")
COLLECTION_NAME = "documents"
VECTOR_SIZE = 3072

client = QdrantClient(url=QDRANT_URL)

def ensure_collection(vector_size: int = VECTOR_SIZE) -> None:
    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )
        
def upsert_chunks(
    document_id: str,
    filename: str,
    chunks: list[dict],
    vectors: list[list[float]],
) -> None:
    ensure_collection(len(vectors[0]))

    points = [
        PointStruct(
            id=str(uuid.uuid4()),
            vector=vector,
            payload={
                "document_id": document_id,
                "filename": filename,
                "page": chunk["page"],
                "chunk_index": chunk["chunk_index"],
                "text": chunk["text"],
            },
        )
        for chunk, vector in zip(chunks, vectors)
    ]

    client.upsert(collection_name=COLLECTION_NAME, points=points)
    
    
def search(
    query_vector: list[float],
    top_k: int = 5,
    document_id: str | None = None,
) -> list[dict]:
    query_filter = None
    if document_id:
        query_filter = Filter(
            must=[
                FieldCondition(
                    key="document_id",
                    match=MatchValue(value=document_id),
                )
            ]
        )
    response = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        query_filter=query_filter,
        limit=top_k,
        with_payload=True,
    )
    
    return [
        {
            "score": point.score,
            "filename": point.payload["filename"],
            "page": point.payload["page"],
            "text": point.payload["text"],
        }
        for point in response.points
    ]