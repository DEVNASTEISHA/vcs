#!/usr/bin/env bash
# first-commit-by-hand.sh — build the first commit with plumbing only
#
# No add, no commit, no reset, no restore. Every step uses a plumbing
# command (or plain shell) to build the commit object graph by hand:
#   init → hash-object -w → update-index --index-info →
#   write-tree → commit-tree → update-ref → cat-file / rev-parse / rev-list
#
# Usage: cd pending/  &&  bash bin/first-commit-by-hand.sh
# Pauses between steps — press Enter to continue.

set +u +e +H

if [ ! -x "./bin/vcs" ]; then
    echo "error: run from pending/ (cwd: $(pwd))" >&2
    return 1 2>/dev/null || exit 1
fi

(
set -euo pipefail
set +H

PROJECT_ROOT="$(pwd)"
VCS="$PROJECT_ROOT/bin/vcs"
WORKDIR="$PROJECT_ROOT/tmp/script-first-commit"

rm -rf "$WORKDIR"
mkdir -p "$WORKDIR"
cd "$WORKDIR"

step() {
    echo
    echo "════════════════════════════════════════════════════════════════"
    printf '  STEP %s/%s — %s\n' "$1" "$2" "$3"
    echo "════════════════════════════════════════════════════════════════"
}

note() { printf '  %s\n' "$@"; }

pause() {
    echo
    printf '  press Enter to continue... '
    read -r _ < /dev/tty || true
    echo
}

# ========================================================================
step 1 12 "init — create the .vcs repository"
note "what: create a fresh repository in $WORKDIR"
note "cmd:  vcs init"
"$VCS" init
note "→ .vcs/ laid out:"
note "    HEAD          (ref: refs/heads/main)"
note "    objects/      (empty)"
note "    refs/heads/   (empty)"
note ""
note "done:  empty repository, ready to accept objects"
note "next:  create a file in the working tree; we will hash it by hand"
pause

# ========================================================================
step 2 12 "create a file in the working tree"
note "what: put content in a.txt (nothing to do with the VCS yet)"
echo "hello" > a.txt
note "→ a.txt created (6 bytes: 'hello\\n')"
note ""
note "done:  one regular file exists in the worktree"
note "next:  hash a.txt and store it as a blob (hash-object -w)"
pause

# ========================================================================
step 3 12 "hash-object — compute and store the blob"
note "what: SHA-1 a.txt, encode as a blob, write to .vcs/objects/"
note "cmd:  vcs hash-object -w a.txt"
BLOB=$("$VCS" hash-object -w a.txt)
note "→ blob oid = $BLOB"
note "→ stored at .vcs/objects/${BLOB:0:2}/${BLOB:2}"
note ""
note "done:  blob stored — but the index does NOT know about a.txt yet"
note "next:  register the entry in the index via update-index --index-info"
pause

# ========================================================================
step 4 12 "update-index --index-info — register the entry"
note "what: feed one index-entry line on stdin:"
note "      <mode> <type> <oid> <TAB> <path>"
note "cmd:  printf '100644 blob <oid>\\ta.txt\\n' | vcs update-index --index-info"
printf '100644 blob %s\ta.txt\n' "$BLOB" | "$VCS" update-index --index-info
note ""
note "done:  the index now contains a.txt → $BLOB (mode 100644)"
note "next:  write-tree — turn the index into a tree object"
pause

# ========================================================================
step 5 12 "write-tree — build a tree object from the index"
note "what: convert the flat index entry into a directory tree"
note "cmd:  vcs write-tree"
TREE=$("$VCS" write-tree)
note "→ tree oid = $TREE"
note ""
note "done:  tree object created from the single index entry"
note "next:  commit-tree — wrap the tree in a commit object"
pause

# ========================================================================
step 6 12 "commit-tree — create a commit object"
note "what: wrap the tree in a commit — no parent (this is a root commit)"
note "      author/committer come from env vars (or default 'unknown')"
note "cmd:  vcs commit-tree <tree> -m \"first commit\""
COMMIT=$("$VCS" commit-tree "$TREE" -m "first commit")
note "→ commit oid = $COMMIT"
note ""
note "done:  commit object exists — but NOTHING points to it yet"
note "note:  HEAD is still unborn; this commit is unreachable for now"
note "next:  update-ref — point HEAD at the new commit"
pause

# ========================================================================
step 7 12 "update-ref — make HEAD point at the commit"
note "what: HEAD is symbolic (→ refs/heads/main); this writes the oid there"
note "cmd:  vcs update-ref HEAD <commit>"
"$VCS" update-ref HEAD "$COMMIT"
note "cmd:  vcs rev-parse HEAD        (verify)"
RESOLVED=$("$VCS" rev-parse HEAD)
note "→ HEAD resolves to $RESOLVED"
note ""
note "done:  HEAD → refs/heads/main → $COMMIT"
note "       the commit is now reachable — this is the 'first commit' moment"
note "next:  cat-file — inspect the three objects we built"
pause

# ========================================================================
step 8 12 "cat-file -p — read back the commit"
note "what: pretty-print the commit object"
note "cmd:  vcs cat-file -p <commit>"
"$VCS" cat-file -p "$COMMIT" | sed 's/^/      /'
note ""
note "done:  commit shows tree, author, committer, message, and NO parent line"
note "next:  cat-file -p on the tree"
pause

# ========================================================================
step 9 12 "cat-file -p — read back the tree"
note "what: pretty-print the tree object (one line per entry)"
note "cmd:  vcs cat-file -p <tree>"
"$VCS" cat-file -p "$TREE" | sed 's/^/      /'
note ""
note "done:  tree shows one entry: 100644 blob <oid>  a.txt"
note "next:  rev-parse + cat-file — read the blob via HEAD:a.txt"
pause

# ========================================================================
step 10 12 "rev-parse + cat-file — read the blob via HEAD:a.txt"
note "what: resolve HEAD:a.txt to its blob oid, then read the blob"
note "cmd:  vcs rev-parse HEAD:a.txt"
BLOB_FROM_HEAD=$("$VCS" rev-parse HEAD:a.txt)
note "→ $BLOB_FROM_HEAD"
note "cmd:  vcs cat-file -p <blob>"
"$VCS" cat-file -p "$BLOB_FROM_HEAD" | sed 's/^/      /'
note ""
note "done:  contents of a.txt come back out of the object database"
note "       oid matches what hash-object produced: $BLOB"
pause

# ========================================================================
step 11 12 "rev-list — the history"
note "what: walk commits reachable from HEAD (newest first)"
note "cmd:  vcs rev-list HEAD"
"$VCS" rev-list HEAD | sed 's/^/      /'
note ""
note "done:  one oid — a single root commit"
note "next:  summary — count the objects and recap"
pause

# ========================================================================
step 12 12 "summary — three objects, one commit, zero porcelain"
note "what: list the objects we created"
echo
find .vcs/objects -type f | sed 's|^\.vcs/objects/|      |'
echo
COUNT=$(find .vcs/objects -type f | wc -l | awk '{print $1}')
note "$COUNT objects in .vcs/objects/ — one blob, one tree, one commit"
note ""
note "  blob    ${BLOB:0:12}..."
note "  tree    ${TREE:0:12}..."
note "  commit  ${COMMIT:0:12}..."
note ""
note "everything above was reached with plumbing only:"
note "  init → hash-object → update-index --index-info → write-tree"
note "       → commit-tree → update-ref → cat-file / rev-parse / rev-list"
note ""
note "no add, no commit, no reset, no restore — the same objects"
note "produced, but by hand."
note ""
note "repo left in:  $WORKDIR"
echo
)

