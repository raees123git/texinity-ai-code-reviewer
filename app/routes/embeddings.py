from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from dataclasses import asdict

from app.config import DEFAULT_TARGET_DIR
from app.ingestion.chunker import chunk_directory, save_chunks, load_chunks
from app.embeddings.embedder import generate_embeddings
from app.vector_store.connection import add_chunks_to_db

router = APIRouter()

class IngestRequest(BaseModel):
    directory_path: str | None = None  # if not provided, falls back to config default

@router.post("/chunk")
def chunk_codebase(request : IngestRequest):
    target_dir = request.directory_path or str(DEFAULT_TARGET_DIR)

    chunks = chunk_directory(target_dir)
    if not chunks:
        raise HTTPException(status_code=404, detail=f"No chunks found in: {target_dir}")

    saved_path = save_chunks(chunks)

    return {
        "directory_scanned": target_dir,
        "total_chunks": len(chunks),
        "saved_to": saved_path,
        "preview": [asdict(c) for c in chunks[:3]],  # small sample, not the whole list
    }

@router.post("/ingest")
def ingest_codebase(request: IngestRequest):
    # Ingests a codebase: chunks files, generates embeddings from code and metadata, and stores them.

    chunks = load_chunks()

    chunk_texts_for_embedding = [
        f"File: {chunk.file_path}\nType: {chunk.chunk_type}\nCode: {chunk.code}"
        for chunk in chunks
    ]

    embeddings = generate_embeddings(chunk_texts_for_embedding)
    print(f"embeddings type is {type(embeddings)} and length is {len(embeddings)}")

    add_chunks_to_db(chunks, embeddings)
