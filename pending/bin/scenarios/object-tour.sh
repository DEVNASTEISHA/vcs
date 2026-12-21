#!/usr/bin/env bash
# object-tour.sh — tour the object database with hash-object / cat-file / commit-tree
#
# Pure object-database demo: no index, no refs, no HEAD.
#   hash-object  :  bytes → oid  (compute only, or compute + store with -w)
#   cat-file     :  oid   →  properties (type, size, exists, pretty, raw bytes)
#   commit-tree  :  tree + message + parent(s) → commit oid
#   rev-parse    :  oid prefix (≥4 hex) → full oid
#
# Usage: cd pending/  &&  bash bin/object-tour.sh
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
WORKDIR="$PROJECT_ROOT/tmp/script-object-tour"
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

# ========================================================================
step 1 16 "setup — init + a.txt, b.txt (no index, no refs)"
note "what: init the repo, create two files. We will only touch objects."
"$VCS" init
echo "hello" > a.txt
echo "world" > b.txt
note ""
note "a.txt = $(cat a.txt)   ($(wc -c < a.txt) bytes)"
note "b.txt = $(cat b.txt)   ($(wc -c < b.txt) bytes)"
note ""
note "note: after init, .vcs/objects/ is EMPTY."
note "  neither file is in the index; no refs exist."
note "  we will populate the object database by hand — that's the whole tour."
pause

# ========================================================================
step 2 16 "hash-object a.txt WITHOUT -w — compute, don't store"
note "cmd:  vcs hash-object a.txt"
OID_NOWRITE=$("$VCS" hash-object a.txt)
note "→ $OID_NOWRITE"
note ""
note "now check: is this object stored?"
RC=0
"$VCS" cat-file -e "$OID_NOWRITE" 2>/dev/null || RC=$?
if [ "$RC" -eq 0 ]; then
    note "  ✗ stored (unexpected)"
else
    note "  ✓ exit $RC → NOT stored"
fi
note ""
note "→ without -w, hash-object only computes the SHA-1. Nothing hits disk."
note "→ look: no files in .vcs/objects/:"
find .vcs/objects -type f 2>/dev/null | wc -l | awk '{print "      object files: " $1}'
pause

# ========================================================================
step 3 16 "hash-object a.txt WITH -w — compute AND store"
note "cmd:  vcs hash-object -w a.txt"
OID_A=$("$VCS" hash-object -w a.txt)
note "→ $OID_A"
note ""
if [ "$OID_A" = "$OID_NOWRITE" ]; then
    note "  ✓ same oid as step 2 — content-addressed: -w doesn't change the oid"
else
    note "  ✗ different oid (should be the same — content identical)"
fi
note ""
note "now check storage again:"
RC=0
"$VCS" cat-file -e "$OID_A" 2>/dev/null || RC=$?
if [ "$RC" -eq 0 ]; then
    note "  ✓ stored — cat-file -e succeeds"
fi
note ""
note "→ .vcs/objects/${OID_A:0:2}/${OID_A:2:38}  exists"
ls .vcs/objects/"${OID_A:0:2}"/ | sed 's/^/      /'
note ""
note "→ -w is the sole side effect: promote a computed oid to a stored object."
pause

# ========================================================================
step 4 16 "hash-object --stdin — content from stdin"
note "what: feed bytes on stdin; hash-object reads them as the object body"
note "cmd:  echo 'stdin-content' | vcs hash-object --stdin -w"
OID_STDIN=$(echo "stdin-content" | "$VCS" hash-object --stdin -w)
note "→ $OID_STDIN"
note ""
note "→ same command as before, but input comes from stdin instead of a file."
note "→ and note: 'echo' appends a newline; the oid depends on those bytes."
note ""
note "cmd:  echo 'same content' > c.txt; vcs hash-object -w c.txt"
echo "same content" > c.txt
OID_C=$("$VCS" hash-object -w c.txt)
note "→ $OID_C"
note ""
note "cmd:  echo 'same content' | vcs hash-object --stdin -w"
OID_C_STDIN=$(echo "same content" | "$VCS" hash-object --stdin -w)
note "→ $OID_C_STDIN"
if [ "$OID_C" = "$OID_C_STDIN" ]; then
    note "  ✓ identical oids — same bytes, same blob, regardless of source"
