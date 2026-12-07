from __future__ import annotations

from collections.abc import Iterable

from checkout.report import CheckoutReport
from errors.errors import ObjectCorruptError, UnsupportedModeError
from index.index import Index
from index.index_entry import IndexEntry
from object.object_store import ObjectStore
from object.objects import read_object
from worktree.writer import WorkTreeWriter


_WRITABLE_MODES = frozenset({0o100644, 0o100755})


class IndexCheckout:
    """Copy index blobs to the worktree, one entry at a time.

    Pure operation over a loaded Index; performs no index I/O.
    Load/index-save belongs to the caller.
    """

    def __init__(self, objects: ObjectStore, writer: WorkTreeWriter) -> None:
        self._objects = objects
        self._writer = writer

    def checkout(
        self,
        idx: Index,
        paths: Iterable[str] | None,
        *,
        force: bool,
        prefix: str,
    ) -> CheckoutReport:
        """
        paths=None       → all entries in the index
        paths=[p, ...]   → those entries only; unknown paths go to skipped_not_in_index

        Raises:
            UnsupportedModeError  entry.mode not in {0o100644, 0o100755}
            ObjectNotFoundError   entry.oid absent from the store
            ObjectCorruptError    entry.oid not a blob or has corrupt body
            OSError               from the worktree writer
        """
        written: list[str] = []
        overwritten: list[str] = []
        skipped_exists: list[str] = []
        skipped_not_in_index: list[str] = []

        if paths is None:
            for entry in idx.entries():
                self._checkout_one(
                    entry, force=force, prefix=prefix,
                    written=written, overwritten=overwritten,
                    skipped_exists=skipped_exists,
                )
        else:
            for p in paths:
                entry = idx.get(p)
                if entry is None:
                    skipped_not_in_index.append(p)
                    continue
                self._checkout_one(
                    entry, force=force, prefix=prefix,
                    written=written, overwritten=overwritten,
                    skipped_exists=skipped_exists,
                )

        return CheckoutReport(
            written=tuple(written),
            overwritten=tuple(overwritten),
            skipped_exists=tuple(skipped_exists),
            skipped_not_in_index=tuple(skipped_not_in_index),
        )

    def _checkout_one(
        self,
        entry: IndexEntry,
        *,
        force: bool,
        prefix: str,
        written: list[str],
        overwritten: list[str],
        skipped_exists: list[str],
    ) -> None:
        if entry.mode not in _WRITABLE_MODES:
            raise UnsupportedModeError(entry.path, entry.mode)

        obj = read_object(entry.oid, self._objects)
        if obj.type != "blob":
            raise ObjectCorruptError(
                entry.oid, f"expected blob, got {obj.type}"
            )

        target = prefix + entry.path
        exists = self._writer.exists(target)

        if exists and not force:
            skipped_exists.append(entry.path)
            return

        self._writer.write(
            target, obj.body, executable=(entry.mode == 0o100755),
        )
        if exists:
            overwritten.append(entry.path)
        else:
            written.append(entry.path)

