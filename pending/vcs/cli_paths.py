from __future__ import annotations

from collections.abc import Iterator
from typing import TextIO

from errors.errors import ArgParseError


def normalize_relative_path(raw: str) -> str:
    if not raw:
        raise ArgParseError("empty path")
    if raw.startswith("/"):
        raise ArgParseError(f"path must be relative: {raw!r}")
    if "\x00" in raw:
        raise ArgParseError("path contains NUL")
    parts: list[str] = []
    for part in raw.split("/"):
        if part == "" or part == ".":
            continue
        if part == "..":
            raise ArgParseError(f"path escapes worktree: {raw!r}")
        parts.append(part)
    if not parts:
        raise ArgParseError(f"path normalizes to empty: {raw!r}")
    return "/".join(parts)


def iter_stdin_lines(stdin: TextIO, nul: bool) -> Iterator[str]:
    if nul:
        raw = stdin.buffer.read().decode("utf-8", errors="surrogateescape")
        for piece in raw.split("\0"):
            if piece:
                yield piece
    else:
        for line in stdin:
            line = line.rstrip("\n")
            if line:
                yield line

