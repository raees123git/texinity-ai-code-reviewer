from typing import Any

from app.config import BASE_DIR


def load_ceo_rules() -> str:
    """Read the current CEO rules from the project root."""
    rules_path = BASE_DIR / "ceo_rules.txt"
    if not rules_path.exists():
        raise FileNotFoundError(f"CEO rules file not found: {rules_path}")
    return rules_path.read_text(encoding="utf-8").strip()


def format_retrieved_chunks(retrieved_chunks: list[dict[str, Any]]) -> str:
    """Convert retrieved Chroma chunks into readable prompt context."""
    if not retrieved_chunks:
        return "No related source-code chunks were found in ChromaDB."

    formatted_chunks = []
    for index, chunk in enumerate(retrieved_chunks, start=1):
        metadata = chunk.get("metadata") or {}
        formatted_chunks.append(
            f"RELATED CHUNK {index}\n"
            f"File: {metadata.get('file_path', 'unknown')}\n"
            f"Lines: {metadata.get('start_line', '?')}-{metadata.get('end_line', '?')}\n"
            f"Code:\n{chunk.get('document', '')}"
        )
    return "\n\n".join(formatted_chunks)


def build_review_prompt(
    diff_code: str,
    retrieved_chunks: list[dict[str, Any]],
) -> str:
    """Build the code-review prompt from the diff, related code, and CEO rules."""
    ceo_rules = load_ceo_rules()
    related_code = format_retrieved_chunks(retrieved_chunks)

    return f"""You are a senior Python code reviewer.

Review the incoming GitHub diff against the related source code retrieved from ChromaDB.
Analyze:
- architecture and compatibility with the existing code
- correctness, undefined or invalid variables, and broken references
- edge cases, error handling, security, and performance
- compliance with every CEO rule

CEO RULES:
{ceo_rules}

RELATED SOURCE CODE:
{related_code}

INCOMING DIFF:
{diff_code}

Return JSON only in this format:
{{
  "verdict": "PASS" or "FAIL",
  "summary": "short overall assessment",
  "architecture_analysis": ["observation"],
  "issues": [
    {{
      "severity": "critical|high|medium|low",
      "file": "file path or unknown",
      "line": "line number or unknown",
      "problem": "what is wrong",
      "suggestion": "how to fix it",
      "ceo_rule": "violated rule or null"
    }}
  ],
  "ceo_rule_compliance": [
    {{"rule": "rule text", "status": "PASS|FAIL|NOT_APPLICABLE", "reason": "explanation"}}
  ]
}}

Use FAIL if there is a confirmed CEO-rule violation or a critical, high, or medium issue.
Use PASS only when the diff is safe and acceptable. Do not invent problems unsupported by
the diff or related code.

"""
