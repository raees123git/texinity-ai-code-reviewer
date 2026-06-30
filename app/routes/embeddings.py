from fastapi import APIRouter

from app.chunking.chunk_storage import  load_chunks
from app.embeddings.embedder import generate_embeddings
from app.vector_store.connection import add_chunks_to_db

router = APIRouter()

# class IngestRequest(BaseModel):
#     directory_path: str | None = None  # if not provided, falls back to config default


@router.post("/create-embeddings")
def ingest_codebase():
    # Ingests a codebase: chunks files, generates embeddings from code and metadata, and stores them.

    chunks = load_chunks()

    chunk_texts_for_embedding = [
        f"File: {chunk.file_path}\nType: {chunk.chunk_type}\nCode: {chunk.code}"
        for chunk in chunks
    ]

    embeddings = generate_embeddings(chunk_texts_for_embedding)
    print(f"embeddings type is {type(embeddings)} and length is {len(embeddings)}")

    add_chunks_to_db(chunks, embeddings)
