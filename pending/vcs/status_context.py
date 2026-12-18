"""
DESCRIPTION

`StatusContext` is the bundle of sub-contexts `status` composes over:
- `update_index` : refresh stat metadata (`update-index --refresh`).
- `diff_index`   : staged changes vs. `HEAD` (`diff-index --cached HEAD`).
- `diff_files`   : unstaged changes (`diff-files`).
- `ls_files`     : untracked files (`ls-files --others`) and unborn staged files.
- `refs`         : `RefLookup` to check whether `HEAD` is unborn.
- `head`         : `HeadTargetReader` to display the current branch name.
"""

# vcs/status_context.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from refs.ref_lookup import RefLookup
from vcs.diff_files_context import DiffFilesContext
from vcs.diff_index_context import DiffIndexContext
from vcs.ls_files_context import LsFilesContext
from vcs.update_index_context import UpdateIndexContext


class HeadTargetReader(Protocol):
    def read_target(self) -> str: ...


@dataclass(frozen=True)
class StatusContext:
    update_index: UpdateIndexContext
    diff_files: DiffFilesContext
    diff_index: DiffIndexContext
    ls_files: LsFilesContext
    refs: RefLookup
    head: HeadTargetReader
