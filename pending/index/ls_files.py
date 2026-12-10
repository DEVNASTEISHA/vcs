"""
ABSTRACTION

WorkTreeWalker (Protocol):
    iter_files(under: str = "") -> Iterator[WalkEntry]

ListedFile (frozen):
    path  : str
    mode  : int | None = None
    oid   : str | None = None
    stage : int | None = None

LsFilesOptions (frozen):
    cached    : bool = True
    others    : bool = False
    pathspecs : tuple[str, ...] = ()

LsFilesQuery(index: Index, walker: WorkTreeWalker):
    list_files(options: LsFilesOptions) -> list[ListedFile]

DESCRIPTION

Pure listing query over an in-memory `Index` and a `WorkTreeWalker`
protocol. Collects tracked (`--cached`) and/or untracked (`--others`)
files filtered by optional pathspecs, returning deterministically sorted
`ListedFile` records.

No CLI parsing, no output formatting, no direct filesystem calls.
"""

# index/ls_files.py
from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
import fnmatch
from typing import Protocol

from index.index import Index
from worktree.walker import WalkEntry


class WorkTreeWalker(Protocol):
    def iter_files(self, under: str = "") -> Iterator[WalkEntry]: ...


@dataclass(frozen=True)
class ListedFile:
    path: str
    mode: int | None = None
    oid: str | None = None
    stage: int | None = None


@dataclass(frozen=True)
class LsFilesOptions:
    cached: bool = True
    others: bool = False
    pathspecs: tuple[str, ...] = ()


class PathspecMatcher:
    """Matches worktree-relative POSIX paths against normalized pathspecs."""

    def __init__(self, pathspecs: Iterable[str]) -> None:
        self._specs = tuple(pathspecs)

    def matches(self, path: str) -> bool:
        if not self._specs:
            return True
        return any(_match_single(path, spec) for spec in self._specs)

    @property
    def specs(self) -> tuple[str, ...]:
        return self._specs


def _has_glob(spec: str) -> bool:
    return any(ch in spec for ch in ("*", "?", "["))


def _match_single(path: str, spec: str) -> bool:
    if spec == "":
        return True
    if _has_glob(spec):
        return fnmatch.fnmatchcase(path, spec)
    return path == spec or path.startswith(spec + "/")


class LsFilesQuery:
    def __init__(self, index: Index, walker: WorkTreeWalker) -> None:
        self._index = index
        self._walker = walker

    def list_files(self, options: LsFilesOptions) -> list[ListedFile]:
        matcher = PathspecMatcher(options.pathspecs)
        results: list[ListedFile] = []

        if options.cached:
            results.extend(self._collect_cached(matcher))

        if options.others:
            results.extend(self._collect_others(matcher))

        results.sort(key=lambda item: item.path)
        return results

    def _collect_cached(self, matcher: PathspecMatcher) -> Iterator[ListedFile]:
        for entry in self._index.entries():
            if matcher.matches(entry.path):
                yield ListedFile(
                    path=entry.path,
                    mode=entry.mode,
                    oid=entry.oid,
                    stage=0,
                )

    def _collect_others(self, matcher: PathspecMatcher) -> Iterator[ListedFile]:
        specs = matcher.specs
        if not specs or any(s == "" or _has_glob(s) for s in specs):
            roots: tuple[str, ...] = ("",)
        else:
            roots = specs

        seen: set[str] = set()
        for root in roots:
            for walk_entry in self._walker.iter_files(root):
                if walk_entry.kind != "file":
                    continue
                path = walk_entry.path
                if path in seen or self._index.contains(path):
                    continue
                if not matcher.matches(path):
                    continue
                seen.add(path)
                yield ListedFile(path=path)
