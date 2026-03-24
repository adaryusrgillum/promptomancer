"""Utility functions for Promptomancer."""
import os
import json
from pathlib import Path
from typing import Any

import typer


def get_config_dir() -> Path:
    """Get the configuration directory for Promptomancer."""
    config_dir = Path.home() / ".promptomancer"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir


def get_history_db_path() -> Path:
    """Get the path to the history database."""
    return get_config_dir() / "history_db"


def get_profile_path() -> Path:
    """Get the path to the user profile."""
    return get_config_dir() / "profile.json"


def load_json_file(path: Path) -> dict[str, Any]:
    """Load JSON file, return empty dict if not exists."""
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json_file(path: Path, data: dict[str, Any]) -> None:
    """Save data to JSON file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def get_file_extension(filepath: str) -> str:
    """Get file extension."""
    return Path(filepath).suffix.lower()


def is_code_file(filepath: str) -> bool:
    """Check if file is a code file we should analyze."""
    code_extensions = {
        ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".cpp", ".c", ".h",
        ".hpp", ".go", ".rs", ".rb", ".php", ".swift", ".kt", ".scala",
        ".r", ".m", ".mm", ".cs", ".fs", ".fsx", ".fsi", ".erl", ".ex",
        ".exs", ".clj", ".cljs", ".edn", ".hs", ".lhs", ".jl", ".lua",
        ".pl", ".pm", ".t", ".sh", ".bash", ".zsh", ".ps1", ".psm1",
        ".sql", ".html", ".css", ".scss", ".sass", ".less", ".vue",
        ".svelte", ".astro", ".json", ".yaml", ".yml", ".toml", ".ini",
        ".cfg", ".conf", ".config", ".md", ".rst", ".txt"
    }
    return get_file_extension(filepath) in code_extensions


def truncate_text(text: str, max_length: int = 500) -> str:
    """Truncate text to max length."""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."


def format_prompt_for_display(prompt: str, width: int = 80) -> str:
    """Format prompt for terminal display."""
    lines = []
    current_line = ""
    
    for word in prompt.split():
        if len(current_line) + len(word) + 1 <= width:
            current_line += " " + word if current_line else word
        else:
            if current_line:
                lines.append(current_line)
            current_line = word
    
    if current_line:
        lines.append(current_line)
    
    return "\n".join(lines)


def calculate_effectiveness_score(prompt: str, metrics: dict[str, Any] | None = None) -> float:
    """Calculate a predicted effectiveness score for a prompt."""
    score = 50.0  # Base score
    
    # Length factors
    word_count = len(prompt.split())
    if 20 <= word_count <= 100:
        score += 15
    elif 10 <= word_count < 20:
        score += 5
    elif word_count > 150:
        score -= 10
    
    # Structure factors
    if "#" in prompt or "##" in prompt:
        score += 10  # Has markdown headers
    if "- " in prompt or "* " in prompt:
        score += 5   # Has bullet points
    if "1." in prompt or "2." in prompt:
        score += 5   # Has numbered lists
    
    # Context indicators
    context_words = ["context", "background", "purpose", "goal", "objective"]
    for word in context_words:
        if word in prompt.lower():
            score += 3
            break
    
    # Output format indicators
    format_words = ["output", "format", "structure", "json", "markdown"]
    for word in format_words:
        if word in prompt.lower():
            score += 3
            break
    
    # Examples indicators
    example_words = ["example", "for instance", "e.g.", "such as"]
    for word in example_words:
        if word in prompt.lower():
            score += 5
            break
    
    # Constraints
    constraint_words = ["must", "should", "avoid", "don't", "never"]
    for word in constraint_words:
        if word in prompt.lower():
            score += 2
    
    # Apply metrics if provided
    if metrics:
        if metrics.get("used_before"):
            score += metrics.get("success_rate", 0) * 0.3
        if metrics.get("is_favorite"):
            score += 5
    
    return min(100, max(0, score))
