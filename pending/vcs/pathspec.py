"""Shared pathspec helpers for reset and restore.

Pure functions; no state. Exact-match only — no globs, no '.'/'..' escaping.
"""
from __future__ import annotations

from pathlib import Path

from errors.errors import ArgParseError
from vcs.cli_paths import normalize_relative_path


def matches_path(path: str, pathspecs: list[str]) -> bool:
    """True iff `path` equals some spec, or is under a directory spec."""
    for spec in pathspecs:
        if path == spec or path.startswith(spec + "/"):
            return True
    return False


def read_pathspecs_from_file(file_path: str) -> list[str]:
    """LF-separated. Empty lines skipped. Each line normalized.

    Raises:
        OSError           file read failure
        ArgParseError     a line is not a valid relative path
    """
    raw = Path(file_path).read_text()
    specs: list[str] = []
    for line in raw.split("\n"):
        if not line:
            continue
        specs.append(normalize_relative_path(line))
    return specs


