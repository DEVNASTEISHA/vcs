#!/usr/bin/env bash
# navigate-history.sh — read-only travel through the commit chain,
#                        then move HEAD backward / forward / arbitrary
#                        with reset --soft and saved oids.
#
# Invariant demonstrated throughout:
#   rev-parse / rev-list  → read-only, no state changes
#   reset --soft          → HEAD moves only; index + worktree untouched
#
# Usage: cd pending/  &&  bash bin/navigate-history.sh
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
WORKDIR="$PROJECT_ROOT/tmp/script-navigate-history"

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
    local head head_tree idx_tree nt_lines
    head=$("$VCS" rev-parse HEAD 2>/dev/null || echo "(unborn)")
    head_tree=$("$VCS" rev-parse 'HEAD^{tree}' 2>/dev/null || echo "(none)")
    idx_tree=$("$VCS" write-tree 2>/dev/null || echo "(none)")
    nt_lines=$(wc -l < note.txt 2>/dev/null || echo 0)
    note "HEAD:          ${head:0:12}"
    note "HEAD^{tree}:   ${head_tree:0:12}"
    note "write-tree:    ${idx_tree:0:12}   (index tree)"
    if [ "$head_tree" = "$idx_tree" ]; then
        note "index vs HEAD: MATCH  (index matches HEAD's tree)"
    else
        note "index vs HEAD: DIFFER (index has staged changes)"
    fi
    note "worktree note.txt: $nt_lines lines"
}

try_rev_parse() {
    local out
    if out=$("$VCS" rev-parse "$1" 2>&1); then
        note "  ✓ $1"
        note "      → $out"
    else
        note "  ✗ $1"
        note "      $out"
    fi
}

# ========================================================================
step 1 15 "setup — init + first commit"
"$VCS" init
echo "line1" > note.txt
"$VCS" add note.txt
C1=$("$VCS" commit -m "c1: line1")
note "→ C1 = ${C1:0:12}..."
note ""
note "next:  build 4 more commits by appending lines to note.txt"
pause

# ========================================================================
step 2 15 "build commits 2–5"
note "what: append a line to note.txt, add, commit — repeated"
for n in 2 3 4 5; do
    echo "line$n" >> note.txt
    "$VCS" add note.txt
    case $n in
        2) C2=$("$VCS" commit -m "c2: line2");;
        3) C3=$("$VCS" commit -m "c3: line3");;
        4) C4=$("$VCS" commit -m "c4: line4");;
        5) C5=$("$VCS" commit -m "c5: line5");;
    esac
    note "  c$n → $(eval echo \${C$n} | cut -c1-12)..."
done
note ""
note "next:  see all 5 oids side by side"
pause

# ========================================================================
step 3 15 "the five commits — as saved in variables"
note "C1 = $C1"
note "C2 = $C2"
note "C3 = $C3"
note "C4 = $C4"
note "C5 = $C5"
note ""
note "C5 is HEAD. Each commit's parent is the previous one."
note "note.txt grows:  c1 has 1 line, c5 has 5 lines"
note ""
note "next:  walk the chain with rev-list (read-only)"
pause

# ========================================================================
step 4 15 "rev-list HEAD — the full chain"
note "cmd:  vcs rev-list HEAD"
"$VCS" rev-list HEAD | sed 's/^/      /'
note ""
note "→ newest first (c5, c4, c3, c2, c1). HEAD did NOT move."
note "next:  rev-list options"
pause

# ========================================================================
step 5 15 "rev-list flags — count / reverse / max-count / skip"
note "cmd:  vcs rev-list --count HEAD"
note "      → $("$VCS" rev-list --count HEAD)   (5 commits in the chain)"
note ""
note "cmd:  vcs rev-list --reverse HEAD"
"$VCS" rev-list --reverse HEAD | sed 's/^/      /'
note "      (oldest first)"
note ""
note "cmd:  vcs rev-list -n 2 HEAD"
"$VCS" rev-list -n 2 HEAD | sed 's/^/      /'
note "      (only the 2 newest)"
note ""
note "cmd:  vcs rev-list --skip=2 HEAD"
"$VCS" rev-list --skip=2 HEAD | sed 's/^/      /'
note "      (skip the 2 newest, show the rest)"
note ""
note "cmd:  vcs rev-parse HEAD~2          (resolve the expression first)"
START=$("$VCS" rev-parse HEAD~2)
note "      → ${START:0:12}..."
note "cmd:  vcs rev-list \$START         (then feed the oid to rev-list)"
"$VCS" rev-list "$START" | sed 's/^/      /'
note "      (start from HEAD~2 — chain is shorter: c3, c2, c1)"
note ""
note "→ still read-only. HEAD still at C5."
note "next:  rev-parse — resolving named revisions"
pause

# ========================================================================
step 6 15 "rev-parse refs — HEAD, @, refs/heads/main"
note "what: three names for the same thing"
try_rev_parse 'HEAD'
try_rev_parse '@'
try_rev_parse 'refs/heads/main'
note ""
note "→ all three resolve to $C5 (C5 = HEAD)"
note "next:  parent-stepping with ~N"
pause

