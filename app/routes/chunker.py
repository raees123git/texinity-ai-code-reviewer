from pydantic import BaseModel, HTTPException
from app.chunking.chunker import chunk_directory
from app.chunking.chunk_storage import save_chunks
from dataclasses import asdict
from app.config import DEFAULT_TARGET_DIR
from fastapi import APIRouter


router = APIRouter()


# class IngestRequest(BaseModel):
#     directory_path: str | None = None  # if not provided, falls back to config default


@router.post("/chunk")
def chunk_codebase():
    target_dir = DEFAULT_TARGET_DIR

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
