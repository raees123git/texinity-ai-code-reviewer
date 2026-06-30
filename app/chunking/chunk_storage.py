import json
from pathlib import Path
from dataclasses import asdict
from app.chunking.chunker import CodeChunk
from app.config import CHUNKED_OUTPUT_DIR, CHUNKED_OUTPUT_FILE


def save_chunks(chunks: list[CodeChunk]) -> str:
    output_dir = CHUNKED_OUTPUT_DIR
    filename = CHUNKED_OUTPUT_FILE

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    file_path = out_path / filename
    data = [asdict(c) for c in chunks]

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    return str(file_path)



def load_chunks() -> list[CodeChunk] | None:
    input_dir = CHUNKED_OUTPUT_DIR
    filename = CHUNKED_OUTPUT_FILE
    file_path = Path(input_dir) / filename

    if not file_path.exists():
        print(f"Chunk file not found at: {file_path}")
        return None

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    # Convert the list of dictionaries back into a list of CodeChunk objects
    chunks = [CodeChunk(**item) for item in data]
    print(f"Successfully loaded {len(chunks)} chunks from {file_path}")
    return chunks
