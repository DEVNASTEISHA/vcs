"""Shared pathspec helpers for add, commit, reset, restore.

Pure functions; no state. Exact-match only — no globs, no '.'/'..' escaping.
"""
from __future__ import annotations

from pathlib import Path
from typing import TextIO

from errors.errors import ArgParseError
from vcs.cli_paths import normalize_relative_path


def matches_path(path: str, pathspecs: list[str]) -> bool:
    """True iff `path` equals some spec, or is under a directory spec."""
    for spec in pathspecs:
        if path == spec or path.startswith(spec + "/"):
            return True
    return False


def normalize_pathspec(raw: str, caller: str) -> str:
    """Glob-free, non-escaping path normalization.

    - "." / "./" → "." (whole worktree sentinel)
    - otherwise normalize_relative_path

    Raises:
        ArgParseError  glob metachar, absolute path, empty, or '..' escape
    """
    if any(c in raw for c in "*?["):
        raise ArgParseError(f"{caller}: glob patterns not supported: {raw!r}")
    if raw in (".", "./"):
        return "."
    return normalize_relative_path(raw)


def read_pathspecs_from_file(
    file_path: str,
    caller: str = "pathspec",
    stdin: TextIO | None = None,
) -> list[str]:
    """Read LF/CRLF-separated pathspecs. Empty lines skipped. Each normalized.

    file_path == "-" → reads from `stdin` (required).

    Raises:
        OSError           file read failure
        ArgParseError     bad line, or '-' with stdin=None
    """
    if file_path == "-":
        if stdin is None:
            raise ArgParseError(f"{caller}: --pathspec-from-file='-' requires stdin")
        raw = stdin.read()
    else:
        raw = Path(file_path).read_text()
    specs: list[str] = []
    for line in raw.split("\n"):
        if line.endswith("\r"):
            line = line[:-1]
        if not line:
            continue
        specs.append(normalize_pathspec(line, caller))
    return specs

