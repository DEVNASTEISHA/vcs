from __future__ import annotations

from object.object_store import ObjectStore
from object.objects import read_object
from object.tree_codec import decode_tree


def lookup_path(
    tree_oid: str, path: str, store: ObjectStore
) -> str | None:
    """Walk `path` inside tree `tree_oid`. Returns oid of the matched entry.

    - empty path or path "/" / "//" → returns tree_oid (root)
    - trailing "/" → result must be a tree, else None
    - missing component at any level → None
    - non-tree intermediate object → None

    Raises:
        ObjectNotFoundError  if an intermediate tree oid is absent
        ObjectCorruptError   if a tree body is malformed
        ValueError           if path contains NUL, ".", or ".."
    """
    if "\x00" in path:
        raise ValueError("path contains NUL")
    components = [c for c in path.split("/") if c]
    if any(c in (".", "..") for c in components):
        raise ValueError("path contains '.' or '..'")
    if not components:
        return tree_oid

    trailing_slash = path.endswith("/")
    current = tree_oid

    for name in components:
        obj = read_object(current, store)
        if obj.type != "tree":
            return None
        match = next(
            (e for e in decode_tree(obj.body) if e.name == name), None
        )
        if match is None:
            return None
        current = match.oid

    if trailing_slash:
        obj = read_object(current, store)
        if obj.type != "tree":
            return None
    return current


