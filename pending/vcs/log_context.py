"""
DESCRIPTION

`LogContext` is the bundle of collaborators `log` needs:
- `rev_list`  : `RevListContext` to delegate history walking to `rev-list`.
- `commits`   : `CommitReader` to decode commit metadata and messages.
- `resolver`  : `RevisionLookup` to resolve `<revision>` expressions (e.g. `HEAD~1`).
- `diff_tree` : `DiffTreeContext` to render `-p` patches via `diff-tree`.
"""

# vcs/log_context.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from object.commit_reader import CommitReader
from vcs.diff_tree_context import DiffTreeContext
from vcs.rev_list_context import RevListContext


class RevisionLookup(Protocol):
    def resolve(self, expr: str) -> str: ...


@dataclass(frozen=True)
class LogContext:
    rev_list: RevListContext
    commits: CommitReader
    resolver: RevisionLookup
    diff_tree: DiffTreeContext