# ========================================================================
step 7 15 "rev-parse parent steps — ~1 through ~5"
try_rev_parse 'HEAD~1'
try_rev_parse 'HEAD~2'
try_rev_parse 'HEAD~3'
try_rev_parse 'HEAD~4'
note ""
note "expected failure — walking past the root commit:"
try_rev_parse 'HEAD~5'
note ""
note "→ HEAD~N walks N parent links back. C5~4 = C1. HEAD~5 fails."
note "next:  ^ is ~1 in a linear history"
pause

# ========================================================================
step 8 15 "rev-parse ^ and ^{tree}"
note "cmd:  vcs rev-parse HEAD^"
note "      → $("$VCS" rev-parse 'HEAD^')"
note "  (in a single-parent history, ^ == ~1)"
note ""
note "cmd:  vcs rev-parse HEAD^{tree}"
note "      → $("$VCS" rev-parse 'HEAD^{tree}')"
note "  (peel commit → its root tree)"
note ""
note "cmd:  vcs rev-parse HEAD~4^{tree}"
note "      → $("$VCS" rev-parse 'HEAD~4^{tree}')"
note "  (c1's tree — different, because c1's note.txt has 1 line)"
note ""
note "next:  rev-parse :path — the blob at a path"
pause

# ========================================================================
step 9 15 "rev-parse :path — same path, different commits"
note "cmd:  vcs rev-parse HEAD:note.txt"
note "      → $("$VCS" rev-parse 'HEAD:note.txt')"
note "      (blob oid of note.txt at C5 — 5 lines)"
note ""
note "cmd:  vcs rev-parse HEAD~4:note.txt"
note "      → $("$VCS" rev-parse 'HEAD~4:note.txt')"
note "      (blob oid of note.txt at C1 — 1 line)"
note ""
note "→ different oids: the tree entry name is the same but the content differs"
note "next:  short prefixes and saved-oid compositions"
pause

# ========================================================================
step 10 15 "rev-parse — short prefixes and composed expressions"
note "cmd:  vcs rev-parse <8-char prefix of C3>"
PREFIX="${C3:0:8}"
try_rev_parse "$PREFIX"
note ""
note "cmd:  vcs rev-parse <saved C5 oid>~3   (compose a saved oid with ~N)"
try_rev_parse "${C5}~3"
note ""
note "cmd:  vcs rev-parse <saved C4 oid>~1"
try_rev_parse "${C4}~1"
note ""
note "→ rev-parse composes: full oid + parent step = resolved oid"
note "next:  now we MOVE HEAD — with reset --soft"
pause

# ========================================================================
step 11 15 "reset --soft HEAD~2 — move HEAD backward, touch nothing else"
note "cmd:  vcs reset --soft HEAD~2"
"$VCS" reset --soft HEAD~2
note ""
note "→ HEAD is now C3 (back 2):"
show_state
note ""
note "→ index and worktree are UNCHANGED — still 5-line note.txt"
note "→ index DIFFERS from HEAD's tree (index still reflects C5)"
note "next:  verify what history HEAD can now reach"
pause

# ========================================================================
step 12 15 "verify — reachability shrank"
note "cmd:  vcs rev-list HEAD"
"$VCS" rev-list HEAD | sed 's/^/      /'
note ""
note "→ only c3, c2, c1 — reachable from the new HEAD"
note "→ c4, c5 still exist in .vcs/objects/ (unreachable, not deleted)"
note "cmd:  vcs rev-list \$C5   (from a saved oid, the full chain is still there)"
"$VCS" rev-list "$C5" | sed 's/^/      /'
note ""
note "next:  reset --soft back to tip using the saved C5 oid"
pause

# ========================================================================
step 13 15 "reset --soft \$C5 — move HEAD forward via saved oid"
note "cmd:  vcs reset --soft $C5"
"$VCS" reset --soft "$C5"
note ""
note "→ HEAD is back at C5:"
show_state
note ""
note "→ index matches HEAD again (index never moved — it was already C5's tree)"
note "→ worktree still 5-line note.txt (never moved)"
note "next:  reset --soft \$C2 — jump to an arbitrary commit"
pause

# ========================================================================
step 14 15 "reset --soft \$C2 — arbitrary jump"
note "cmd:  vcs reset --soft $C2"
"$VCS" reset --soft "$C2"
note ""
note "→ HEAD is now C2 (jumped from C5 directly to C2):"
show_state
note ""
note "→ index still matches C5's tree (never moved)"
note "→ worktree still 5-line note.txt (never moved)"
note "→ HEAD's rev-list now shows only c2, c1:"
"$VCS" rev-list HEAD | sed 's/^/      /'
note ""
note "next:  reset --soft \$C5 once more — return to tip and summarize"
pause

# ========================================================================
step 15 15 "reset --soft \$C5 — return to tip + summary"
note "cmd:  vcs reset --soft $C5"
"$VCS" reset --soft "$C5"
note ""
show_state
note ""
note "────────────────────────────────────────────────────────────────"
note ""
note "INVARIANTS DEMONSTRATED:"
note "  rev-parse / rev-list  — never moved HEAD, index, or worktree"
note "  reset --soft X        — moved HEAD to X; index and worktree untouched"
note "  index stayed at C5's tree throughout"
note "  worktree note.txt stayed 5 lines throughout"
note ""
note "the moving parts:"
note "  HEAD = the only thing that moves with reset --soft"
note "  every reset --soft target resolves through rev-parse internally"
note "  saved oids remain valid after HEAD moves away and back"
note ""
note "repo left at tip (C5).  in:  $WORKDIR"
echo
)

