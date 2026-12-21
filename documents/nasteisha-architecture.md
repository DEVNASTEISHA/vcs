## Porcelain Commands

We have selected the following commands:

1. **`vcs init`**:
   *Initializes the `.vcs` repository in the current directory*.
2. **`vcs add <spec>`**:
   *Updates the index file according to the specification given after the command*.
3. **`vcs commit <spec>`**:
   *Reads the index, and after a few certain steps makes a `commit` object according to the given specification*.
4. **`vcs reset <spec>`**:
   *Walks over the commit objects and allows version controlling*.
5. **`vcs restore <spec>`**:
   *Restores the contents from the given index to the working directory*.
6. **`vcs status`**:
   *Summarizes staged changes, unstaged changes, and untracked files (see `norossan-architecture.md`)*.
7. **`vcs log <spec>`**:
   *Walks commit history from a revision and displays commit metadata, messages, and optional patches (see `norossan-architecture.md`)*.
8. **`vcs diff <spec>`**:
   *Compares working tree, index, and commit/tree snapshots in unified diff format (see `norossan-architecture.md`)*.

Here below I introduce the mechanisms in abstraction:

##### `vcs add <args> <pathspec>`

`add`'s workflow is simple, it's mainly a wrapper of `update-index`.

1. **Validate `args`**:
   The arguments are validated through `run_add(): args.validate()`.
2. **Validate `<pathspec>`**:
   The path specification is validated next:
   ```Python
   args.pathspecs = read_pathspecs_form_file(args.pathspec_from_file, "add", stin_for_paths)
   ```
3. **Expand `<pathspec>`**
   The worktree is walked under each `pathspec`
   ```Python
   # at run_add()
		return _run_files(...)
   
	# at _run_files():
		walker = LocalWorkTreeWalker(ctx.root)
		# either 
		expanded = expand_or_walk_files(args.pathspecs, walker, idx)
		
		return run_update_index(
			UpdateIndexArgs(
				add=not args.update,
				remove=remove_enabled,
				verbose=args.verbose,
				chmod=args.chmod,
				paths=expanded,
			),
			ctx.update_index,
			stdin,
			out,
			err
		)
   ```
	 - Directories expand <u>recursively</u>.
	 - Reular files pass through; symlinks warn-and-skip; missing paths pass through raw (so deletions reach `--remmove`).
	 - The flags are mapped to `update-index`'s flag list and are passed to the `update-index`.
1. Return exist code, 0 in success or no failure, 1 in error or failure.

---
##### `vcs commit <spec>`

1. **Validate `<spec>`**
2. **Read `<pathspec>`**
3. **Resolve HEAD**
   ```Python
   head_oid = ctx.refs.resolve("HEAD")
   ```
   Which returns either an `oid` or `None` on failure.
4. **Build the commit tree**:
   Make a commit tree.
	- `pathspec` mode:
	  *start from HEAD's flattened tree*
	  *overlay worktree files matched by `pathspec` by `hash_and_store()`ing each*,
	  *drop HEAD paths matched by `pathspec` but absent in worktree. Errors if nothing matched*.
	- `index` mode:
	  *Commit exactly what's staged*.
	  `_build_index_tree -> TreeBuilder.build(load_index())`.
5. **Empty commit gate**
6. **Compose message given in `-m`**:
   `-m` values joined by blank lines, else `stdin`.
7. **Empty commit-message gate**
8. **Create commit object**:
   If unborn (initial commit), `parents = []`, else `parents = [HEAD oid]`,
   `commit_oid = hash_and_store_commit(tree, parents, message)`.
9. **Advance HEAD**:
   Guarded update: `REquireAbsent()` if unborn, `RequireOid(HEAD)` o.w. .
10. **Print Commit `oid`**:
    new oid to `stdout` unless `-q`.

---
##### `vcs reset <spec>`

###### Path mode: `reset [<treeish>] -- <pathspec>...`

Index-only partial restore from a tree, the inverse of `add <pathspec>`. This mode overlaps and. to a certain extent, is identical to `vcs restore --source=<tree-ish> --staged <pathspec>`.


| `vcs reset`                  | equivalent `vcs restore`                      |
| ---------------------------- | --------------------------------------------- |
| `reset -- <pathspec>`        | `restore --staged <pathspec>`                 |
| `reset <tree> -- <pathspec>` | `restore --staged --source=<tree> <pathspec>` |


1. **Resolve target**:
   default is `HEAD`; resolves the `[<treeish>]` to oid, peel `commit -> tree`, flatten `tree -> {path: IndexEntry}`.
   > **Note**:
   > Peeling in Git refers to dereferencing, e.g. going from a `ref` to the annotated tag object to a `ref` on the commit it points to and from there to the tree it's wrapped around.
