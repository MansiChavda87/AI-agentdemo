from pathlib import Path

from app.core.exceptions import ValidationAppError


def ensure_workspace_path(root: Path, candidate: Path) -> Path:
    resolved = candidate.resolve()
    if ".." in candidate.parts:
        raise ValidationAppError("INVALID_PATH", "Path traversal is not allowed.")
    if root not in resolved.parents and resolved != root:
        raise ValidationAppError("INVALID_PATH", "Path is outside the configured workspace.")
    return resolved