fi
pause

# ========================================================================
step 5 16 "hash-object --stdin-paths — one path per line"
note "what: read file paths from stdin, hash EACH file; print one oid per file"
note "cmd:  printf 'a.txt\\nb.txt\\n' | vcs hash-object --stdin-paths -w"
note ""
printf 'a.txt\nb.txt\n' | "$VCS" hash-object --stdin-paths -w | sed 's/^/      /'
note ""
note "→ two oids printed — one per file, in order"
note "  a.txt → blob; b.txt → blob (different content, different oids)"
note ""
note "→ this is hash-object's batch mode — useful for hashing a list without"
note "  one process per file."
pause

# ========================================================================
step 6 16 "hash-object -t — the type goes in the header, changes the oid"
note "what: -t <type> sets the object type in the header  'type SP len NUL body'"
note "      same bytes, different header → different SHA-1"
note ""
note "same empty content, three types:"
EMPTY_BLOB=$(printf '' | "$VCS" hash-object -t blob --stdin -w)
EMPTY_TREE_OBJ=$(printf '' | "$VCS" hash-object -t tree --stdin -w)
EMPTY_COMMIT=$(printf '' | "$VCS" hash-object -t commit --stdin -w)
note "  -t blob    → $EMPTY_BLOB"
note "  -t tree    → $EMPTY_TREE_OBJ"
note "  -t commit  → $EMPTY_COMMIT"
note ""
if [ "$EMPTY_TREE_OBJ" = "$EMPTY_TREE" ]; then
    note "  ✓ the empty tree matches the well-known constant:"
    note "    $EMPTY_TREE"
fi
note ""
note "→ 3 distinct oids — because the header (type + size) differs."
note "→ the body is identical (empty); only the header disambiguates."
note ""
note "craft a non-empty tree from a.txt's blob:"
BLOB_BYTES=$(echo "$OID_A" | sed 's/../\\x&/g')
TREE_A=$(printf "100644 a.txt\x00${BLOB_BYTES}" | "$VCS" hash-object -t tree --stdin -w)
note "  → tree oid = $TREE_A"
note "  (body: '100644 a.txt' + NUL + 20 raw bytes of a.txt's blob oid)"
pause

# ========================================================================
step 7 16 "cat-file -t and -s — type and size"
note "cmd:  vcs cat-file -t <oid>   (type)"
note ""
note "  blob:    $("$VCS" cat-file -t "$OID_A")"
note "  tree:    $("$VCS" cat-file -t "$TREE_A")"
note "  empty tree: $("$VCS" cat-file -t "$EMPTY_TREE_OBJ")"
note ""
note "cmd:  vcs cat-file -s <oid>   (size — byte length of the body)"
note ""
note "  a.txt blob:     $("$VCS" cat-file -s "$OID_A") bytes"
note "  b.txt blob:     $("$VCS" cat-file -s "$("$VCS" hash-object -w b.txt)") bytes"
note "  tree of a.txt:  $("$VCS" cat-file -s "$TREE_A") bytes"
note "  empty tree:     $("$VCS" cat-file -s "$EMPTY_TREE_OBJ") bytes"
note ""
note "→ -t says what kind of object; -s says how big its body is"
note "  (excluding the header)."
pause

# ========================================================================
step 8 16 "cat-file -e — exists check (silent)"
note "what: exit 0 if the object exists, 1 if not. No output."
note ""
note "for a STORED object:"
if "$VCS" cat-file -e "$OID_A" 2>/dev/null; then
    note "  cat-file -e $OID_A  →  exit 0  (exists)"
fi
note ""
note "for an object that was computed but NOT stored (from step 2):"
if "$VCS" cat-file -e "$OID_NOWRITE" 2>/dev/null; then
    note "  cat-file -e $OID_NOWRITE  →  exit 0  (exists — unexpected)"
else
    note "  cat-file -e $OID_NOWRITE  →  exit 1  (missing — correct)"
fi
note ""
note "for a fabricated oid that never existed:"
FAKE="0000000000000000000000000000000000000001"
if "$VCS" cat-file -e "$FAKE" 2>/dev/null; then
    note "  cat-file -e $FAKE  →  exit 0  (unexpected)"
