# commands/update_index.py
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import TextIO

from errors.errors import (
    ArgParseError,
    IndexCorruptError,
    IndexInfoParseError,
)
from index import index_codec
from index.index_manager import IndexManager
from index.sources import FileArgsSource, IndexInfoSource, RefreshSource
from vcs.update_index_context import UpdateIndexContext
from vcs.cli_paths import iter_stdin_lines, normalize_relative_path


# ---- args ------------------------------------------------------------------

@dataclass
class UpdateIndexArgs:
    add: bool = False
    remove: bool = False
    force_remove: bool = False
    stdin: bool = False
    nul: bool = False
    index_info: bool = False
    verbose: bool = False
    refresh: bool = False
    show_index_version: bool = False
    chmod: bool | None = None
    paths: list[str] = field(default_factory=list)

    def validate(self) -> str | None:
        if self.show_index_version:
            if self.paths or self.stdin or self.index_info or self.refresh:
                return "--show-index-version must be used alone"
            return None

        active = [
            name for name, on in (
                ("--stdin",      self.stdin),
                ("--index-info", self.index_info),
                ("--refresh",    self.refresh),
            ) if on
        ]
        if len(active) > 1:
            return f"cannot combine {' with '.join(active)}"
        if self.paths and (self.stdin or self.index_info):
            return "path arguments cannot be combined with --stdin or --index-info"
        if not (self.paths or active):
            return "nothing to do (no paths, --stdin, --index-info, or --refresh)"
        if self.nul and not (self.stdin or self.index_info):
            return "-z requires --stdin or --index-info"
        return None


# ---- parser ----------------------------------------------------------------

_NO_VALUE_FLAGS = {
    "--add":                "add",
    "--remove":             "remove",
    "--force-remove":       "force_remove",
    "--stdin":              "stdin",
    "-z":                   "nul",
    "--index-info":         "index_info",
    "--verbose":            "verbose",
    "--refresh":            "refresh",
    "--show-index-version": "show_index_version",
}


def parse_update_index(argv: list[str]) -> UpdateIndexArgs:
    args = UpdateIndexArgs()
    i = 0
    seen_dashdash = False

    while i < len(argv):
        token = argv[i]

        if seen_dashdash:
            args.paths.append(normalize_relative_path(token))
            i += 1
            continue

        if token == "--":
            seen_dashdash = True
            i += 1
            continue

        if token in _NO_VALUE_FLAGS:
            setattr(args, _NO_VALUE_FLAGS[token], True)
            i += 1
            continue

        if token == "--chmod=+x":
            args.chmod = True
            i += 1
            continue

        if token == "--chmod=-x":
            args.chmod = False
            i += 1
            continue

        if token.startswith("--chmod="):
            raise ArgParseError(f"update-index: bad --chmod value: {token}")

        if token.startswith("-"):
            raise ArgParseError(f"update-index: unknown flag: {token}")

        args.paths.append(normalize_relative_path(token))
        i += 1

    return args


def normalize_relative_path(raw: str) -> str:
    if not raw:
        raise ArgParseError("update-index: empty path")
    if raw.startswith("/"):
        raise ArgParseError(f"update-index: path must be relative: {raw!r}")
    if "\x00" in raw:
        raise ArgParseError("update-index: path contains NUL")
    parts: list[str] = []
    for part in raw.split("/"):
        if part == "" or part == ".":
            continue
        if part == "..":
            raise ArgParseError(f"update-index: path escapes worktree: {raw!r}")
        parts.append(part)
    if not parts:
        raise ArgParseError(f"update-index: path normalizes to empty: {raw!r}")
    return "/".join(parts)


# ---- run -------------------------------------------------------------------

def run_update_index(
    args: UpdateIndexArgs,
    ctx: UpdateIndexContext,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    if args.show_index_version:
        print(index_codec.VERSION, file=out)
        return 0

    error = args.validate()
    if error:
        print(f"update-index: {error}", file=err)
        return 1

    try:
        idx = IndexManager(ctx.index).load()
    except IndexCorruptError as e:
        print(f"update-index: {e}", file=err)
        return 1

    try:
        source = _build_source(args, ctx, stdin)
        for m in source.mutations(idx):
            msg = m.apply(idx)
            if args.verbose and msg:
                print(msg, file=out)
    except (IndexInfoParseError, ArgParseError) as e:
        print(f"update-index: {e}", file=err)
        return 1
    except OSError as e:
        print(f"update-index: {e}", file=err)
        return 1

    try:
        IndexManager(ctx.index).save(idx)
    except OSError as e:
        print(f"update-index: {e}", file=err)
        return 1
    return 0


def _build_source(args, ctx, stdin):
    if args.index_info:
        return IndexInfoSource(iter_stdin_lines(stdin, args.nul))
    if args.stdin:
        paths = [normalize_relative_path(p) for p in iter_stdin_lines(stdin, args.nul)]
        return FileArgsSource(
            paths, args.add, args.remove, args.force_remove,
            args.chmod, ctx.worktree, ctx.blobs,
        )
    if args.refresh:
        return RefreshSource(args.paths or None, ctx.worktree)
    return FileArgsSource(
        args.paths, args.add, args.remove, args.force_remove,
        args.chmod, ctx.worktree, ctx.blobs,
    )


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


