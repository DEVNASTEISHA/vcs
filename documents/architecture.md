## Abstract

The architecture of the project follows
- **a top-down design**,
	1. *The porcelain commands are researched first, and the combination of the commands are carefully selected so that in the end, with the selected porcelains, a baseline local version controlling could be possible*.
	2. *Then the underlying plumbings were researched, including the general mechanisms and the technical workflow of those plumbings, in addition to what purpose they serve*.
	3. *Later on, the use-cases were established which we refer to them as __Recons__.
	4. *Through these use-cases, we got capable of* <u><I>deriving</I></u> *essential infrastructres and later categorized them as __Buckets__*.
	5. *Through the concept of bucket were we able to adopt SOLID in the design*.
- **with a bottom-up implementation**.
	1. *The infrastructures, use-cases, and necessary design-relevant requirements were established on the paper. All we had to do was to bring them into reality. So the infrastructue was developed* <u><I>per pumbing-command</I></u>.
	2. *After finishing the required infrastructure of a certain plumbing command, the command itself was implemented. And since it was built on the infrastructure below, it was more akin to* <u><I>workflow orchestration</I></u>.
	3. *After finishing all of the plumbing commands, the procelains above were implemented*.
- **and a top-down total-dependancy**.
	1. *No porcelain can work without the plumbings below*.
	2. *No plumbing can work without the infrastructure below*.
	3. *Infrastructures are the standalone utilities that are provided to the layers above*.

Neither the plumbings nor the porcelains follow a certain rigid procedure. We've adopted Git's options in these commands, which enables flexible version controlling.

The unsaid goal of this project, other than making version controlling system, was to allow those services on top to orchestrate those below rather than have dedicated implementations. This brings in the concept of SOLID. The architecture is made sure to follow the SOLID principles strictly.

This compliance wasn't entirely due to the mandatory task given in the assignment's requirements. But more importantly, it was because designing the system as told (a top-down design, with a bottom-up implementation) without SOLID in mind, would be impossible.

From the SOLID, three principles were seriously followed: SRP, and DIP. To briefly elaborate on how these were employed in the development of the project:
- **DIP**:
  *DIP's adoption* <u><I>has happened naturally</u></I> *as a consequence of the top-down dependency stated earlier*.
- **SRP**:
  *SRP's adoption can be traced in the recons, and in the implmentations*.
  *For the commands that are part of the Git suit, the responsibilities and purposes were already established and we decided not to alter them*.
  *For the first-layer (infrastructure) the SRP is sensibly traceable*.

You can see how everything is built [[architecture.canvas|here]].

---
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
   ==🔴Blank==
7. **`vcs log <spec>`**:
   ==🔴Blank==
8. **`vcs diff <spec>`**:
   ==🔴Blank==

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
##### `vcs status`



---
##### `vcs log <spec>`



---
##### `vcs diff <spec>`



---
## Plumbings In Use

%%
Describe every plumbing in abstraction. Including the required main infrastructures.
The required main infrastructures should be mentioned for establishing the fundamentals of the next header which is about "Necessary Infrastructures".
%%

##### `vcs hash-object`

> **Note**:
> `hash-object` computes the object ID of a file or `stdin`, and optionally stores the resulting object.

> **Object**:
> Object is the fundamental unit of storage.

> **Object Store**:
> Object store is the database in which objects are stored.
##### `vcs cat-file`

> **Note**:
> Provide the contents, type, or size of an object. Or check its existence.

##### `vcs commit-tree`

> **Note**:
> A snapshot of a tree plus metadata (author, committer, message); points to a parent commit (may be null) and wraps around a tree.

##### `vcs update-index`

> **Index**:
> The binary file `.vcs/index` recording the entries (path, mode, oid, stat) for the next commit.

> **Note**:
> Register file contents in the index, or apply index-level operations (refresh, chmod, removal).

##### `vcs write-tree`

> **Note**:
> Create a tree object from the current index contents.

> **Tree**:
> A directory snapshot, is an object, an ordered list of `<mode> <type> <oid>\t<name>` entries.

##### `vcs read-tree`

> **Note**:
> Read tree information from a tree-ish object into the index, replacing its contents.

> **Tree-ish**:
> Any revision that resolves to a tree (a tree oid, or a commit, whose root tree is extracted).

##### `vcs update-ref`

> **Note**:
> Safely update or delete the object name stored in a ref, with an optional compare-and-swap guard.

> **ref**:
> A named pointer to an oid, stored under `.vcs/refs/`; `HEAD` is a sumbolic ref pointing at `refs/heads/main`.

##### `vcs rev-parse`

> **Note**:
> Resolve revision expressions (`HEAD`, `HEAD~2`, `HEAD^{tree}`, `<commit>:<path>`, oid prefixes) into full object IDs.

> **Revision expression**:
> Any human-friendly name that resolves to a repository object; the syntax includes refs, oid prefixes, and parent / path steps.


##### `vcs checkout-index`

> **Note**:
> *Copy files from the index to the working tree*. Copies all listed files from the index to the working directory (not overwriting existing files).

> **Checking out**:
> The action of updating all or part of the working tree with a tree object or blob from the object database.

---
## Necessary Infrastructures

%%
Select a few most necessary infrastructure including from within every plumbing command.
%%

---