else
    note "  cat-file -e $FAKE  →  exit 1  (missing — correct)"
fi
note ""
note "→ -e is the silent 'does this oid name a real object?' probe."
pause

# ========================================================================
step 9 16 "cat-file -p <blob> — raw bytes to stdout"
note "cmd:  vcs cat-file -p $OID_A"
"$VCS" cat-file -p "$OID_A" | sed 's/^/      /'
note ""
note "→ the raw body of the blob — exactly the bytes of a.txt"
note ""
note "cmd:  vcs cat-file -p $("$VCS" hash-object -w c.txt)"
"$VCS" cat-file -p "$("$VCS" hash-object -w c.txt)" | sed 's/^/      /'
note ""
note "→ cat-file -p on a blob just writes the body verbatim."
note "  (no header, no decoration)"
pause

# ========================================================================
step 10 16 "cat-file -p <tree> — entries list"
note "cmd:  vcs cat-file -p $TREE_A"
"$VCS" cat-file -p "$TREE_A" | sed 's/^/      /'
note ""
note "→ one line per tree entry:  <mode> <type> <oid> <TAB> <name>"
note ""
note "cmd:  vcs cat-file -p $EMPTY_TREE_OBJ  (the empty tree)"
"$VCS" cat-file -p "$EMPTY_TREE_OBJ" | sed 's/^/      /'
note "      (no output — empty tree has 0 entries)"
note ""
note "→ for a tree object, cat-file -p decodes the binary body into a readable"
note "  listing. blob → raw bytes; tree → entry list; commit → raw bytes."
note "→ remember:  our tree has one entry pointing to a.txt's blob."
pause

# ========================================================================
step 11 16 "cat-file <type> <object> — content mode + type mismatch"
note "what: two-positional form   vcs cat-file <type> <object>"
note "      prints the RAW BODY, but only if the object's type matches <type>"
note ""
note "cmd:  vcs cat-file blob $OID_A   (matches)"
"$VCS" cat-file blob "$OID_A" | sed 's/^/      /'
note ""
note "cmd:  vcs cat-file blob $TREE_A   (mismatch — tree is not a blob)"
RC=0
ERR=$("$VCS" cat-file blob "$TREE_A" 2>&1) || RC=$?
note "      exit=$RC"
printf '%s\n' "$ERR" | sed 's/^/      /'
note ""
note "cmd:  vcs cat-file commit $OID_A   (mismatch — blob is not a commit)"
RC=0
ERR=$("$VCS" cat-file commit "$OID_A" 2>&1) || RC=$?
note "      exit=$RC"
printf '%s\n' "$ERR" | sed 's/^/      /'
note ""
note "→ <type> <object> asserts the type. Mismatch → error, exit 1."
note "→ this is the 'give me the raw bytes, and I know what type to expect' mode."
pause

# ========================================================================
step 12 16 "rev-parse prefix — full, 8-char, 4-char, 3-char (too short)"
note "what: rev-parse resolves an oid prefix to the full 40-hex oid"
note ""
note "cmd:  vcs rev-parse $OID_A           (full 40-hex)"
note "      → $("$VCS" rev-parse "$OID_A")"
note ""
note "cmd:  vcs rev-parse ${OID_A:0:8}     (8-char prefix)"
note "      → $("$VCS" rev-parse "${OID_A:0:8}")"
note ""
note "cmd:  vcs rev-parse ${OID_A:0:4}     (4-char prefix — the minimum)"
note "      → $("$VCS" rev-parse "${OID_A:0:4}")"
note ""
note "cmd:  vcs rev-parse ${OID_A:0:3}     (3-char prefix — TOO SHORT)"
RC=0
ERR=$("$VCS" rev-parse "${OID_A:0:3}" 2>&1) || RC=$?
note "      exit=$RC"
printf '%s\n' "$ERR" | sed 's/^/      /'
note ""
note "→ the minimum prefix length is 4. 3 chars → InvalidOidError."
note "→ full 40-hex and 4–39 char unique prefixes all resolve to the same oid."
pause

