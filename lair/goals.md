### List of Commands to be Implemented

#### 1. `add` (Stage)
- [x] `hash-object -w`
- [x] `update-index --add`

#### 2. `un-add` (Unstage)
- [x] `read-tree`
- [x] `update-index --force-remove`

#### 3. `commit`
- [x] `write-tree`
- [x] `commit-tree`
- [x] `update-ref`
- [x] `cat-file`

#### 4. `reset`
- [x] `rev-parse`
- [x] `updat-ref`
- [x] `read-tree`
- [x] `checkout-index`

#### 5. `diff`
- [x] `diff-files`
- [x] `diff-index`
- [x] `diff-tree`
- [x] `update-index --refresh`

#### 6. `log`
- [x] `rev-list`
- [x] `cat-file -p`

#### 7. `status`
- [x] `update-index --refresh`
- [x] `diff-index --quite HEAD`
- [x] `diff-files`
- [x] `ls-files --others`

---
### (nasteisha) Immediate Goals

plumbing:
- [x] `cat-file -p`
- [x] `read-tree`
- [x] `update-ref`
- [x] `rev-parse`
- [x] `checkout-index`

porcelain:
- [x] `add`
- [x] `commit`
- [x] `restore`
- [x] `reset`

concluding things up:
- [x] prepare shell scripts for the given commands
- [ ] document both porcelain and plumbing commands
	- [ ] documentation includes (explains) infrastructures

---
### (Norossan) Immediate Goals

plumbing:
- [x] `rev-list` (recon + impl)
- [x] `diff-files` (recon + impl)
- [x] `diff-index` (recon + impl)
- [x] `diff-tree` (recon + impl)
- [x] `ls-files --others` (recon + impl)

porcelain:
- [x] `diff`
- [x] `log`
- [x] `status`

concluding things up:
- [x] prepare shell scripts for the given commands
	- (nasteisha) The `pending/vcs/` contains the contexts which makes the vcs directory usable as the shell script for the given commands.
	- (nasteisha) You just have to put `diff, log, status` contents there as well.
	- (nasteisha) I will also leave you bin folder along with a script called `vcs`. That is the wrapper.
- [ ] document both porcelain and plumbing commands
	- [ ] documentation includes (explains) infrastructures

---
