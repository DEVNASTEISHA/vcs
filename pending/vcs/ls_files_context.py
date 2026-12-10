"""
DESCRIPTION

`LsFilesContext` is the bundle of protocols `ls-files` needs:
- `index`  : `IndexStore` to load the current index (via `IndexManager`).
- `walker` : `WorkTreeWalker` to enumerate worktree files for `--others`.
"""

# vcs/ls_files_context.py
from __future__ import annotations

from dataclasses import dataclass

from index.index_store import IndexStore
from index.ls_files import WorkTreeWalker


@dataclass(frozen=True)
class LsFilesContext:
    index: IndexStore
    walker: WorkTreeWalker
