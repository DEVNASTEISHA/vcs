#### NAME

`vcs-update-ref` — Update the object name stored in a ref safely.

---
#### SYNOPSIS

```SYNOPSIS
vcs update-ref [-m <reason>] [--no-dref] -d <ref> [<old-oid>]
vcs update-ref [-m <reason>] [--no-deref] [--create-reflog] <ref> <new-oid>
			   [<old-oid>]
vcs  update-ref [-m <reason>] [--no-deref] --stdin [-z] [--batch-updates]
```

---
#### DESCRIPTION

Given two arguments, stores the `<new-oid>` in the `<ref>`, possibly dereferencing the symbolic refs. E.g.
```bash
# updates the current branch head to the new object
vcs update-ref HEAD <new-oid>
```

Given three arguments, stores the `<new-oid>` in the `<ref>`, possibly dereferencing the symbolic refs, after verifying the current value of the `<ref>` matches `<old-oid>`.

```bash
# updates the main branch head to <new-oid> only if its current value is <old-oid>
vcs update-ref refs/heads/main <new-oid> <old-oid>
```

> **Note**:
> You can specify 40 "0" or an empty string as `<old-oid>` to make sure that the ref you are creating does not exist.

No symbolic refs are supported unlike `git-symbolic-ref` and symbolic-ref related options.

> **Note**:
> The `stdin` and a few other options of `update-ref` deal with `symbolic-ref`s. For example:
> - `--no-dref`: when give, `<ref>` itself is overwritten, rather than the result of the following the symbolic pointers.
> - `--stdin symref-*` commands: to `update`, `create`, `delete`, and `verify`.
> 
> ==🔴None of the `symbolic-ref` related commands are going to be implemented==.

- With `-d`, it deletes the named `<ref>` after verifying that is still contains `<old-oid>`.
	> ==🟡This is going to be implemented as long as it doesn't violate one-branch-no-merge design==.
- With `--stdin`, `update-ref` reads instructions from standard input and performs all modifications together. Specify commands of the form:
	- `update SP <ref> SP <new-oid> [SP <old-oid>] LF`
	- `create SP <ref> SP <new-oid> LF`
	- `delete SP <ref> [SP <old-oid>] LF`
	- `verify SP <ref> [SP <old-oid>] LF`
	- `option SP <opt> LF`
	- `start LF`
	- `prepare LF`
	- `commit LF`
	- `abort LF`
> ==🟡These are all going to be implemented as long as they don't violate one-branch-no-merge design==.

- Alternatively, use `-z` to specify in NUL-terminated format, without quoting:
	- `update SP <ref> SP <new-oid> [SP <old-oid>] NUL`
	- `create SP <ref> SP <new-oid> NUL`
	- `delete SP <ref> [SP <old-oid>] NUL`
	- `verify SP <ref> [SP <old-oid>] NUL`
	- `option SP <opt> NUL`
	- `start NUL`
	- `prepare NUL`
	- `commit NUL`
	- `abort NUL`
	- In this format, use 40 "0" to specify a zero value, and use the empty string to specify a missing value.
	  In either format, values can be specified in any format that VCS recognizes as an object name. Commands in any other format or a repeated `<ref>` produce an error. Command meanings are given below.
> ==🟡This is a fine practice and better be implemented==.
- With `--create-reflog`, `update-ref` will create a reflog for each ref even if one would not ordinarily be created.
	> ==🔴This is not going to be implemented as we have decided on leaving this be==.
- With `--batch-updates`, `update-ref` executes the updates in a batch but allows individual updates to fail due to invalid or incorrect user input.
  Applying only the successful updates.
  However, system-related errors, such as I/O failures or memory issues, will result in a  full failure of all batched updates.
  Any failed updates will be reported in the following:
  `rejected SP (<old-oid> | <old-target>) SP (<new-oid> | <new-target>) SP <rejection-reason> LF`
	> ==🟣This option can be implemented, though I don't know whether it's necessary or not==.

---
#### Command Meanings

**`update`**
- Set `<ref>` to `<new-oid>` after verifying `<old-oid>`, if given.
- Specify a zero `<new-oid`> to ensure the ref does not exist after the update and/or a zero `<old-oid>` to make sure the ref does not exist before the update.

**`create`**
- Create `<ref>` with `<new-oid>` after verifying that it does not exist.
- The given `<new-oid>` may not be zero.

**`delete`**
- Delete `<ref>` with `<new-oid>` after verifying that it exists with `<old-oid>`, if given.
- If given, `<old-oid>` may not be zero.

**`option`**
- Modify the behavior of the next command naming a `<ref>`.
- The only valid options is `no-dref` to avoid dereferencing a symbolic ref.
  > **Note**: Since no `symbolic-ref` is in the design, `no-dref` is useless.

**`start`**
- Start a transaction.
- In contrast to a non-transactional session, a transaction will automatically abort if the session ends without an explicit commit.
- This command may create a new empty transaction when the current one has been committed or aborted already.

**`prepare`**
- Prepare to commit the transaction.
- This will create lock files for all queued reference updates.
- If one reference could not be locked, the transaction will be aborted.

**`commit`**
- Commit all reference updates queued for the transaction, ending the transaction.

**`abort`**
- Abort the transaction, releasing all locks of the transactions in prepared state.

> **Note**:
> If all `<ref>`s can be locked with matching `<old-oid`>s simultaneously, all modifications are performed.
> Otherwise, no modifications are performed.
> Note that while each individual `<ref>` is updated or deleted atomically, a concurrent reader may still see a subset of the modifications.

---
#### FINAL DECISIONS

- **HEAD**
	- `.vcs/HEAD` stores `ref: refs/heads/main\n`.
	- `.vcs/refs/heads/main` stores the oid.
	- `update-ref HEAD` dereferences to `refs/heads/main`.
- **Fixed Branch Name**
	- Only `HEAD` and `refs/heads/main` are accepted.
	- Other ref names (`refs/heads/*`, `refs/tags/*`, `refs/remotes/*`) rise `ArgParseError`.
- **To Implement**
	- `update-ref <ref> <new-oid>`,
	- `update-ref <ref> <new-oid> <old-oid>`,
	- `update-ref -d <ref> [<old-oid>]`,
	- guard sentinels (zero-oid or empty string), atomic write.
- **To Skip**
	- `-m`,
	- `--create-reflog`,
	- `--no-deref`,
	- `--stdin` (all commands),
	  > **Note**:
	  > *because no porcelain consumer moves more than one ref per invocation*.
	- `-z`,
	- `--batch-updates`,
	- all `symref-*`.
	- No reflog is written or read anywhere in the project.
- **OID Resolution**
	- full 40-hex only; zero sentinel allowed only in `<old-oid>` and only on argv guard positions.
	- `<new-oid>` must be a non-zero full oid.
	- No prefix resolution, that belongs to `rev-parse`.
- **`--no-deref`**
	- rejected.
	- writing HEAD literally would break the branch.
	- no safe use in single-branch design.
- **`<new-oid>` = zero on argv**
	- rejected.
	- deletion goes through `-d`.