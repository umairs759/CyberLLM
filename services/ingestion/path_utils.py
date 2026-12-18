"""
Safe path resolution utilities ensuring all file operations remain
strictly inside the authorized CyberGPT project directory.
"""

from pathlib import Path
from typing import Union

PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]


class PathEscapeError(ValueError):
    """Raised when a path attempts to escape the authorized project root."""


def resolve_safe_path(
    target: Union[str, Path],
    base_dir: Path = PROJECT_ROOT,
    must_exist: bool = False,
) -> Path:
    """Resolve `target` relative to `base_dir` and verify containment within `PROJECT_ROOT`.

    Rejects null bytes, `..` escapes, and symlinks pointing outside `PROJECT_ROOT`.
    """
    if target is None or str(target).strip() == "":
        raise PathEscapeError("Empty path is not allowed.")

    raw = str(target)
    if "\x00" in raw:
        raise PathEscapeError("Null byte in path is not allowed.")

    root_resolved = PROJECT_ROOT.resolve()
    base_resolved = base_dir.resolve()

    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = base_resolved / candidate

    resolved = candidate.resolve()

    try:
        resolved.relative_to(root_resolved)
    except ValueError as exc:
        raise PathEscapeError(
            f"Path '{raw}' escapes authorized project root."
        ) from exc

    if must_exist and not resolved.exists():
        raise FileNotFoundError(f"Path does not exist: {resolved.relative_to(root_resolved)}")

    return resolved
