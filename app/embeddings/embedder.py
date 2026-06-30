from sentence_transformers import SentenceTransformer
from typing import List

# Using trust_remote_code=True is necessary for this model.
model = SentenceTransformer("jinaai/jina-embeddings-v2-base-code",
                             trust_remote_code=True,
                             device="cpu"
                             )

def generate_embeddings(texts: List[str]) -> List[List[float]]:
    return model.encode(texts, convert_to_tensor=False).tolist()
