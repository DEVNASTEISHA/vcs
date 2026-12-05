from __future__ import annotations

from errors.errors import (
    ArgParseError,
    RevisionResolveError,
)
from object.commit_reader import CommitReader
from object.object_store import ObjectStore
from object.objects import read_object, resolve_oid
from object.tree_lookup import lookup_path
from refs.ref_lookup import RefLookup
from revision.expr import (
    ParentStep,
    PathInTree,
    Peel,
    RevisionExpr,
    Suffix,
    parse_revision,
)


class RevisionResolver:
    def __init__(
        self,
        refs: RefLookup,
        objects: ObjectStore,
        commits: CommitReader,
    ) -> None:
        self._refs = refs
        self._objects = objects
        self._commits = commits

    def resolve(self, expr: str) -> str:
        parsed = parse_revision(expr)
        oid = self._resolve_base(parsed, expr)
        for suffix in parsed.suffixes:
            oid = self._apply(suffix, oid, expr)
        return oid

    def _resolve_base(self, parsed: RevisionExpr, expr: str) -> str:
        try:
            result = self._refs.resolve(parsed.base)
        except ArgParseError:
            pass
        else:
            if result is None:
                raise RevisionResolveError(
                    expr, f"ref {parsed.base!r} has no commits yet"
                )
            return result
        return resolve_oid(parsed.base, self._objects)

    def _apply(self, suffix: Suffix, oid: str, expr: str) -> str:
        if isinstance(suffix, ParentStep):
            return self._apply_parent(oid, suffix.n, expr)
        if isinstance(suffix, Peel):
            return self._apply_peel(oid, suffix.type, expr)
        if isinstance(suffix, PathInTree):
            return self._apply_path(oid, suffix.path, expr)
        raise AssertionError(f"unknown suffix: {suffix!r}")

    def _apply_parent(self, oid: str, n: int, expr: str) -> str:
        for _ in range(n):
            commit = self._commits.read_commit(oid)
            if not commit.parents:
                raise RevisionResolveError(expr, "walked past root commit")
            oid = commit.parents[0]
        return oid

    def _apply_peel(self, oid: str, type_: str, expr: str) -> str:
        if type_ == "object":
            return oid
        obj = read_object(oid, self._objects)
        if type_ == "commit":
            if obj.type != "commit":
                raise RevisionResolveError(
                    expr, f"expected commit, got {obj.type}"
                )
            return oid
        # type_ == "tree"
        if obj.type == "tree":
            return oid
        if obj.type == "commit":
            return self._commits.read_commit(oid).tree
        raise RevisionResolveError(
            expr, f"cannot peel {obj.type} to tree"
        )

    def _apply_path(self, oid: str, path: str, expr: str) -> str:
        obj = read_object(oid, self._objects)
        if obj.type == "commit":
            tree_oid = self._commits.read_commit(oid).tree
        elif obj.type == "tree":
            tree_oid = oid
        else:
            raise RevisionResolveError(
                expr, f":path requires commit or tree, got {obj.type}"
            )
        try:
            result = lookup_path(tree_oid, path, self._objects)
        except ValueError as e:
            raise RevisionResolveError(expr, str(e)) from e
        if result is None:
            raise RevisionResolveError(expr, f"path not found: {path!r}")
        return result


