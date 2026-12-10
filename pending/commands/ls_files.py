# commands/ls_files.py
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, TextIO

from errors.errors import ArgParseError, IndexCorruptError
from index.index_manager import IndexManager
from index.ls_files import ListedFile, LsFilesOptions, LsFilesQuery
from vcs.ls_files_context import LsFilesContext


# ---- args ------------------------------------------------------------------

@dataclass
class LsFilesArgs:
    cached: bool = False
    others: bool = False
    stage: bool = False
    nul: bool = False
    pathspecs: list[str] = field(default_factory=list)

    @property
    def effective_cached(self) -> bool:
        return self.cached or not self.others


# ---- parser ----------------------------------------------------------------

_LONG_FLAGS = {
    "--cached": "cached",
    "--others": "others",
    "--stage":  "stage",
}

_SHORT_FLAGS = {
    "c": "cached",
    "o": "others",
    "s": "stage",
    "z": "nul",
}


def parse_ls_files(argv: list[str]) -> LsFilesArgs:
    args = LsFilesArgs()
    seen_dashdash = False

    for token in argv:
        if seen_dashdash:
            args.pathspecs.append(_normalize_pathspec(token))
            continue

        if token == "--":
            seen_dashdash = True
            continue

        if token in _LONG_FLAGS:
            setattr(args, _LONG_FLAGS[token], True)
            continue

        if token.startswith("--"):
            raise ArgParseError(f"ls-files: unknown flag: {token}")

        if token.startswith("-") and len(token) > 1:
            for ch in token[1:]:
                attr = _SHORT_FLAGS.get(ch)
                if attr is None:
                    raise ArgParseError(f"ls-files: unknown flag: -{ch}")
                setattr(args, attr, True)
            continue

        args.pathspecs.append(_normalize_pathspec(token))

    return args


def _normalize_pathspec(raw: str) -> str:
    if not raw:
        raise ArgParseError("ls-files: empty pathspec")
    if raw.startswith("/"):
        raise ArgParseError(f"ls-files: pathspec must be relative: {raw!r}")
    if "\x00" in raw:
        raise ArgParseError("ls-files: pathspec contains NUL")

    parts: list[str] = []
    for part in raw.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            raise ArgParseError(f"ls-files: pathspec escapes worktree: {raw!r}")
        parts.append(part)
    return "/".join(parts)


# ---- formatting (OCP) ------------------------------------------------------

class LsFilesFormatter(Protocol):
    def format(self, items: list[ListedFile], out: TextIO) -> None: ...


class PathFormatter:
    def __init__(self, terminator: str) -> None:
        self._term = terminator

    def format(self, items: list[ListedFile], out: TextIO) -> None:
        for item in items:
            out.write(f"{item.path}{self._term}")


class StageFormatter:
    def __init__(self, terminator: str) -> None:
        self._term = terminator

    def format(self, items: list[ListedFile], out: TextIO) -> None:
        for item in items:
            if item.oid is not None and item.mode is not None:
                out.write(
                    f"{item.mode:06o} {item.oid} {item.stage}\t{item.path}{self._term}"
                )
            else:
                out.write(f"{item.path}{self._term}")


def _select_formatter(args: LsFilesArgs) -> LsFilesFormatter:
    term = "\0" if args.nul else "\n"
    if args.stage:
        return StageFormatter(term)
    return PathFormatter(term)


# ---- run -------------------------------------------------------------------

def run_ls_files(
    args: LsFilesArgs,
    ctx: LsFilesContext,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    try:
        idx = IndexManager(ctx.index).load()
    except IndexCorruptError as e:
        print(f"ls-files: {e}", file=err)
        return 1

    options = LsFilesOptions(
        cached=args.effective_cached,
        others=args.others,
        pathspecs=tuple(args.pathspecs),
    )

    try:
        items = LsFilesQuery(idx, ctx.walker).list_files(options)
    except (ArgParseError, OSError) as e:
        print(f"ls-files: {e}", file=err)
        return 1

    _select_formatter(args).format(items, out)
    return 0
