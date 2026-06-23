from fastapi import APIRouter
from app.vector_store.connection import get_stored_chunks

router = APIRouter()

@router.get("/health")
def health_check():
    return {"status": "ok"}

@router.get("/browse")
def browse_database(limit: int = 10):
    stored_data = get_stored_chunks(limit=limit)
    
    # To make the response cleaner, let's combine the data and preview embeddings
    results = []
    for i, doc_id in enumerate(stored_data['ids']):
        embedding_preview = stored_data['embeddings'][i][:5] # Show first 5 values
        results.append({
            "id": doc_id,
            "document": stored_data['documents'][i],
            "metadata": stored_data['metadatas'][i],
            "embedding_preview": f"{embedding_preview} ... (and {len(stored_data['embeddings'][i]) - 5} more values)"
        })

    return {
        "total_items_in_response": len(results),
        "items": results
    }
