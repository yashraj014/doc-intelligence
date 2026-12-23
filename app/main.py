from fastapi import FastAPI,File,UploadFile,HTTPException
import hashlib
import uuid
import asyncio
from pydantic import BaseModel
from app.parser import extract_pages
from app.chunker import chunk_pages
from app.embedder import embed_texts
from app.vector_store import upsert_chunks,search


app = FastAPI()
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024
CHUNK_SIZE = 1024 * 1024

documents: dict[str, str] = {}

class SearchRequest(BaseModel):
    question: str
    document_id: str | None = None
    top_k: int = 5
    

@app.post("/documents")
async def add_documents(file:UploadFile = File(...)):
    hasher = hashlib.sha256()
    total_bytes = 0
    is_first_chunk = True
    while chunk := await file.read(CHUNK_SIZE):
        # 1. Check the very first chunk starts with %PDF-
        if is_first_chunk:
            if not chunk.startswith(b"%PDF-"):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid file type. Only PDF files are allowed.",
                )
            is_first_chunk = False

        # 2. Update running total and stop immediately if over 10 MB
        total_bytes += len(chunk)
        if total_bytes > MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=413,
                detail="File too large. Maximum allowed size is 10 MB.",
            )

        # 3. Feed this chunk into the SHA-256 hasher
        hasher.update(chunk)

    # 4. If the loop never ran, the file was empty
    if total_bytes == 0:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty.",
        )

    file_hash = hasher.hexdigest()

    # Duplicate check
    if file_hash in documents:
        existing_id = documents[file_hash]
        raise HTTPException(
            status_code=409,
            detail=f"Duplicate document: already uploaded with document_id {existing_id}",
        )
    await file.seek(0)
    
    try:
        pages = await asyncio.to_thread(extract_pages,file.file)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    
    # 1. Chunk the extracted pages
    chunks = chunk_pages(pages)
    texts = [c["text"] for c in chunks]
    document_id = str(uuid.uuid4())
    
    # 2. Embed chunks and upsert to Qdrant (fail with 502 if either breaks)
    try:
        vectors = await embed_texts(texts)
        await asyncio.to_thread(
            upsert_chunks,
            document_id,
            file.filename,
            chunks,
            vectors,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to embed or store document chunks: {exc}",
        )
    if file_hash in documents:
                existing_id = documents[file_hash]
                raise HTTPException(
                    status_code=409,
                    detail=f"Duplicate document: already uploaded with document_id {existing_id}",
                )
    documents[file_hash] = document_id

    return {
        "filename": file.filename,
        "size_bytes": total_bytes,
        "document_id": document_id,
        "page_count": len(pages),
        "chunk_count": len(chunks),
    }
    
@app.post("/search")
async def search_documents(body: SearchRequest):
    try:
        query_vectors = await embed_texts([body.question])
        hits = await asyncio.to_thread(
            search,
            query_vectors[0],
            body.top_k,
            body.document_id,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Search failed: {exc}",
        )
    return {
        "question": body.question,
        "results": hits,
    }