# ========================================================================
step 13 16 "commit-tree -m — wrap the tree in a commit"
note "what: commit-tree <tree> -m <message>   creates a new commit object"
note "cmd:  vcs commit-tree $TREE_A -m 'first commit'"
C1=$("$VCS" commit-tree "$TREE_A" -m "first commit")
note "→ $C1"
note ""
note "inspect:"
"$VCS" cat-file -p "$C1" | sed 's/^/      /'
note ""
note "→ the commit has:  tree, author, committer, blank, message"
note "→ NO parent line  —  this is a root commit"
note ""
note "→ the message ends with a single newline (commit-tree appends it)."
pause

# ========================================================================
step 14 16 "commit-tree — message from stdin (no -m)"
note "what: with no -m, commit-tree reads the message from stdin"
note "cmd:  printf 'from stdin\\n' | vcs commit-tree $TREE_A"
C2=$(printf 'from stdin\n' | "$VCS" commit-tree "$TREE_A")
note "→ $C2"
note ""
"$VCS" cat-file -p "$C2" | sed 's/^/      /'
note ""
note "→ the message is taken verbatim from stdin (unlike -m, which appends \\n"
note "  to each paragraph and joins with blank lines)"
note ""
note "compare: -m 'first commit'  vs  stdin 'from stdin\\n'  → different messages,"
note "         different commits, different oids, same tree."
note "         C1 = $C1"
note "         C2 = $C2"
if [ "$C1" != "$C2" ]; then
    note "  ✓ oids differ (message is part of the commit object)"
fi
pause

# ========================================================================
step 15 16 "commit-tree -m -m + -p — multi-paragraph + parent"
note "what: -m can be repeated;  -p sets a parent"
note "cmd:  vcs commit-tree $TREE_A -p $C1 -m 'para 1' -m 'para 2'"
C3=$("$VCS" commit-tree "$TREE_A" -p "$C1" -m "para 1" -m "para 2")
note "→ $C3"
note ""
"$VCS" cat-file -p "$C3" | sed 's/^/      /'
note ""
note "→ multiple -m: joined with blank lines between paragraphs"
note "→ -p: a parent line pointing at C1"
note ""
note "trace the chain:"
note "  C3's parent  = $("$VCS" cat-file -p "$C3" | awk '/^parent /{print $2}')"
note "  expected     = $C1"
note ""
note "→ commit-tree is what porcelain commit calls under the hood."
note "→ it constructs ONE commit given: tree + parents + message (+ env signatures)"
note "→ no index, no refs — pure object construction."
pause

# ========================================================================
step 16 16 "summary"
note ""
note "object database tour — the shape of hash-object / cat-file / commit-tree:"
note ""
note "  hash-object"
note "    bytes  ──(encode header+body)──▶  oid"
note "    -w:  ALSO store the encoded object in .vcs/objects/"
note "    -t:  type field in header   →  blob | tree | commit"
note "    sources:  file args | --stdin | --stdin-paths"
note ""
note "  cat-file"
note "    oid  ──▶  one of:  type (-t) | size (-s) | exists (-e) | pretty (-p)"
note "            |  raw body (if <type> <object> matches)"
note ""
note "  commit-tree"
note "    tree + parents + message  ──▶  commit oid"
note "    message from -m (joined with blank lines) or stdin"
note "    -p <parent> repeatable (0 = root, 1 = normal in our linear VCS)"
note ""
note "  rev-parse"
note "    oid prefix (≥4 hex)  ──▶  full 40-hex oid"
note ""
note "  the object store is content-addressed:"
note "    oid = SHA-1( '<type> SP <size> NUL <body>' )"
note "    no oid collisions in practice; identical bytes give identical oids"
note ""
note "  key invariants:"
note "    • hash-object without -w computes but does not write"
note "    • same bytes, different type → different oid (header differs)"
note "    • cat-file -e is silent;  exit 0 = exists, 1 = missing"
note "    • prefix resolution needs ≥4 hex chars, unique in the store"
note ""
note "  objects created in this tour:"
note "    a.txt blob    = $OID_A"
note "    b.txt blob    = $(printf '' | "$VCS" hash-object --stdin 2>/dev/null || echo '(computed above)')"
note "    tree (a.txt)  = $TREE_A"
note "    empty tree    = $EMPTY_TREE_OBJ"
note "    root commit   = $C1"
note "    stdin commit  = $C2"
note "    chained commit= $C3"
note ""
note "repo left in:  $WORKDIR"
echo
)


