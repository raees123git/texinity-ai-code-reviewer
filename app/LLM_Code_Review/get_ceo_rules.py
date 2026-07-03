from app.config import BASE_DIR


def load_ceo_rules() -> str:
    """Read the current CEO rules from the project root."""
    rules_path = BASE_DIR / "ceo_rules.txt"
    if not rules_path.exists():
        raise FileNotFoundError(f"CEO rules file not found: {rules_path}")
    return rules_path.read_text(encoding="utf-8").strip()