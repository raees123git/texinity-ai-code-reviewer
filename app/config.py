import os
from pathlib import Path

# Base directory = ai-reviewer-mvp/ (the project root)
BASE_DIR = Path(__file__).resolve().parent.parent


GITHUB_TOKEN = "your_actual_github_token_here"

# Local Ollama Settings
OLLAMA_API_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "qwen2.5:7b-instruct"

# Default target codebase to scan (sibling of ai-reviewer-mvp).
# This is just a DEFAULT — the pipeline/endpoint can override this with any path.
DEFAULT_TARGET_DIR = BASE_DIR.parent / "calculator"

# Where chunk output gets saved (used by chunker's standalone run, and later pipeline)
CHUNKED_OUTPUT_DIR = BASE_DIR / "chunked_output"
CHUNKED_OUTPUT_FILE = "chunks.json"

# Folders to always skip while walking any codebase
EXCLUDED_DIRS = {"__pycache__", "venv", ".venv", ".git", "node_modules", "build", "dist"}

# Chunking behavior
MAX_CLASS_LINES = 80  # classes larger than this get split into per-method chunks


# Embedding model settings
EMBEDDING_MODEL_NAME = "jinaai/jina-embeddings-v2-base-code"
EMBEDDING_MAX_SEQ_LENGTH = 1024  # model supports up to 8192, but 1024 balances speed/memory for most code chunks
