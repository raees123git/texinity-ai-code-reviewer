import ast
import json
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Optional

from app.config import EXCLUDED_DIRS, MAX_CLASS_LINES, DEFAULT_TARGET_DIR, CHUNKED_OUTPUT_DIR, CHUNKED_OUTPUT_FILE


@dataclass
class CodeChunk:
    file_path: str
    chunk_type: str          # "function", "class", "method", "module_level"
    name: str                # function/class name, or "module" for top-level
    code: str
    start_line: int
    end_line: int
    parent_class: Optional[str] = None   # set if this is a method
    docstring: Optional[str] = None


def _get_source_segment(source_lines: list[str], start_line: int, end_line: int) -> str:
    return "\n".join(source_lines[start_line - 1:end_line])


def _get_docstring(node) -> Optional[str]:
    return ast.get_docstring(node)


def chunk_class(node: ast.ClassDef, source_lines: list[str], file_path: str,
                 max_class_lines: int = MAX_CLASS_LINES) -> list[CodeChunk]:
    """
    Decide whether to keep a class as one chunk, or split into per-method chunks.
    """
    start_line = node.lineno
    end_line = node.end_lineno
    total_lines = end_line - start_line + 1

    if total_lines <= max_class_lines:
        # Small enough — keep whole class as one chunk
        code = _get_source_segment(source_lines, start_line, end_line)
        return [CodeChunk(
            file_path=file_path,
            chunk_type="class",
            name=node.name,
            code=code,
            start_line=start_line,
            end_line=end_line,
            docstring=_get_docstring(node),
        )]

    # Large class — split into methods, each with class context prepended
    chunks = []
    class_signature = f"class {node.name}:"
    class_docstring = _get_docstring(node)

    for item in node.body:
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            m_start, m_end = item.lineno, item.end_lineno
            method_code = _get_source_segment(source_lines, m_start, m_end)

            context_header = class_signature
            if class_docstring:
                context_header += f'\n    """{class_docstring}"""'
            full_code = f"{context_header}\n    ...\n{method_code}"

            chunks.append(CodeChunk(
                file_path=file_path,
                chunk_type="method",
                name=item.name,
                code=full_code,
                start_line=m_start,
                end_line=m_end,
                parent_class=node.name,
                docstring=_get_docstring(item),
            ))

    return chunks


def chunk_module_level_code(source_lines: list[str], file_path: str,
                              covered_lines: set[int]) -> list[CodeChunk]:
    """
    Catch top-level code not part of any function/class: imports, constants, configs.
    Groups remaining lines into contiguous blocks.
    """
    all_lines = set(range(1, len(source_lines) + 1))
    remaining = sorted(all_lines - covered_lines)

    if not remaining:
        return []

    blocks = []
    block_start = remaining[0]
    prev = remaining[0]

    for line_num in remaining[1:]:
        if line_num != prev + 1:
            blocks.append((block_start, prev))
            block_start = line_num
        prev = line_num
    blocks.append((block_start, prev))

    chunks = []
    for start, end in blocks:
        code = _get_source_segment(source_lines, start, end)
        if code.strip():  # skip pure whitespace blocks
            chunks.append(CodeChunk(
                file_path=file_path,
                chunk_type="module_level",
                name="module",
                code=code,
                start_line=start,
                end_line=end,
            ))

    return chunks


def chunk_python_file(file_path: str, max_class_lines: int = MAX_CLASS_LINES) -> list[CodeChunk]:
    path = Path(file_path)
    try:
        source = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError) as e:
        print(f"Skipping {file_path}: could not read file - {e}")
        return []

    source_lines = source.splitlines()

    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        print(f"Skipping {file_path}: syntax error - {e}")
        return []

    chunks = []
    covered_lines = set()

    for node in tree.body:  # top-level only, avoids double-counting nested methods
        if isinstance(node, ast.ClassDef):
            class_chunks = chunk_class(node, source_lines, str(file_path), max_class_lines)
            chunks.extend(class_chunks)
            covered_lines.update(range(node.lineno, node.end_lineno + 1))

        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            code = _get_source_segment(source_lines, node.lineno, node.end_lineno)
            chunks.append(CodeChunk(
                file_path=str(file_path),
                chunk_type="function",
                name=node.name,
                code=code,
                start_line=node.lineno,
                end_line=node.end_lineno,
                docstring=_get_docstring(node),
            ))
            covered_lines.update(range(node.lineno, node.end_lineno + 1))

    module_chunks = chunk_module_level_code(source_lines, str(file_path), covered_lines)
    chunks.extend(module_chunks)

    return chunks


def chunk_directory(dir_path: str, max_class_lines: int = MAX_CLASS_LINES) -> list[CodeChunk]:
    """
    Recursively walk a directory and chunk every .py file found,
    skipping noise folders like venv, __pycache__, .git, etc.
    """
    all_chunks = []
    py_files = [
        f for f in Path(dir_path).rglob("*.py")
        if not any(excluded in f.parts for excluded in EXCLUDED_DIRS)
    ]

    print(f"Found {len(py_files)} Python file(s) to process.")

    for py_file in py_files:
        print(f"Processing: {py_file}")
        file_chunks = chunk_python_file(str(py_file), max_class_lines)
        all_chunks.extend(file_chunks)

    return all_chunks


def save_chunks(chunks: list[CodeChunk], output_dir: str = None, filename: str = None) -> str:
    output_dir = output_dir or str(CHUNKED_OUTPUT_DIR)
    filename = filename or CHUNKED_OUTPUT_FILE

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    file_path = out_path / filename
    data = [asdict(c) for c in chunks]

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    return str(file_path)



def load_chunks() -> list[CodeChunk] | None:
    """
    Load chunks from a JSON file.
    Returns a list of CodeChunk objects, or None if the file doesn't exist.
    """
    input_dir = str(CHUNKED_OUTPUT_DIR)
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

if __name__ == "__main__":
    # Quick manual debug run — uses default target dir from config.
    # For real usage, this will be called by pipeline.py with a dynamic path instead.
    chunks = chunk_directory(str(DEFAULT_TARGET_DIR))
    print(f"\nTotal chunks: {len(chunks)}")

    saved_path = save_chunks(chunks)
    print(f"Chunks saved to: {saved_path}")

    for i, c in enumerate(chunks[:5]):
        print(f"\n{'='*60}")
        print(f"Chunk {i+1}: [{c.chunk_type}] {c.name}")
        print(f"File: {c.file_path} (lines {c.start_line}-{c.end_line})")
        print(f"{'='*60}")
        print(c.code)