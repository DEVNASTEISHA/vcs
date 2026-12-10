"""
ABSTRACTION

DiffOutputOptions:
    format_mode : str  = "raw"    # "raw" | "patch" | "name-only" | "name-status"
    quiet       : bool = False
    exit_code   : bool = False
    nul         : bool = False
    unified     : int  = 3

try_parse_output_flag(argv, idx, opts, cmd) -> int | None
normalize_diff_pathspec(raw, cmd) -> str
select_formatter(opts, left_content, right_content) -> DiffFormatter
compute_exit_code(opts, records) -> int

DESCRIPTION

Shared CLI flag parsing, pathspec normalization, formatter selection,
and exit-code policy for `diff-files`, `diff-index`, and `diff-tree`.
"""

# diff/cli.py
from __future__ import annotations

from dataclasses import dataclass

from diff.engine import ContentSource, DiffRecord
from diff.formatters import (
    DiffFormatter,
    NameOnlyFormatter,
    NameStatusFormatter,
    PatchFormatter,
    QuietFormatter,
    RawFormatter,
)
from errors.errors import ArgParseError


@dataclass
class DiffOutputOptions:
    format_mode: str = "raw"
    quiet: bool = False
    exit_code: bool = False
    nul: bool = False
    unified: int = 3


def try_parse_output_flag(
    argv: list[str],
    idx: int,
    opts: DiffOutputOptions,
    cmd: str,
) -> int | None:
    token = argv[idx]

    if token in ("-p", "-u", "--patch"):
        opts.format_mode = "patch"
        return idx + 1

    if token == "--raw":
        opts.format_mode = "raw"
        return idx + 1

    if token == "--name-only":
        opts.format_mode = "name-only"
        return idx + 1

    if token == "--name-status":
        opts.format_mode = "name-status"
        return idx + 1

    if token == "--quiet":
        opts.quiet = True
        opts.exit_code = True
        return idx + 1

    if token == "--exit-code":
        opts.exit_code = True
        return idx + 1

    if token == "-z":
        opts.nul = True
        return idx + 1

    if token in ("-U", "--unified"):
        if idx + 1 >= len(argv):
            raise ArgParseError(f"{cmd}: missing value for {token}")
        opts.unified = _parse_non_negative_int(cmd, token, argv[idx + 1])
        return idx + 2

    if token.startswith("--unified="):
        opts.unified = _parse_non_negative_int(
            cmd, "--unified", token[len("--unified=") :]
        )
        return idx + 1

    if token.startswith("-U") and len(token) > 2:
        opts.unified = _parse_non_negative_int(cmd, "-U", token[2:])
        return idx + 1

    return None


def _parse_non_negative_int(cmd: str, flag: str, raw: str) -> int:
    try:
        value = int(raw)
    except ValueError:
        raise ArgParseError(
            f"{cmd}: {flag} expects a non-negative integer, got {raw!r}"
        ) from None
    if value < 0:
        raise ArgParseError(f"{cmd}: {flag} must be >= 0, got {value}")
    return value


def normalize_diff_pathspec(raw: str, cmd: str) -> str:
    if not raw:
        raise ArgParseError(f"{cmd}: empty pathspec")
    if raw.startswith("/"):
        raise ArgParseError(f"{cmd}: pathspec must be relative: {raw!r}")
    if "\x00" in raw:
        raise ArgParseError(f"{cmd}: pathspec contains NUL")

    parts: list[str] = []
    for part in raw.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            raise ArgParseError(f"{cmd}: pathspec escapes worktree: {raw!r}")
        parts.append(part)
    return "/".join(parts)


def select_formatter(
    opts: DiffOutputOptions,
    left_content: ContentSource,
    right_content: ContentSource,
) -> DiffFormatter:
    if opts.quiet:
        return QuietFormatter()

    term = "\0" if opts.nul else "\n"
    if opts.format_mode == "patch":
        return PatchFormatter(left_content, right_content, context_lines=opts.unified)
    if opts.format_mode == "name-only":
        return NameOnlyFormatter(term)
    if opts.format_mode == "name-status":
        return NameStatusFormatter(term)
    return RawFormatter(term)


def compute_exit_code(opts: DiffOutputOptions, records: list[DiffRecord]) -> int:
    if (opts.exit_code or opts.quiet) and records:
        return 1
    return 0
