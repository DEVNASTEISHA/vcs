#### NAME
`vcs rev-parse` — Resolve revision expressions into objects IDs.

> **Note**:
> Translate refs, OID prefixes, and parent expressions into full object IDs.
> 
> In this VCS, a **revision expression** is any human-friendly name that points to a repository object. Git's convention is to use `<object>`ish such as commitish, treeish, blobish, etc. indicating human readable aliases for low-level representation of objects.
> For example `HEAD`, `refs/heads/main`, an abbreviated (shortened) hash prefix, or a parent step like `HEAD~1`.
> And **resolving** means translating that expression into the canonical 40-character `SHA-1` OID stored on disk so downstream commands (`commit`, `reset`, `cat-file`, `restore`) only ever operate on exact object IDs.

> **Note**:
> 
> In the command pipeline, **Upstream** refers to the callers that feed human-readable revision strings into `rev-parse` (users at the CLI, or porcelain commands like `commit`, `reset`, and `restore`).
> **Downstream** refers to the low-level plumbing commands (`cat-file`, `read-tree`, `update-ref`, `commit-tree`) that consume the resolved 40-hex OIDs without needing to parse refs or parent syntax themselves.

---
#### DESCRIPTION

Takes one or more revision expressions (refs, full or abbreviated OIDs, and parent-stepping expressions) and outputs their canonical 40-character SHA-1 OIDs, one per line.

==🔴Unlike Git, where `rev-parse` also separates CLI flags from revision arguments== for shell-scripted porcelain commands and queries repository environment paths, ==🟡this VCS handles argument parsing directly in each command's Python parser and repository discovery in `find_vcs_dir`==.
Consequently, `vcs rev-parse` is narrowed strictly to revision resolution.

Like all repository-reading commands, it must be executed inside a valid `.vcs` repository or working tree; otherwise, it exits with an error.

---
#### OPTIONS

##### Operation Modes & Filtering

- **`--parseopt`**, **`--sq-quote`**, **`--keep-dashdash`**, **`--stop-at-non-option`**, **`--stuck-long`**
  Option normalization and shell quoting for POSIX shell scripts.
  > ==🔴Won't be implemented==. Python commands parse their own `argv`; no shell scripts call `eval`.

- **`--revs-only`**, **`--no-revs`**, **`--flags`**, **`--no-flags`**
  Split mixed command-line flags from revision parameters for downstream `rev-list` wrappers.
  > ==🔴Won't be implemented==. Zero shell-wrapper consumers in this VCS.

##### Output Options

- **`--verify`**
  Verify that exactly one `<rev>` parameter is provided and resolves to a valid object ID. Emits the 40-hex OID to `stdout`, or exits non-zero on error.
  > ==🟡Will be implemented==. Primary mode for `commit`, `reset`, and `restore`.

- **`-q`**, **`--quiet`**
  Only meaningful in `--verify` mode. Suppresses error messages on `stderr` if the argument is not a valid object name; still exits with non-zero status.
  > ==🟡Will be implemented==. Useful for silently checking unborn `HEAD`.

- **`--short[=<length>]`**
  Same as `--verify`, but shortens the resolved OID to a unique prefix of at least `<length>` characters (minimum 4).
  > ==🟣Might implement==. Cheap to build over `ObjectStore.scan`, useful for display/debugging, but no porcelain command requires it yet.

- **`--default <arg>`**
  If no `<rev>` parameter is given by the user, fall back to `<arg>` (e.g., `--default HEAD`).
  > ==🟣Might implement==. Trivial fallback, though Python callers can supply defaults directly.

- **`--prefix <arg>`**, **`--sq`**, **`--not`**, **`--abbrev-ref`**, **`--symbolic`**, **`--symbolic-full-name`**, **`--output-object-format`**
  Subdirectory path prefixing, shell quoting, range negation, ref disambiguation, and SHA-256 translation.
  > ==🔴Won't be implemented==. Zero consumers in a single-branch SHA-1 VCS.

##### Object Options

- **`--all`**, **`--branches[=<pattern>]`**, **`--tags[=<pattern>]`**, **`--remotes[=<pattern>]`**, **`--glob=<pattern>`**, **`--exclude=<glob>`**, **`--exclude-hidden`**
  Enumerate and filter refs across branches, tags, and remotes.
  > ==🔴Won't be implemented==. Single branch (`refs/heads/main`), no tags, no remotes.

- **`--disambiguate=<prefix>`**
  Show every object OID beginning with `<prefix>` (at least 4 hex digits).
  > ==🟣Might implement==. `ObjectStore.scan(prefix)` already exists; ~5 lines for debugging ambiguous prefixes, but no porcelain consumer.