2. **Load old index**.
3. **Apply `pathspec`**:
   For each matched entry, do `old_idx.add(entry)`.
   For each matched old-index entry absent from target, do `old_idx.remove(path)`.
4. **Save Index**:
   Worktree untouched, HEAD untouched.

###### Commit mode: `reset [--soft|--mixed|--hard] [<commit>]`

Moves HEAD, then progressively undo more layers as `--soft < --mixed < --hard`. The tree is the source of truth; index and worktree are brought into line with it.

1. **Resolve current HEAD (may be `None`)**.
2. **Resolve target**:
   Default is `HEAD`.
   verify it's a commit.
   read its tree oid (peel).
3. **Pre-load for `--hard`**:
   Flatten target `tree -> {path: IndexEntry}`.
4. **Move HEAD**:
   Guarded `update-ref`,
   `RequireAbsent()` if unborn else `RequireOid(current)`,
   target is resolved commit oid.
5. **`--soft` -> Stop**:
   Index and worktree untouched.
6. **Rewrite index**:
   `read-tree <target-tree>` (fully flatten plus a new index).
7. **`--mixed` -> Stop**:
   Worktree untouched.
   Index updated.
8. **`--hard`-> Materialize worktree**:
   `checkout-index -a -f` (writes every index entry, forces overwrites).
   Both index and worktree are updated.

---
##### `vcs restore <spec>`

`restore` can have two destinations, but always comes with one source. One snapshot source (index or a tree, technically no difference), optionally two destinations (index, worktree). It computes what the matched slice of the world should look like, then projects that slice onto whichever layers the caller asked for.

> **Note**:
> *Checking out*, according to the glossary, is the action of updating all or part of the working tree with a tree object or blob from the object sore, and updating the index and HEAD if the whole working tree has been pointed at a new branch.

1. **Validate**
2. **Determine destination**
   `worktree` by default, `index` if `--staged`, both if `-S -W`.
3. **Determine source**
   for explicit `--source=<rev>`, resolve `<rev>` to tree (peel commit if needed).
   for `--staged` without source, default it `HEAD`.
   for worktree-only and no source, default is the index itself.
4. **Load old index**:
   Flatten source to `{path: IndexEntry}` (or reuse index entries when source = index).
5. **Read `pathspec`s**:
   Positional or from `--pathspec-from-file`, rejects empty.
6. **Partition**:
   `matched_target`: source entries matching `pathspec`.
   `remove_set`: old-index paths matching `pathspec` but absent from source.
7. **If destination touches index (`--staged` or `-S -W`)**:
   Apply changes to `old_idx` and `add` matched target entries, `remove` 'remove-set' entries, save.
8. **If destination touches worktree (default or `-S -W`)**:
   `IndexCheckout(matched_target, force=True)` writes matched files from object store.
   Then `writer.remove(path)` for each remove-set path.
9. **Exit with 0**

---
## Plumbings In Use
##### `vcs hash-object`

> **Note**:
> `hash-object` computes the object ID of a file or `stdin`, and optionally stores the resulting object.

> **Object**:
> Object is the fundamental unit of storage.

> **Object Store**:
> Object store is the database in which objects are stored.

1. **Validate**
2. **Pick input source**:
   `--stdin`: Read raw bytes from `stdin` once
   `--stdin-paths`: Read one path per line from `stdin`, then read each file.
3. **Per payload**:
   Encode as `<type> SP <len> NUL <payload in bytes>`, compute SHA-1 hexdigest as oid.
4. **Optionally store**:
   Only if `-w` is passed.
5. **Emit oid**:
   One 40-hex oid per line to `stdout`, in input order.
6. **Return exit code**

---
##### `vcs cat-file`

> **Note**:
> Provide the contents, type, or size of an object. Or check its existence.

##### `vcs commit-tree`

> **Note**:
> A snapshot of a tree plus metadata (author, committer, message); points to a parent commit (may be null) and wraps around a tree.

1. **Parse argv**:
   Only one of `-t` / `-s` / `-e` / `-p` plus one `oid`. Flags are mutually exclusive.
2. **Validate**
3. **Resolve the object name**:
   `resolve_oid(name, store)` makes a passed oid of length >= 40 a full SHA-1 oid of an object in case of no collisions.
4. **Read the object**:
   Decode header and body from the store, classify as `blob` / `tree` / `commit`.
   > **Note**:
   > We didn't need tags so we didn't adopt them from Git suit.
5. **Perform the action**
6. **Return exit code**

