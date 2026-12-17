"""
DESCRIPTION

`DiffContext` is the bundle of sub-contexts `diff` delegates to:
- `diff_files` : Index vs. Worktree (`vcs diff`).
- `diff_index` : Tree/Commit vs. Index or Worktree (`vcs diff --cached` / `vcs diff <rev>`).
- `diff_tree`  : Tree/Commit vs. Tree/Commit (`vcs diff <rev1> <rev2>`).
- `refs`       : `RefLookup` to detect unborn `HEAD` for `vcs diff --cached`.
"""

# vcs/diff_context.py
from __future__ import annotations

from dataclasses import dataclass

from refs.ref_lookup import RefLookup
from vcs.diff_files_context import DiffFilesContext
from vcs.diff_index_context import DiffIndexContext
from vcs.diff_tree_context import DiffTreeContext


@dataclass(frozen=True)
class DiffContext:
    diff_files: DiffFilesContext
    diff_index: DiffIndexContext
    diff_tree: DiffTreeContext
    refs: RefLookup
