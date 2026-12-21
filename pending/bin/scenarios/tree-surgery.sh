#!/usr/bin/env bash
# tree-surgery.sh — index ↔ tree projection, both directions
#
# Plumbing demos:
#   write-tree     :  index  →  tree oid       (encode entries as tree graph)
#   read-tree      :  tree   →  index          (flatten graph back to entries)
#   checkout-index :  index  →  worktree       (materialize entries as files)
#   reset --hard   :  combined index+worktree rebuild from a commit's tree
#
# Key invariant: write-tree and read-tree are inverses at the tree level.
#   write-tree(flatten(read-tree(T))) == T
#
# Usage: cd pending/  &&  bash bin/tree-surgery.sh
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
WORKDIR="$PROJECT_ROOT/tmp/script-tree-surgery"
EMPTY_TREE="4b825dc642cb6eb9a060e54bf8d69288fbee4904"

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

show_state() {
    local head head_tree idx_tree
    head=$("$VCS" rev-parse HEAD 2>/dev/null || echo "(unborn)")
    head_tree=$("$VCS" rev-parse 'HEAD^{tree}' 2>/dev/null || echo "(none)")
    idx_tree=$("$VCS" write-tree 2>/dev/null || echo "(none)")
    note "  HEAD         ${head:0:12}"
    note "  HEAD^{tree}  ${head_tree:0:12}"
    note "  write-tree   ${idx_tree:0:12}   ← the index's tree"
    if [ "$head_tree" = "$idx_tree" ]; then
        note "  → index  ==  HEAD's tree  (nothing staged)"
    elif [ "$idx_tree" = "$EMPTY_TREE" ]; then
        note "  → index is EMPTY"
    else
        note "  → index  !=  HEAD's tree  (staged changes present)"
    fi
}

# ========================================================================
step 1 13 "setup — init + 3 files + commit"
note "create a.txt, b.txt, sub/c.txt; add all; commit → C1"
"$VCS" init
echo "a-v1" > a.txt
echo "b-v1" > b.txt
mkdir -p sub
echo "c-v1" > sub/c.txt
"$VCS" add a.txt b.txt sub/c.txt
C1=$("$VCS" commit -m "c1")
note ""
note "→ C1 = ${C1:0:12}...   (HEAD)"
note ""
note "worktree files:"
find . -type f -not -path './.vcs/*' | sort | sed 's/^/      /'
note ""
show_state
pause

# ========================================================================
step 2 13 "write-tree == HEAD^{tree} — the index mirrors HEAD"
T1=$("$VCS" rev-parse 'HEAD^{tree}')
WT=$("$VCS" write-tree)
note "cmd:  vcs rev-parse HEAD^{tree}   →  $T1"
note "cmd:  vcs write-tree              →  $WT"
note ""
if [ "$T1" = "$WT" ]; then
    note "  ✓ SAME oid"
else
    note "  ✗ DIFFERENT"
fi
note ""
note "→ the index and HEAD^{tree} point to the same tree object."
note "  nothing is staged.  the index is a faithful copy of HEAD."
pause

# ========================================================================
step 3 13 "modify + add → write-tree changes (index diverges)"
echo "a-v2" > a.txt
"$VCS" add a.txt
WT2=$("$VCS" write-tree)
note "cmd:  echo 'a-v2' > a.txt"
note "cmd:  vcs add a.txt"
note "cmd:  vcs write-tree              →  ${WT2:0:12}..."
note ""
if [ "$WT2" != "$T1" ]; then
    note "  → new tree oid  —  differs from HEAD^{tree}"
    note ""
    note "  → the index now has a-v2 for a.txt (HEAD has a-v1)"
    note "  → write-tree exposes the staged state as a different tree oid"
fi
pause

# ========================================================================
step 4 13 "read-tree --empty — wipe the index"
note "cmd:  vcs read-tree --empty"
"$VCS" read-tree --empty
WT3=$("$VCS" write-tree)
note "cmd:  vcs write-tree              →  $WT3"
note ""
if [ "$WT3" = "$EMPTY_TREE" ]; then
    note "  → empty tree oid = $EMPTY_TREE"
    note "  → the index is now completely empty"
