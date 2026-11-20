from __future__ import annotations

import os
import tempfile
import zlib
from pathlib import Path
from typing import Protocol
from collections.abc import Iterator

from object.object_codec import produce_oid, encode_object, decode_object, is_valid_oid

""" 
Contract:
    - Objects are content-addressed using the oid. Oid is the SHA-1
      of the encoded store ('header'+'body'), so writes are idempotent.
    - Exists(oid): checks where the object lives.
    - Write(oid, store): persists the encoded object under the given oid.
    - Read(oid): "give me back the encoded object!", returns the raw
      `header + body`, parsing it into `(type, content)` is a separate concern.

in short, this protocol is a **storage seam**, one small interface that isolates
all filesystem/compression format details deom the rest of the system (eg 
`hash-object`, `add`, `commit-tree`, `write-tree` etc rely on this protocol).
"""
class ObjectStore(Protocol):
    def exists(self, oid: str) -> bool: ...
    def write(self, oid: str, store: bytes) -> None: ...
    def read(self, oid: str) -> bytes: ...
    def scan(self, prefix: str) -> Iterator[str]: ...

class DiskObjectStore:
    def __init__(self, dot_vcs_objects_dir: Path) -> None:
        self._objects = Path(dot_vcs_objects_dir)

    def exists(self, oid: str) -> bool:
        return self._path(oid).is_file()

    def write(self, oid: str, store: bytes) -> None:
        path = self._path(oid)
        if path.is_file():
            return # return if the file exists

        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix="tmp_obj_")

        try: # Start atomic writing
            with os.fdopen(fd, "wb") as f:
                f.write(zlib.compress(store))
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, path)
        except BaseException:
            try:
                os.unlink(tmp)
            except FileNotFoundError:
                pass
            raise

    def read(self, oid: str) -> bytes:
        return zlib.decompress(self._path(oid).read_bytes())

    def _path(self, oid: str) -> Path:
        if not is_valid_oid(oid):
            raise ValueError(f"bad oid: {oid!r}")
        return self._objects / oid[:2] / oid[2:]

    def scan(self, prefix: str) -> Iterator[str]:
        if len(prefix) < 2:
            raise ValueError("scan: prefix must be at least 2 characters")
        shard = prefix[:2]
        subdir = self._objects / shard
        if not subdir.is_dir():
            return
        for entry in subdir.iterdir():
            if not entry.is_file():
                continue
            oid = shard + entry.name
            if oid.startswith(prefix):
                yield oid


def hash_and_maybe_store(
    data: bytes, object_type: str, write: bool, object_store: ObjectStore
) -> str:
    encoded = encode_object(data, object_type)
    oid = produce_oid(encoded)
    if write:
        object_store.write(oid, encoded)
    return oid
