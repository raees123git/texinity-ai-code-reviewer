from typing import Any

from app.rag.generator import generate_review
from app.rag.prompt_builder import build_review_prompt
from app.rag.retriever import retrieve_similar_chunks



def get_diff_code(diff_code: str) -> dict[str, Any]:
    """Run the complete review pipeline for an incoming GitHub diff."""
    retrieved_chunks = retrieve_similar_chunks(diff_code)
    print("=============================================")
    print("Retrieved chunks:", retrieved_chunks)
    print("/n=============================================")
    prompt = build_review_prompt(diff_code, retrieved_chunks)
    review = generate_review(prompt)

    print("/n===========================================")
    print("Generated review:", review)
    return review