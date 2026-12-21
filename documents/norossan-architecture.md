## Porcelain Commands

The following read/inspection porcelain commands are built by composing the plumbing commands and shared infrastructures below:

1. **`vcs log <spec>`**:
   *Walks the commit chain from a resolved revision (default `HEAD`) and formats each commit's metadata, message, and optional patch*.
2. **`vcs diff <spec>`**:
   *Compares working tree, index, and commit/tree snapshots in unified patch format by default*.
3. **`vcs status <spec>`**:
   *Summarizes staged changes, unstaged changes, and untracked files in long or short/porcelain format*.

---
##### `vcs log <spec>`

`log` is a thin composition over `rev-list`, `CommitReader`, `RevisionResolver`, and (when `-p` is given) `diff-tree`.

1. **Parse & validate `args`**:
   Collects `-n`/`--max-count`, `--skip`, `--reverse`, `--oneline`, `-p`/`-u`/`--patch`, `-U`/`--unified`, and optional `<revision>` (default `HEAD`). Rejects unsupported graph/merge flags.
2. **Resolve starting commit**:
   Checks `RefLookup` first (giving a clean error if `HEAD` is unborn), then falls back to `RevisionResolver` (supporting `HEAD~N`, short OID prefixes, etc.).
3. **Enumerate commit OIDs via `rev-list`**:
   Delegates traversal (`max_count`, `skip`, `reverse`) to `run_rev_list` using the resolved full 40-hex OID.
4. **Decode & format each commit (OCP)**:
   Reads each commit via `CommitReader.read_commit(oid)` and renders it through a `LogEntryFormatter` protocol (`MediumLogFormatter` or `OnelineLogFormatter`).
5. **Optional patch (`-p`)**:
   Delegates per-commit diff rendering to `run_diff_tree` with `recursive=True, root=True, format_mode="patch"`.
6. **Return exit code** (`0` on success, `1` on error).

---
##### `vcs diff <spec>`

`diff` defaults to unified patch output (`-p`) and dispatches to one of the three diff plumbing commands based on `--cached`/`--staged` and the number of revisions provided.

1. **Parse `args`**:
   Collects `--cached`/`--staged`, shared output options via `diff/cli.py`, and positional tokens before/after `--`.
2. **Disambiguate revisions vs. pathspecs**:
   Tokens before `--` are checked against `RefLookup` and `RevisionResolver` (up to 1 revision if `--cached`, up to 2 otherwise); remaining tokens are normalized as pathspecs.
3. **Dispatch by mode**:
   - **`--cached` / `--staged` (unborn `HEAD`)**: diffs an empty snapshot against `snapshot_from_index(idx)` directly so initial staged files appear as `new file`.
   - **`--cached` / `--staged` (normal)**: delegates to `run_diff_index(..., cached=True)`.
   - **0 revisions (`vcs diff`)**: delegates to `run_diff_files` (Index vs. Worktree).
   - **1 revision (`vcs diff <rev>`)**: delegates to `run_diff_index(..., cached=False)` (`<rev>` vs. Worktree).
   - **2 revisions (`vcs diff <rev1> <rev2>`)**: delegates to `run_diff_tree(..., recursive=True)` (`<rev1>` vs. `<rev2>`).
4. **Return exit code** (`0`, `1` with `--exit-code`/`--quiet` when differences exist, or `128` on fatal error).

---
##### `vcs status <spec>`

`status` directly orchestrates the four plumbing commands listed in `goals.md` into a `StatusReport` value object, then renders it via a pluggable `StatusFormatter`.

1. **Parse `args`**:
   Collects `-s`/`--short`, `--porcelain`, `-b`/`--branch`, `-z`, `-u`/`--untracked-files` (`all`/`normal`/`no`), and optional `<pathspec>...`.
2. **Inspect branch & `HEAD`**:
   Reads the branch name via `HeadTargetReader.read_target()` and checks `RefLookup.resolve("HEAD")` to detect whether the branch is unborn.
3. **Refresh index stat cache**:
   If the index exists, runs `run_update_index(UpdateIndexArgs(refresh=True))`.
4. **Collect staged changes (`HEAD` vs. Index)**:
   - If **unborn**: runs `run_ls_files(cached=True, nul=True)` and marks all staged paths as `A`.
   - Otherwise: runs `run_diff_index(tree_ish="HEAD", cached=True, format_mode="name-status", nul=True)`.
5. **Collect unstaged changes (Index vs. Worktree)**:
   Runs `run_diff_files(format_mode="name-status", nul=True)`.
6. **Collect untracked files** (unless `-uno`):
   Runs `run_ls_files(others=True, nul=True)`.
7. **Render `StatusReport` (OCP)**:
   Passes the structured report to `LongStatusFormatter` or `ShortStatusFormatter` (`XY <path>`).
8. **Return exit code**.

---
## Plumbings In Use

##### `vcs rev-list`

> **Note**:
> Lists reachable commit OIDs in reverse chronological order by walking linear `parent` links.

