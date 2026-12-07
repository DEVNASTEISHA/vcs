"""
ABSTRACTION

WalkOptions (frozen):
    max_count : int | None = None
    skip      : int        = 0
    reverse   : bool       = False

CommitWalker(reader: CommitReader):
    walk(start_oid: str, options: WalkOptions | None = None) -> list[str]

DESCRIPTION

Linear commit history traversal over a `CommitReader`. Follows each
commit's parent pointer from `start_oid` back to the root commit,
applying skip, max-count, and reverse ordering.

Pure traversal logic: no I/O, no ref resolution, no CLI formatting.
"""

# object/commit_walker.py
from __future__ import annotations

from dataclasses import dataclass

from errors.errors import ObjectCorruptError
from object.commit_reader import CommitReader


@dataclass(frozen=True)
class WalkOptions:
    max_count: int | None = None
    skip: int = 0
    reverse: bool = False


class CommitWalker:
    def __init__(self, reader: CommitReader) -> None:
        self._reader = reader

    def walk(
        self,
        start_oid: str,
        options: WalkOptions | None = None,
    ) -> list[str]:
        opts = options if options is not None else WalkOptions()
        if opts.skip < 0:
            raise ValueError(f"commit_walker: skip must be >= 0, got {opts.skip}")
        if opts.max_count is not None and opts.max_count < 0:
            raise ValueError(
                f"commit_walker: max_count must be >= 0, got {opts.max_count}"
            )

        seen: set[str] = set()
        result: list[str] = []
        skipped = 0
        current: str | None = start_oid

        while current is not None:
            if current in seen:
                raise ObjectCorruptError(current, "commit parent cycle detected")
            seen.add(current)

            commit = self._reader.read_commit(current)

            if opts.max_count == 0:
                return []

            if skipped < opts.skip:
                skipped += 1
            else:
                result.append(commit.oid)
                if opts.max_count is not None and len(result) >= opts.max_count:
                    break

            current = commit.parents[0] if commit.parents else None

        if opts.reverse:
            result.reverse()
        return result