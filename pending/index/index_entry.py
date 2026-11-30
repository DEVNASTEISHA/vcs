"""
`IndexEntry` is a single row of the index, the in-memory shape
+ of what gets written to .vcs/index.

It depends on FsStat and carries the POSIX-relative `path` string,
`oid` (40-hex blob id), `mode` (git-style octal), `stat` (the `FsStat`
+ captured at stage time).
"""

from __future__ import annotations

from dataclasses import dataclass

from worktree.fs_stat import FsStat


EMPTY_STAT = FsStat(0, 0, 0, 0, 0, 0, 0, 0, 0, 0)


@dataclass(frozen=True)
class IndexEntry:
    """
    One row of the index.

    - path  : POSIX-style, relative to the worktree root
    - oid   : 40-hex string; identity of the blob in the object store
    - mode  : git-style octal (0o100644, 0o100755, 0o120000, 0o040000)
    - stat  : the FsStat captured at the time the entry was staged

    No validation is done here. Codec handles.
    """

    path:   str
    oid:    str
    mode:   int
    stat:   FsStat