fi
note ""
note "note: worktree files were NOT touched:"
note "  a.txt     = $(cat a.txt)"
note "  b.txt     = $(cat b.txt)"
note "  sub/c.txt = $(cat sub/c.txt)"
note ""
note "→ read-tree replaced the index only; no worktree writes occurred."
pause

# ========================================================================
step 5 13 "read-tree <T1> — restore index from C1's tree"
note "cmd:  vcs read-tree $T1"
"$VCS" read-tree "$T1"
WT4=$("$VCS" write-tree)
note "cmd:  vcs write-tree              →  $WT4"
note ""
if [ "$WT4" = "$T1" ]; then
    note "  ✓ write-tree == HEAD^{tree} again"
fi
note ""
note "→ the index was rebuilt from C1's tree object. read-tree flattened"
note "  the tree graph back into the flat entry list."
note ""
note "note: worktree a.txt is still a-v2:"
note "  a.txt = $(cat a.txt)"
note "  (index has a-v1; worktree has a-v2 → unstaged modification)"
pause

# ========================================================================
step 6 13 "read-tree --dry-run — validate without saving"
"$VCS" read-tree --empty
WT_E=$("$VCS" write-tree)
note "first:  vcs read-tree --empty      →  index empty"
note "        write-tree                 →  ${WT_E:0:12}..."
note ""
note "cmd:  vcs read-tree --dry-run $T1"
"$VCS" read-tree --dry-run "$T1"
WT_AFTER=$("$VCS" write-tree)
note "cmd:  vcs write-tree              →  $WT_AFTER"
note ""
if [ "$WT_AFTER" = "$EMPTY_TREE" ]; then
    note "  ✓ dry-run did NOT save — index still empty"
    note "  → the tree was validated, the index untouched"
fi
note ""
note "cmd:  vcs read-tree $T1            (for real, no --dry-run)"
"$VCS" read-tree "$T1"
WT_FINAL=$("$VCS" write-tree)
note "cmd:  vcs write-tree              →  $WT_FINAL"
note ""
if [ "$WT_FINAL" = "$T1" ]; then
    note "  ✓ now the index matches HEAD's tree"
fi
pause

# ========================================================================
step 7 13 "read-tree rejects non-tree objects"
note "what: read-tree requires a TREE object; commits/blobs fail"
note ""
RC=0
ERR=$("$VCS" read-tree "$C1" 2>&1) || RC=$?
note "cmd:  vcs read-tree $C1        (a COMMIT oid)"
note "      exit=$RC"
printf '%s\n' "$ERR" | sed 's/^/      /'
note ""
BLOB=$("$VCS" rev-parse 'HEAD:a.txt')
RC=0
ERR=$("$VCS" read-tree "$BLOB" 2>&1) || RC=$?
note "cmd:  vcs read-tree $BLOB    (a BLOB oid)"
note "      exit=$RC"
printf '%s\n' "$ERR" | sed 's/^/      /'
note ""
note "→ read-tree wants a TREE oid — use  rev-parse 'HEAD^{tree}'  to get one."
note "→ unlike git, our read-tree does not peel commits; the caller must."
pause

# ========================================================================
step 8 13 "checkout-index -a (no -f) — existing files skipped"
note "state: index = C1's tree (a-v1, b-v1, sub/c-v1)"
note "       worktree a.txt = a-v2 (modified, not staged)"
note ""
note "cmd:  vcs checkout-index -a"
RC=0
OUT=$("$VCS" checkout-index -a 2>&1) || RC=$?
note "      exit=$RC"
note "      output:"
if [ -n "$OUT" ]; then
    printf '%s\n' "$OUT" | sed 's/^/        /'
else
    note "        (none)"
fi
note ""
note "→ all 3 files exist → all skipped. a.txt is STILL a-v2."
note "  a.txt = $(cat a.txt)"
note "→ without -f, checkout-index never overwrites."
pause

