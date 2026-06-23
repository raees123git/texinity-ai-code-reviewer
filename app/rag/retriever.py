# from app.rag.pipeline import get_diff_code

from typing import Any
from app.embeddings.embedder import generate_embeddings
from app.vector_store.connection import query_db


def create_diff_embedding(diff_code: str) -> list[float]:
    """Create one embedding vector for an incoming pull-request diff."""
    if not diff_code.strip():
        raise ValueError("Cannot create an embedding for an empty diff")

    embeddings = generate_embeddings([diff_code])
    if not embeddings:
        raise ValueError("The embedding model returned no vector for the diff")
    return embeddings[0]


def retrieve_similar_chunks(
    diff_code: str,
    n_results: int = 5,
) -> list[dict[str, Any]]:
    """Embed a PR diff and retrieve the most similar source-code chunks."""
    if n_results < 1:
        raise ValueError("n_results must be at least 1")

    diff_embedding = create_diff_embedding(diff_code)
    results = query_db(
        query_embeddings=[diff_embedding],
        n_results=n_results,
    )
    return process_retrieval_results(results)


def process_retrieval_results(results: dict[str, Any]) -> list[dict[str, Any]]:
    """Convert Chroma's nested query result into a list of chunk dictionaries."""
    ids = results.get("ids") if results else None
    if not ids or not ids[0]:
        return []

    documents = results.get("documents") or [[]]
    distances = results.get("distances") or [[]]
    metadatas = results.get("metadatas") or [[]]

    processed_results = []
    for index, document_id in enumerate(ids[0]):
        processed_results.append({
            "id": document_id,
            "document": documents[0][index],
            "distance": distances[0][index],
            "metadata": metadatas[0][index],
        })
    print("===============================================")
    print("chunks from the db are as follows:")
    return processed_results