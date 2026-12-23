import asyncio
from dotenv import load_dotenv

from google import genai

load_dotenv()

BATCH_SIZE = 50
EMBEDDING_MODEL = "gemini-embedding-001"


_client = genai.Client()


def _embed_batch_sync(batch: list[str]) -> list[list[float]]:
    response = _client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=batch,
    )
    return [emb.values for emb in response.embeddings]


async def embed_texts(texts: list[str]) -> list[list[float]]:
    vectors: list[list[float]] = []
    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i : i + BATCH_SIZE]
        batch_vectors = await asyncio.to_thread(_embed_batch_sync, batch)
        vectors.extend(batch_vectors)
    return vectors