---
##### `vcs update-index`

`Update-index` is `Index` mutation applied as a transaction. It picks one source of mutations, feeds them through a uniform `IndexMutation` interface, applies them to the loaded `Index`, and persists the result.

> **Index**:
> The binary file `.vcs/index` recording the entries (path, mode, oid, stat) for the next commit.

> **Note**:
> Register file contents in the index, or apply index-level operations (refresh, chmod, removal).

1. **Parse argv**:
   Collect flags (`--add`, `--remove`, `--force-remove`, `--stdin`, `-z`, `--index-info`, `--verbose`, `--refresh`, `--show-index-version`, `--chmod=+/-x`) and positional paths (relative).
2. **Validate**:
   Source flags are `--stdin`, `--index-info`, and `--refresh`. These are mutually exclusive.
3. **Load index**:
   `IndexManager.load()` returns `Index` or empty.
4. **Pick the source**:
   `--index-info`: Calls `IndexInfoSource(iter_stdin_lines(stdin, null))` which in turn reads structured `mode SP type SP oid TAB path` lines from `stdin`.
   `--stdin`: Calls `FileArgsSource(relative stdin paths, add, remove, force_remove, chmod, worktree, blobs)` which in turn performs everything given the relative paths and performs a suitable add / remove / force remove / `chmod` etc.
   `--refresh`: Calls `RefreshSource(paths or all-tracked, worktree)` which in turn refreshes the index or the worktree.
   Default is `--stdin`.
5. **Apply the mutation stream**:
   For each `mutation in source.mutations(idx)`, call `mutation.apply(idx)`. Which applies the changes on the mutation to the index.
   > **Note**:
   > A mutation is a small, immutable value object that represents **one atomic change to the in-memory `Index`**.
   > "Set this entry", "remove this path", "refresh this entry's stat", "flip the exec bit". It's not the change itself, it's the description of a change, upon `mutation.apply(idx)` the change is applied.
6. **Save Index**:
   `IndexManager.save(idx)`.
7. **Return exit code**.

---
##### `vcs write-tree`

`Write-tree` is a pure index to tree *projection*. It reads the index, interprets the flat path list as a directory hierarchy, recursively encodes each directory as a `tree` object, stores them in the object database and returns the root tree oid.

> **Note**:
> Create a tree object from the current index contents.

> **Tree**:
> A directory snapshot, is an object, an ordered list of `<mode> <type> <oid>\t<name>` entries.

1. **Load index**:
   `IndexManager.load()`, which loads the `Index`.
2. **Build tree graph**:
   `TreeBuilder(objects).build(idx)`:
   ==Verify every blob oid in the index exists in the object store==.
3. **Write bottom-up**:
   Perform a depth first and `hash_and_store_tree(...)` the parents after `hash_and_maybe_store(...)` children so parents know their children's oids.
4. **Emit root oid**:
   Print the root tree oid to `stdout`.
5. **Return exit code**

---
##### `vcs read-tree`

`Read-tree` is the inverse of `write-tree`, A worktree is *projected* to the `Index`. Where `read-tree` packs a tree, while maintaining its hierarchy, down into a flat index entries.

> **Note**:
> Read tree information from a tree-ish object into the index, replacing its contents.

> **Tree-ish**:
> Any revision that resolves to a tree (a tree oid, or a commit, whose root tree is extracted).

1. **Parse args and validate**
2. **Choose entry source**
   `--empty`: Empty list, no object lookup.
   `<tree-ish>`: Resolve the revision expression to oid, then read the object, then assert `type == "tree"`, then flatten it through `TreeFlattener(objects).flatten(tree_obj)`.
3. **Flatten Recursively**:
   `TreeFlattener.flatten` walks the tree in a depth-first fashion. Each `tree` entry in a tree is itself read and recursed, each object entry becomes an `IndexEntry(path, oid, mode, EMPTY_STAT)`.
4. **`--dry-run`**:
   Stop at this step if this option is passed.
5. **Replace index**:
   `IndexManager.save(Index(entries))`. A collective replacement. Prior entries are discarded, <u>no merge</u>.
6. **Return exit code**.

---
##### `vcs update-ref`

`Update-ref` is a guarded, compare-and-swap-ref mutation. The command's whole job is to express *what must currently be true* (`Guard`) alongside *what should become true* (`new-oid` / delete).
`RefReader` resolves the current value, `Gaurd.check` validates the precondition, and the branch file is replaced atomically.
`HEAD` is treated as a symbolic "alias", writing `HEAD` naturally dereferences to `refs/heads/main`. The phyisical write always lands on `refs/heads/main` as well.

