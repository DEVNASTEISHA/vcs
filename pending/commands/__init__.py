# commands/__init__.py
from __future__ import annotations

from pathlib import Path
from typing import TextIO

from errors.errors              import ArgParseError
from commands.hash_object       import parse_hash_object,    run_hash_object
from commands.cat_file          import parse_cat_file,       run_cat_file
from commands.commit_tree       import parse_commit_tree,    run_commit_tree
from commands.update_index      import parse_update_index,   run_update_index
from commands.write_tree        import parse_write_tree,     run_write_tree
from commands.read_tree         import parse_read_tree,      run_read_tree
from commands.update_ref        import parse_update_ref,     run_update_ref
from commands.rev_list          import parse_rev_list,       run_rev_list
from commands.rev_parse         import parse_rev_parse,      run_rev_parse
from commands.checkout_index    import parse_checkout_index, run_checkout_index
from commands.add               import parse_add,            run_add
from commands.ls_files          import parse_ls_files,       run_ls_files
from commands.diff_files        import parse_diff_files,     run_diff_files
from commands.diff_index        import parse_diff_index,     run_diff_index
from commands.diff_tree         import parse_diff_tree,      run_diff_tree
from commands.commit            import parse_commit,         run_commit
from commands.reset             import parse_reset,          run_reset
from commands.restore           import parse_restore,        run_restore
from commands.init              import parse_init,           run_init
from commands.log               import parse_log,            run_log
from commands.diff              import parse_diff,           run_diff
from commands.status            import parse_status,         run_status

from index.index_store          import DiskIndexStore
from object.blob_writer         import ObjectStoreBlobWriter
from object.commit_reader       import ObjectStoreCommitReader
from object.object_store        import DiskObjectStore

from refs.branch_ref_store      import BranchRefStore
from refs.head_reader           import HEADReader
from refs.ref_reader            import RefReader
from refs.ref_writer            import RefWriter

from revision.resolver          import RevisionResolver

from vcs.find_vcs_dir           import find_vcs_dir
from vcs.update_index_context   import UpdateIndexContext
from vcs.write_tree_context     import WriteTreeContext
from vcs.read_tree_context      import ReadTreeContext
from vcs.rev_list_context       import RevListContext
from vcs.checkout_index_context import CheckoutIndexContext
from vcs.add_context            import AddContext
from vcs.ls_files_context       import LsFilesContext
from vcs.diff_files_context     import DiffFilesContext
from vcs.diff_index_context     import DiffIndexContext
from vcs.diff_tree_context      import DiffTreeContext
from vcs.commit_context         import CommitContext
from vcs.reset_context          import ResetContext
from vcs.restore_context        import RestoreContext
from vcs.log_context            import LogContext
from vcs.diff_context           import DiffContext
from vcs.status_context         import StatusContext

from worktree.reader            import LocalWorkTreeReader
from worktree.walker            import LocalWorkTreeWalker
from worktree.writer            import LocalWorkTreeWriter


