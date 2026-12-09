from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from vcs.update_index_context import UpdateIndexContext


@dataclass(frozen=True)
class AddContext:
    update_index: UpdateIndexContext   # index + blobs + worktree
    root:         Path                 # walker root; == vcs_dir.parent