1. **Parse & validate**: collects `-n`/`--max-count`, `--skip`, `--reverse`, `--count`, and `<commit>`.
2. **Resolve starting revision at CLI edge**: checks `RefLookup`, otherwise calls `resolve_oid` (minimum 4 hex chars, collision checked). Only full 40-hex OIDs pass into the lower layer.
3. **Traverse via `CommitWalker`**: walks `CommitReader.read_commit(oid)` parent pointers until root (`parents == ()`), guarding against corrupt cycles (`seen` set), applying `skip`, `max_count`, and `reverse`.
4. **Format (OCP)**: renders via `OidListFormatter` or `CountFormatter`.
5. **Return exit code**.

---
##### `vcs ls-files`

> **Note**:
> Lists tracked files from the index (`--cached`, default) and/or untracked files from the worktree (`--others`).

1. **Parse `args`**: collects `-c`/`--cached`, `-o`/`--others`, `-s`/`--stage`, `-z`, and `<pathspec>...`.
2. **Load index**: `IndexManager.load()`.
3. **Execute `LsFilesQuery(idx, walker)`**:
   - `--cached`: reads `Index.entries()`, filtered by `PathspecMatcher`.
   - `--others`: walks worktree via `WorkTreeWalker.iter_files(...)` (excluding `.vcs/` and symlinks), keeping paths absent from `Index`.
   - Deterministically sorts resulting `ListedFile` records by path.
4. **Format (OCP)**: `PathFormatter` or `StageFormatter` (`<mode> <oid> 0\t<path>`), terminated by `\n` or `\0` (`-z`).
5. **Return exit code**.

---
##### Shared Infrastructure: `pending/diff/` Bucket

All three diff plumbing commands share a single decoupled architecture:

- **`diff/engine.py`**: pure in-memory comparison (`diff_snapshots(left, right, pathspecs) -> list[DiffRecord]`) producing `A`, `M`, `D` records; defines `SnapshotEntry`, `DiffRecord`, and the `ContentSource` protocol.
- **`diff/snapshots.py`**: Adapter layer converting each VCS space into `dict[str, SnapshotEntry]` (`snapshot_from_index`, `snapshot_from_worktree`, `snapshot_from_tree`) plus lazy `ContentSource` adapters (`ObjectStoreContentSource`, `WorkTreeContentSource`).
- **`diff/formatters.py`**: OCP `DiffFormatter` protocol with `RawFormatter`, `PatchFormatter` (using `difflib.unified_diff` + binary detection), `NameOnlyFormatter`, `NameStatusFormatter`, and `QuietFormatter`.
- **`diff/cli.py`**: shared CLI output-flag parser, pathspec normalization, formatter factory, and `--exit-code` / `--quiet` exit-code policy.

---
##### `vcs diff-files`

> **Note**:
> Compares the index against the working tree (unstaged modifications and deletions; ignores untracked files).

1. **Parse `args`** via `diff/cli.py` (default format: `--raw`).
2. **Build snapshots**: `left = snapshot_from_index(idx)`; `right = snapshot_from_worktree(tracked_paths, ctx.worktree)` (uses `ZERO_OID` as `display_oid` in raw format, matching Git).
3. **Diff & format**: runs `diff_snapshots(left, right, pathspecs)` and renders via selected `DiffFormatter` (`ObjectStoreContentSource` on left, `WorkTreeContentSource` on right).
4. **Return exit code** (`0`, `1` for `--quiet`/`--exit-code` when dirty, `128` on error).

---
##### `vcs diff-index`

> **Note**:
> Compares a `<tree-ish>` (tree or commit peeled to its root tree) against the index (`--cached`) or working tree.

1. **Parse `args`**: collects `--cached`, output flags, `<tree-ish>`, and `<pathspec>...`.
2. **Resolve `<tree-ish>`**: resolves via `RevisionResolver`, peels `commit -> tree`, builds `left = snapshot_from_tree(tree_oid, objects, recursive=True)`.
3. **Build right snapshot**:
   - `--cached`: `snapshot_from_index(idx)` (never touches worktree).
   - Default: `snapshot_from_worktree` over paths present in `left` or `Index`.
4. **Diff, format & return exit code**.

---
##### `vcs diff-tree`

> **Note**:
> Compares two `<tree-ish>` objects, or a single `<commit>` against its parent (or empty tree with `--root`). Purely operates on `ObjectStore` (ISP: no `IndexStore` or `WorkTreeReader` in `DiffTreeContext`).

1. **Parse `args`**: collects `-r`, `--root`, output flags, 1 or 2 `<tree-ish>`, and `<pathspec>...`. (`-p` implies `-r`).
2. **Resolve trees**:
   - Two args: compares `snapshot_from_tree(rev_a)` vs. `snapshot_from_tree(rev_b)`.
   - One commit arg: compares `commit.parents[0].tree` vs. `commit.tree` (or empty `{}` vs. `commit.tree` for root commit if `--root` is set).
3. **Diff, format & return exit code**.
