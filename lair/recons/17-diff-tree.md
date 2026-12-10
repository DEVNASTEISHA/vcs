#### NAME

`vcs-diff-tree` — Compares the content and mode of blobs found via two tree objects.

---
#### SYNOPSIS

```synopsis
vcs diff-tree [-r] [--root] [-p | -u | --patch] [--raw] [--name-only]
              [--name-status] [-U<n> | --unified=<n>] [--quiet]
              [--exit-code] [-z] <tree-ish> [<tree-ish>] [--] [<path>...]
```

---
#### DESCRIPTION

Compares the content and mode of the blobs found via two `<tree-ish>` objects (tree or commit revisions).

- **Two `<tree-ish>` arguments (`<tree-ish-1> <tree-ish-2>`):** compares the first tree (old) against the second tree (new).
- **Single `<tree-ish>` argument (`<commit>`):** when given a single commit, compares that commit's parent tree against the commit's tree. If the commit is a root commit (has no parent), nothing is shown unless `--root` is given (in which case it is compared against an empty tree, showing all files as added `A`).

> ==🟠Technical Note==: Purely reads from `ObjectStore` (no index or worktree access needed). Reuses the shared diff engine and formatters from `diff-files` / `diff-index`, feeding two tree snapshots as left and right inputs.

> **Related to `diff` and `log`**
> - `vcs diff <commit1> <commit2>` builds directly on `diff-tree -r -p <commit1> <commit2>`.
> - `vcs log -p` (if added later) can compose `rev-list` with `diff-tree -r -p --root <commit>`.

---
#### OPTIONS

- **`<tree-ish> [<tree-ish>]`**
  One commit or two tree-ish revisions to compare.
  > ==🟡Will be implemented==. Core input for comparing commits or arbitrary trees.

- **`-r`**
  Recurse into sub-trees instead of stopping at top-level tree entries.
  > ==🟡Will be implemented==. Essential for deep tree comparison and `vcs diff <c1> <c2>`.

- **`--root`**
  When comparing a single root commit (with no parent), show the initial commit as a creation event against an empty tree.
  > ==🟡Will be implemented==. Simple and very useful for inspecting the initial commit.

- **`--raw` (default), `-p`/`-u`/`--patch`, `--name-only`, `--name-status`, `--quiet`, `--exit-code`, `-z`, `<path>...`**
  Output format, exit-code behavior, and path filtering.
  > ==🟡Will be implemented==. Shared directly with `diff-files` and `diff-index`.

- **`-U<n>`, `--unified=<n>`**
  Number of context lines in patch mode (default 3).
  > ==🟣Might implement==. Shared with `diff-files`.

- **`--stdin`**
  Read commit IDs from standard input to diff a stream of commits.
  > ==🔴Won't be implemented==. Not needed for our `diff` / `log` goals.

- **`-m`, `-c`, `--cc`, `--first-parent`**
  Merge-commit diff options.
  > ==🔴Won't be implemented==. Commits in this VCS have at most one parent (linear history).

- **`-t`, `--no-commit-id`, `--pretty`, `--format`, `--abbrev`, `-M`, `-C`, `--stat`, `--color`, `-S`/`-G`**
  Pretty commit headers, rename/copy detection, color, and pickaxe options.
  > ==🔴Won't be implemented==. Out of scope for plumbing MVP; formatting commit metadata belongs to `cat-file` / `log`.