##### File / Environment Options

- **`--git-dir`**, **`--absolute-git-dir`**, **`--show-toplevel`**, **`--is-inside-work-tree`**, **`--is-inside-git-dir`**, **`--show-prefix`**, **`--show-cdup`**, **`--is-bare-repository`**, **`--is-shallow-repository`**, **`--git-common-dir`**, **`--resolve-git-dir`**, **`--git-path`**, **`--show-superproject-working-tree`**, **`--shared-index-path`**, **`--local-env-vars`**, **`--path-format`**, **`--show-object-format`**, **`--show-ref-format`**
  Query repository paths, working-tree state, and storage formats.
  > ==🔴Won't be implemented==. `find_vcs_dir` and `dispatch` handle repository discovery in Python; no bash porcelain, submodules, bare repos, shallow clones, or split-index modes exist.

##### Other Options

- **`<rev>...`**
  One or more revision expressions to resolve, printed one 40-hex OID per line.
  > ==🟡Will be implemented==. Core positional input.

- **`--since=<date>`**, **`--after=<date>`**, **`--until=<date>`**, **`--before=<date>`**
  Convert date strings into `--max-age=` / `--min-age=` flags for `rev-list`.
  > ==🔴Won't be implemented==. Date filtering is already excluded in `10-rev-list.md`.

---
#### SPECIFYING REVISIONS

- **`<sha1>`** (full 40-hex or unique ≥4-char hex prefix)
  Resolves directly to an existing object in the object store.
  > ==🟡Will be implemented==. Delegates directly to existing `resolve_oid(prefix, store)`.

- **`<refname>`** (`HEAD`, `refs/heads/main`)
  Resolves accepted refs via `RefReader.resolve()`. Any other ref name errors.
  > ==🟡Will be implemented==. Matches `ACCEPTED_REFS`; unborn `HEAD` fails with non-zero exit since no OID exists.

- **`<rev>~[<n>]`**, **`<rev>^`**
  Walks backwards `<n>` parent links from `<rev>` (e.g., `HEAD~1`, `HEAD~3`, `HEAD^`).
  > ==🟡Will be implemented (linear-only)==. Needed for `reset HEAD~1`. Since commits have at most one parent, `^` is identical to `~1`; `^2` and higher are rejected.

- **`@`**
  Shorthand alias for `HEAD`.
  > ==🟡Will be implement==. One-line alias; minor convenience.

- **`<rev>^{<type>}`** (`^{commit}`, `^{tree}`, `^{object}`)
  Peels or type-checks `<rev>` to ensure the resolved OID matches `<type>`.
  > ==🟡Will be implemented==. `^{tree}` is handy for `reset` and `restore` to grab a commit's tree OID, and `^{commit}` for type-checked `--verify`; alternatively, callers can decode the commit object themselves.

- **`<rev>:<path>`**
  Resolves the blob or tree OID at `<path>` inside `<rev>`.
  > ==🟡Will be implement==. Could serve `restore`'s path-in-tree lookup, though a dedicated tree-lookup helper may be cleaner.

- **`<describeOutput>`**, **special refs (`FETCH_HEAD`, `ORIG_HEAD`, `MERGE_HEAD`, `REBASE_HEAD`, `REVERT_HEAD`, `CHERRY_PICK_HEAD`, `BISECT_HEAD`, `AUTO_MERGE`)**, **reflog (`@{date}`, `@{n}`, `@{-n}`)**, **remotes (`@{u}`, `@{push}`)**, **tag peeling (`^{}`)**, **message search (`:/<text>`, `^{/<text>}`)**, **index stages (`:[<n>:]<path>`)**
  > ==🔴Won't be implemented==. No tags, no merges, no reflog, no remotes, no regex search, and no merge stages.

---
#### SPECIFYING RANGES

- **`^<rev>`**, **`<r1>..<r2>`**, **`<r1>...<r2>`**, **`<rev>^@`**, **`<rev>^!`**, **`<rev>^-<n>`**
  Revision range and multi-parent exclusion notations.
  > ==🔴Won't be implemented==. History is strictly linear with no merges; `rev-list` handles backwards traversal from a single `<commit>`.

---
#### PORCELAIN CONSUMERS

- **`commit`**: `rev-parse --verify -q HEAD` to get the parent OID for `commit-tree -p` (handles unborn `HEAD` gracefully).
- **`reset`**: `rev-parse --verify <rev>` (e.g., `HEAD~1`, `<prefix>`) to resolve the target commit OID before `update-ref` and `read-tree`.
- **`restore`**: `rev-parse --verify HEAD` to locate the current commit before looking up a path in its tree.

---
