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



---
##### `vcs reset <spec>`



---
##### `vcs restore <spec>`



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

---
## Necessary Infrastructures

%%
Select a few most necessary infrastructure including from within every plumbing command.
%%

---