#### NAME

`vcs-diff-index` — Compare a tree to the working tree or index.

---
#### SYNOPSIS

```synopsis
vcs diff-index [--cached] [-p | -u | --patch] [--raw] [--name-only]
               [--name-status] [-U<n> | --unified=<n>] [--quiet]
               [--exit-code] [-z] <tree-ish> [--] [<path>...]
```

---
#### DESCRIPTION

Compares the content and mode of the blobs found in a `<tree-ish>` (a tree object or a commit object whose root tree is extracted) against:
1. The **index** (when `--cached` is specified) — never touches the working tree.
2. The **working tree** (default, when `--cached` is omitted) — compares `<tree-ish>` against the files currently on disk (for tracked/tree paths).

Reports added (`A`), modified (`M`), and deleted (`D`) entries.

> ==🟠Technical Note==: Reuses the exact same diff engine and output formatters as `diff-files`, supplying a flattened tree snapshot on the left side and either an index snapshot (`--cached`) or worktree snapshot on the right side.

> **Related to `diff` and `status`**
> - `vcs diff --cached` builds directly on `diff-index --cached -p HEAD`.
> - `vcs status` uses `diff-index --cached HEAD` (and/or `diff-index --quiet HEAD` per `goals.md`) to detect staged changes vs. `HEAD` and quick dirty checks.

---
#### OPTIONS

- **`<tree-ish>`**
  The tree or commit revision to compare against (e.g. `HEAD`, `HEAD~1`, or an OID/prefix resolved at the CLI edge).
  > ==🟡Will be implemented==. Mandatory argument; accepts commit (peels to its root tree) or tree directly.

- **`--cached`**
  Do not consider the on-disk working tree at all; compare `<tree-ish>` strictly against the index.
  > ==🟡Will be implemented==. Critical for inspecting staged changes (`vcs diff --cached` and `vcs status`).

- **`--raw` (default), `-p`/`-u`/`--patch`, `--name-only`, `--name-status`, `--quiet`, `--exit-code`, `-z`, `<path>...`**
  Output format, exit-code behavior, and path filtering.
  > ==🟡Will be implemented==. Shared directly with `diff-files` via the common diff formatter and options layer.

- **`-U<n>`, `--unified=<n>`**
  Number of context lines in patch mode (default 3).
  > ==🟣Might implement==. Shared with `diff-files`.

- **`-m`**
  By default, files recorded as unmerged in the index are handled specially; `-m` alters match behavior.
  > ==🔴Won't be implemented==. No merging or unmerged index stages exist in this VCS.

- **`-M`, `-C`, `-B`, `--color`, `--stat`, `--submodule`, `-S`/`-G`**
  Rename/copy detection, colors, stats, submodules, and pickaxe filters.
  > ==🔴Won't be implemented==. Out of scope for simplified VCS MVP.