> **Note**:
> Safely update or delete the object name stored in a ref, with an optional compare-and-swap guard.

> **ref**:
> A named pointer to an oid, stored under `.vcs/refs/`; `HEAD` is a sumbolic ref pointing at `refs/heads/main`.

1. **Parse and validate**
2. **Determine mode and shape**
   *Delete mode*: `<ref> [<old-oid>]`,
   *Update mode*: `<ref> <new-oid> [<old-oid>]`,
3. **Parse `<old-oid>` into a `Gaurd`**:
   Check if absent: `NoGuard`, the `ref` is overwritten regardless of its current value (or absence).
   If `"0"*40` ref must not exist yet.
   If a 40-hex != `"9"*40` then `RequireOid(oid)`, ref must currently equal `oid`.
   Anything else should raise error.
4. **Validate again**:
   `<ref>` ∈ `ACCEPTED_REFS`. Accepted refs are `refs/heads/main` and `HEAD`.
   Delete mode cannot pair with `RequireAbsent`.
   Update mode: `<new-oid>` must be full 40-hex and non-zero; zero-oid is delete-only.
5. **Execute through**:
   *Update*: `refs.update(ref, new_oid, guard)`
   *Delete*: `refs.delete(ref, guard)`
6. **Inside the `RefWriter`**:
   *SET* `current = reader.resolve(ref)`, which resolves symbolic refs (`HEAD` to `refs/heads/main`) and resolves the ref to oid (peeling in a sense).
   *DO* `guard.check(ref, current)` and raise error on mismatch.
   *DO* `branch.write(new_oid)` or `branch.delete()` which atomically replaces and or unlinks.
7. **Return exit code**

---
##### `vcs rev-parse`

> **Note**:
> Resolve revision expressions (`HEAD`, `HEAD~2`, `HEAD^{tree}`, `<commit>:<path>`, oid prefixes) into full object IDs.

> **Revision expression**:
> Any human-friendly name that resolves to a repository object; the syntax includes refs, oid prefixes, and parent / path steps.

1. **Parse and validate**
2. **For each `<rev>`**
   Hand it to `RevisionResolver.resolver(expr)` then:
   *DO* parse the expression into `base` + ordered suffixes (`-n` parent step, `^n` parent step, `^{type}` peel, `:path` path-in-tree). `@` aliases to `HEAD`.
   *DO* resolve the base trying `RefLookup` which fetches head through `HEAD` or `refs/heads/main`.
   *APPLY* each revision suffix:
	- `-n` / `^n`: read the commit, step to `parents[0]` n times,
	- `^{commit|tree|object}`: Peel fits, then take its parent tree.
	- `:path`: Walk from the commit's parent down the path components via `lookup_path`. For example `HEAD~2:src/main.py` returns the oid of `main.py` two commits back.
3. **Print**:
   One resolved 40-hex oid per line to `stdout`.
4. **Return exit**.

---
##### `vcs checkout-index`

`Checkout-index` is the index to worktree projects. It reads the index, fetches each selected entry's blob from the object store, and writes it to the working tree.
Respecting `--force` (overwrite policy), `--prefix` (relocation), and `q` (silence). HEAD and refs aren't consulted, nor are they altered.
Since the objects are restored from the index, no additional staging is necessary.

> **Note**:
> *Copy files from the index to the working tree*. Copies all listed files from the index to the working directory (not overwriting existing files).

> **Checking out**:
> The action of updating all or part of the working tree with a tree object or blob from the object database.

1. **Parse and validate**
2. **Validate**:
   Three path sources:
   `-a`, `--stdin` explicit paths which are mutually exclusive.
   `-z` requires `--stdin`.
3. **Determine path set**:
   Either of the following three:
	- `-a`: means every entry in the index.
	- `--stdin`: means paths are in the `stdin`, split by `LF` or `NUL` (per `-z`), normalize each to relative directories.
	- Use explicit paths as given.
4. **Load index**:
   `IndexManager.load()`
5. **Per-entry checkout**:
   `IndexCheckout(objects, writer).checkout(idx, paths, force, prefix)`:
	- Reject unsupported modes (symlinks, gitlink, tree).
	- Read the blob from the object store; asset it's a `blob`.
	- Compute target path: `prefix + entry.path`.
	- If the target already exists and `not --force` the record `skipped_exits` and skip it.
	- Otherwise write the blob byets, setting executable bit per mode (`0o100755` is the executable mode).
	- Record `written` / `overwritten` based on prior existence.
	- If the given path wasn't in the index record `akipped_not_in_index`.
6. **Report (unless `-q`)*
7. **Return exit code**

---
