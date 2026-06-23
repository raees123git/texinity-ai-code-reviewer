import json
from typing import Any

import requests

from app.config import OLLAMA_API_URL, OLLAMA_MODEL


def generate_review(prompt: str) -> dict[str, Any]:
    """Send a review prompt to Ollama and return its structured result."""
    if not prompt.strip():
        raise ValueError("Cannot generate a review from an empty prompt")

    print("LLM is reviewing code...............................")
    response = requests.post(
        OLLAMA_API_URL,
        json={
            "model": OLLAMA_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "format": "json",
            "stream": False,
            "options": {"temperature": 0.1},
        },
        timeout=180,
    )
    response.raise_for_status()

    response_data = response.json()
    review_text = response_data.get("message", {}).get("content")
    if not review_text:
        raise ValueError("Ollama returned an empty review")

    try:
        review = json.loads(review_text)
    except json.JSONDecodeError as error:
        raise ValueError("Ollama returned invalid review JSON") from error

    if not isinstance(review, dict):
        raise ValueError("The generated review must be a JSON object")

    verdict = str(review.get("verdict", "FAIL")).upper()
    review["verdict"] = verdict if verdict in {"PASS", "FAIL"} else "FAIL"
    return review
