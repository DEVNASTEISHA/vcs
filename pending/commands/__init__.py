# commands/__init__.py
from __future__ import annotations

from pathlib import Path
from typing import TextIO

from errors.errors import ArgParseError
from commands.hash_object import (
    HashObjectArgs,
    parse_hash_object,
    run_hash_object,
)
from commands.cat_file import parse_cat_file, run_cat_file
from commands.commit_tree import parse_commit_tree, run_commit_tree

from object.object_store import DiskObjectStore
from vcs.find_vcs_dir import find_vcs_dir


_REGISTRY = {
    "hash-object": (parse_hash_object, run_hash_object),
    "cat-file": (parse_cat_file, run_cat_file),
    "commit-tree": (parse_commit_tree, run_commit_tree)
}


def dispatch(
    name: str,
    argv: list[str],
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    if name not in _REGISTRY:
        print(f"dispatch: unknown command: {name}", file=err)
        return 1

    parse, run = _REGISTRY[name]

    try:
        args = parse(argv)
    except ArgParseError as e:
        print(f"dispatch: {e}", file=err)
        return 1

    vcs = find_vcs_dir(Path.cwd())
    if vcs is None:
        print("dispatch: not a vcs repository (or any parent up to /)", file=err)
        return 1

    store = DiskObjectStore(vcs / "objects")
    return run(args, store, stdin, out, err)