# ========================================================================
step 9 13 "checkout-index -a -f — force overwrite from index"
note "cmd:  vcs checkout-index -a -f"
RC=0
OUT=$("$VCS" checkout-index -a -f 2>&1) || RC=$?
note "      exit=$RC"
note ""
note "→ files now overwritten with index content:"
note "  a.txt     = $(cat a.txt)   (was a-v2, now a-v1 from index)"
note "  b.txt     = $(cat b.txt)"
note "  sub/c.txt = $(cat sub/c.txt)"
note ""
note "→ index and worktree now agree again"
pause

# ========================================================================
step 10 13 "reset --hard HEAD — combined index+worktree rebuild"
note "what: modify a.txt, add it (staged), then reset --hard HEAD"
echo "a-v3" > a.txt
"$VCS" add a.txt
note ""
note "state after modify+add:"
show_state
note ""
note "cmd:  vcs reset --hard HEAD"
"$VCS" reset --hard HEAD
note ""
note "state after reset --hard:"
show_state
note ""
note "→ HEAD unchanged; index rebuilt from HEAD's tree (a-v1);"
note "  worktree overwritten with a-v1"
note "  a.txt = $(cat a.txt)"
note ""
note "→ reset --hard = read-tree + checkout-index -a -f + extras deletion."
note "  one command, all three layers."
pause

# ========================================================================
step 11 13 "checkout-index --prefix=out/ -a — materialize elsewhere"
note "what: same index, but write under out/ instead of repo root"
mkdir -p out/sub
note "cmd:  mkdir -p out/sub   (create target directories first)"
note "cmd:  vcs checkout-index --prefix=out/ -a"
RC=0
OUT=$("$VCS" checkout-index --prefix=out/ -a 2>&1) || RC=$?
note "      exit=$RC"
note ""
note "→ files materialized at:"
find out -type f | sort | sed 's/^/      /'
note ""
note "→ contents mirror the index (which matches HEAD):"
note "  out/a.txt     = $(cat out/a.txt)"
note "  out/b.txt     = $(cat out/b.txt)"
note "  out/sub/c.txt = $(cat out/sub/c.txt)"
note ""
note "→ same index, different destination. root worktree untouched."
note "→ NOTE: parent dirs of --prefix targets must exist beforehand."
pause

# ========================================================================
step 12 13 "empty index + checkout-index -a — nothing happens"
note "cmd:  vcs read-tree --empty"
"$VCS" read-tree --empty
note "cmd:  vcs checkout-index -a"
RC=0
OUT=$("$VCS" checkout-index -a 2>&1) || RC=$?
note "      exit=$RC"
if [ -z "$OUT" ]; then
    note "      (no output)"
else
    note "      output: $OUT"
fi
note ""
note "→ index is empty → 0 entries to iterate → checkout does nothing"
note ""
note "worktree files are intact:"
note "  a.txt     = $(cat a.txt)"
note "  b.txt     = $(cat b.txt)"
note "  sub/c.txt = $(cat sub/c.txt)"
note ""
note "→ checkout-index never DELETES files (that's reset --hard's job)"
pause

# ========================================================================
step 13 13 "summary"
note ""
note "  index    ──write-tree────▶   tree oid"
note "  tree oid ──read-tree─────▶   index"
note "  index    ─checkout-index─▶   worktree"
note "  tree oid ─reset --hard───▶   index + worktree"
note ""
note "  write-tree      reads the INDEX   →  returns a tree oid"
note "  read-tree       reads a TREE oid  →  REPLACES the INDEX"
note "  checkout-index  reads the INDEX   →  writes WORKTREE files"
note "  reset --hard    reads a commit's tree → REPLACES INDEX + WORKTREE"
note ""
note "  key distinctions:"
note "    • read-tree requires a TREE oid, not a commit or ref"
note "      use  vcs rev-parse 'HEAD^{tree}'  to obtain one"
note "    • checkout-index without -f refuses to overwrite existing files"
note "    • checkout-index never deletes files"
note "    • read-tree --dry-run validates without replacing the index"
note "    • read-tree --empty + write-tree = the empty tree oid"
note "      ($EMPTY_TREE)"
note ""
note "repo left in:  $WORKDIR"
echo
)


