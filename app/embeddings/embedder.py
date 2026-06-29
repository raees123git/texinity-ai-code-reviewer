# d:\texinity-code-reviewr\ai-reviewer-mvp\app\rag\embedder.py
from sentence_transformers import SentenceTransformer
from typing import List

# 1. Load the model. This will download it on the first run.
# Using trust_remote_code=True is necessary for this model.
model = SentenceTransformer("jinaai/jina-embeddings-v2-base-code",
                             trust_remote_code=True,
                             device="cpu"
                             )

def generate_embeddings(texts: List[str]) -> List[List[float]]:
    """
    Generates embeddings for a list of text chunks.
    """
    return model.encode(texts, convert_to_tensor=False).tolist()
