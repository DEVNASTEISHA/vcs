"""
RepoContext (frozen):
    vcs_dir   : Path
    objects   : ObjectStore
    index     : IndexStore
    blobs     : BlobWriter
    worktree  : WorkTreeReader
"""


# vcs/repo_context.py
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from index.index_store import IndexStore
from object.blob_writer import BlobWriter
from object.object_store import ObjectStore
from worktree.reader import WorkTreeReader


@dataclass(frozen=True)
class RepoContext:
    """Bundle of collaborators every command receives.

    All fields are protocols — `dispatch` is the only place that knows
    concrete implementations. Adding a new collaborator (e.g. RefStore)
    is a one-field change; existing commands ignore it.
    """
    vcs_dir:  Path
    objects:  ObjectStore
    index:    IndexStore
    blobs:    BlobWriter
    worktree: WorkTreeReader