_REGISTRY = {
    "hash-object":    (parse_hash_object,    run_hash_object,    "objects"),
    "cat-file":       (parse_cat_file,       run_cat_file,       "objects"),
    "commit-tree":    (parse_commit_tree,    run_commit_tree,    "objects"),
    "update-index":   (parse_update_index,   run_update_index,   "update_index"),
    "write-tree":     (parse_write_tree,     run_write_tree,     "write_tree"),
    "read-tree":      (parse_read_tree,      run_read_tree,      "read_tree"),
    "update-ref":     (parse_update_ref,     run_update_ref,     "ref_writer"),
    "rev-list":       (parse_rev_list,       run_rev_list,       "rev_list"),
    "rev-parse":      (parse_rev_parse,      run_rev_parse,      "rev_parse"),
    "checkout-index": (parse_checkout_index, run_checkout_index, "checkout_index"),
    "add":            (parse_add,            run_add,            "add"),
    "ls-files":       (parse_ls_files,       run_ls_files,       "ls_files"),
    "diff-files":     (parse_diff_files,     run_diff_files,     "diff_files"),
    "diff-index":     (parse_diff_index,     run_diff_index,     "diff_index"),
    "diff-tree":      (parse_diff_tree,      run_diff_tree,      "diff_tree"),
    "commit":         (parse_commit,         run_commit,         "commit"),
    "reset":          (parse_reset,          run_reset,          "reset"),
    "restore":        (parse_restore,        run_restore,        "restore"),
    "init":           (parse_init,           run_init,           "init"),
    "log":            (parse_log,            run_log,            "log"),
    "diff":           (parse_diff,           run_diff,           "diff"),
    "status":         (parse_status,         run_status,         "status"),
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

    parse, run, dep_kind = _REGISTRY[name]

    try:
        args = parse(argv)
    except ArgParseError as e:
        print(f"dispatch: {e}", file=err)
        return 1

    if dep_kind == "init":
        return run(args, Path.cwd(), stdin, out, err)

    vcs_dir = find_vcs_dir(Path.cwd())
    if vcs_dir is None:
        print("dispatch: not a vcs repository (or any parent up to /)", file=err)
        return 1

    objects = DiskObjectStore(vcs_dir / "objects")

    if dep_kind == "objects":
        return run(args, objects, stdin, out, err)
    elif dep_kind == "write_tree":
        ctx = WriteTreeContext(index=DiskIndexStore(vcs_dir), objects=objects)
        return run(args, ctx, stdin, out, err)
    elif dep_kind == "read_tree":
        ctx = ReadTreeContext(index=DiskIndexStore(vcs_dir), objects=objects)
        return run(args, ctx, stdin, out, err)
    elif dep_kind == "ref_writer":
        branch = BranchRefStore(vcs_dir)
        reader = RefReader(HEADReader(vcs_dir), branch)
        writer = RefWriter(reader, branch)
        return run(args, writer, stdin, out, err)
    elif dep_kind == "rev_list":
        branch = BranchRefStore(vcs_dir)
        reader = RefReader(HEADReader(vcs_dir), branch)
        ctx = RevListContext(
            commits=ObjectStoreCommitReader(objects),
            objects=objects,
            refs=reader,
        )
        return run(args, ctx, stdin, out, err)
    elif dep_kind == "rev_parse":
        resolver = RevisionResolver(
            refs    = RefReader(HEADReader(vcs_dir), BranchRefStore(vcs_dir)),
            objects = objects,
            commits = ObjectStoreCommitReader(objects),
        )
        return run(args, resolver, stdin, out, err)

    elif dep_kind == "checkout_index":
        ctx = CheckoutIndexContext(
            index   = DiskIndexStore(vcs_dir),
            objects = objects,
            writer  = LocalWorkTreeWriter(vcs_dir.parent),
        )
        return run(args, ctx, stdin, out, err)

    elif dep_kind == "add":
        ctx = AddContext(
            update_index = UpdateIndexContext(
                index    = DiskIndexStore(vcs_dir),
                blobs    = ObjectStoreBlobWriter(objects),
                worktree = LocalWorkTreeReader(vcs_dir.parent),
            ),
            root = vcs_dir.parent,
        )
        return run(args, ctx, stdin, out, err)

    elif dep_kind == "ls_files":
        ctx = LsFilesContext(
            index  = DiskIndexStore(vcs_dir),
            walker = LocalWorkTreeWalker(vcs_dir.parent),
        )
        return run(args, ctx, stdin, out, err)

    elif dep_kind == "diff_files":
        ctx = DiffFilesContext(
            index    = DiskIndexStore(vcs_dir),
            objects  = objects,
            worktree = LocalWorkTreeReader(vcs_dir.parent),
        )
        return run(args, ctx, stdin, out, err)

    elif dep_kind == "diff_index":
        commits = ObjectStoreCommitReader(objects)
        resolver = RevisionResolver(
            refs    = RefReader(HEADReader(vcs_dir), BranchRefStore(vcs_dir)),
            objects = objects,
            commits = commits,
        )
        ctx = DiffIndexContext(
            index    = DiskIndexStore(vcs_dir),
            objects  = objects,
            commits  = commits,
            resolver = resolver,
            worktree = LocalWorkTreeReader(vcs_dir.parent),
        )
        return run(args, ctx, stdin, out, err)

    elif dep_kind == "diff_tree":
        commits = ObjectStoreCommitReader(objects)
        resolver = RevisionResolver(
            refs    = RefReader(HEADReader(vcs_dir), BranchRefStore(vcs_dir)),
            objects = objects,
            commits = commits,
        )
        ctx = DiffTreeContext(
            objects  = objects,
            commits  = commits,
            resolver = resolver,
        )
        return run(args, ctx, stdin, out, err)

    elif dep_kind == "commit":
        branch = BranchRefStore(vcs_dir)
        ref_reader = RefReader(HEADReader(vcs_dir), branch)
        ctx = CommitContext(
            update_index = UpdateIndexContext(
                index    = DiskIndexStore(vcs_dir),
                blobs    = ObjectStoreBlobWriter(objects),
                worktree = LocalWorkTreeReader(vcs_dir.parent),
            ),
            objects     = objects,
            refs        = ref_reader,
            refs_writer = RefWriter(ref_reader, branch),
            commits     = ObjectStoreCommitReader(objects),
            root        = vcs_dir.parent,
        )
        return run(args, ctx, stdin, out, err)

    elif dep_kind == "reset":
        branch = BranchRefStore(vcs_dir)
        ref_reader = RefReader(HEADReader(vcs_dir), branch)
        ctx = ResetContext(
            index       = DiskIndexStore(vcs_dir),
            objects     = objects,
            commits     = ObjectStoreCommitReader(objects),
            refs        = ref_reader,
            refs_writer = RefWriter(ref_reader, branch),
            writer      = LocalWorkTreeWriter(vcs_dir.parent),
            resolver    = RevisionResolver(
                refs    = ref_reader,
                objects = objects,
                commits = ObjectStoreCommitReader(objects),
            ),
        )
        return run(args, ctx, stdin, out, err)

    elif dep_kind == "restore":
        ctx = RestoreContext(
            index    = DiskIndexStore(vcs_dir),
            objects  = objects,
            commits  = ObjectStoreCommitReader(objects),
            resolver = RevisionResolver(
                refs    = RefReader(HEADReader(vcs_dir), BranchRefStore(vcs_dir)),
                objects = objects,
                commits = ObjectStoreCommitReader(objects),
            ),
            writer   = LocalWorkTreeWriter(vcs_dir.parent),
        )
        return run(args, ctx, stdin, out, err)

    elif dep_kind == "log":
        branch = BranchRefStore(vcs_dir)
        ref_reader = RefReader(HEADReader(vcs_dir), branch)
        commits = ObjectStoreCommitReader(objects)
        resolver = RevisionResolver(
            refs    = ref_reader,
            objects = objects,
            commits = commits,
        )
        ctx = LogContext(
            rev_list  = RevListContext(commits=commits, objects=objects, refs=ref_reader),
            commits   = commits,
            resolver  = resolver,
            diff_tree = DiffTreeContext(objects=objects, commits=commits, resolver=resolver),
        )
        return run(args, ctx, stdin, out, err)

    elif dep_kind == "diff":
        branch = BranchRefStore(vcs_dir)
        ref_reader = RefReader(HEADReader(vcs_dir), branch)
        commits = ObjectStoreCommitReader(objects)
        resolver = RevisionResolver(
            refs    = ref_reader,
            objects = objects,
            commits = commits,
        )
        index_store = DiskIndexStore(vcs_dir)
        worktree_reader = LocalWorkTreeReader(vcs_dir.parent)
        ctx = DiffContext(
            diff_files = DiffFilesContext(
                index=index_store, objects=objects, worktree=worktree_reader
            ),
            diff_index = DiffIndexContext(
                index=index_store,
                objects=objects,
                commits=commits,
                resolver=resolver,
                worktree=worktree_reader,
            ),
            diff_tree = DiffTreeContext(
                objects=objects, commits=commits, resolver=resolver
            ),
            refs = ref_reader,
        )
        return run(args, ctx, stdin, out, err)

    elif dep_kind == "status":
        branch = BranchRefStore(vcs_dir)
        head_reader = HEADReader(vcs_dir)
        ref_reader = RefReader(head_reader, branch)
        commits = ObjectStoreCommitReader(objects)
        resolver = RevisionResolver(
            refs    = ref_reader,
            objects = objects,
            commits = commits,
        )
        index_store = DiskIndexStore(vcs_dir)
        worktree_reader = LocalWorkTreeReader(vcs_dir.parent)
        ctx = StatusContext(
            update_index = UpdateIndexContext(
                index=index_store,
                blobs=ObjectStoreBlobWriter(objects),
                worktree=worktree_reader,
            ),
            diff_files = DiffFilesContext(
                index=index_store, objects=objects, worktree=worktree_reader
            ),
            diff_index = DiffIndexContext(
                index=index_store,
                objects=objects,
                commits=commits,
                resolver=resolver,
                worktree=worktree_reader,
            ),
            ls_files = LsFilesContext(
                index=index_store,
                walker=LocalWorkTreeWalker(vcs_dir.parent),
            ),
            refs = ref_reader,
            head = head_reader,
        )
        return run(args, ctx, stdin, out, err)

    # dep_kind == "update_index"
    ctx = UpdateIndexContext(
        index    = DiskIndexStore(vcs_dir),
        blobs    = ObjectStoreBlobWriter(objects),
        worktree = LocalWorkTreeReader(vcs_dir.parent),
    )
    return run(args, ctx, stdin, out, err)
