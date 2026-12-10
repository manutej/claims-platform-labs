#!/bin/sh
# export-learner.sh: build the LEARNER copy of this lab repo (no answers) into an empty directory.
# Usage: tools/export-learner.sh <empty-dest-dir>
# Source is the committed tree (git archive HEAD), so uncommitted work never leaks in.
# Exit 0 = copy built and clean; exit 1 = answer marker found; exit 2 = usage/setup error.
set -eu

[ $# -eq 1 ] || { echo "usage: $0 <empty-dest-dir>" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")/.." && pwd)
ROOT=$(git -C "$HERE" rev-parse --show-toplevel)
PREFIX=$(git -C "$HERE" rev-parse --show-prefix)   # e.g. lab-repos/claims-platform/
PREFIX=${PREFIX%/}

mkdir -p "$1"
DEST=$(cd "$1" && pwd)
if [ -n "$(ls -A "$DEST")" ]; then echo "export-learner: $DEST is not empty" >&2; exit 2; fi

git -C "$ROOT" archive "HEAD:$PREFIX" | tar -x -C "$DEST"
cd "$DEST"

# Removals. Every path is listed as it goes so the run is auditable.
REMOVED_LIST=$(mktemp)
trap 'rm -f "$REMOVED_LIST"' EXIT
rm_path() {
  for p in "$@"; do
    [ -e "$p" ] || continue
    echo "$p" >> "$REMOVED_LIST"
    rm -rf "$p"
  done
}

for d in labs/*/; do
  d=${d%/}
  rm_path "$d/SOLUTION.md" "$d/SOLUTION.diff" "$d/reference"
done
rm_path labs/_reference labs/INSTRUCTOR.md
rm_path spec/MUTATIONS.md spec/*REVIEW*.md spec/DATA-FIX-W3.md spec/WAVE*-RULINGS.md
rm_path VERIFIED.md
# Red/green run records anywhere in the tree (acceptance/, parts/*/, tests/data/, ...).
find . -type f \( -name 'RED-RUN*' -o -name 'GREEN-RUN*' \) | sed 's|^\./||' | sort | while read -r f; do
  rm_path "$f"
done
rm_path tools/mutation* tools/export-learner.sh
# NOT removed on purpose: labs/G1/law-keeper-run.md (catch-up aid).

# Patch the lab script: `solution` prints a fixed message.
awk '
  /^cmd_solution\(\) \{/ { print; print "  need_lab solution \"$1\" || return $?"; print "  echo \"Solutions are with your instructor.\""; skip=1; next }
  skip && /^}/ { skip=0 }
  !skip { print }
' lab > lab.new
grep -q 'Solutions are with your instructor' lab.new || { echo "export-learner: failed to patch lab" >&2; exit 2; }
cat lab.new > lab && rm lab.new   # cat keeps the executable bit

# Fresh history.
git init -q
git add -A
git -c user.name="Claims platform" -c user.email="labs@example.invalid" commit -q -m "Claims platform labs"

echo "export-learner: removed:"
sed 's/^/  - /' "$REMOVED_LIST"

# Scan: fail if any remaining file carries a reference-answer marker.
# Markers: answer filenames (SOLUTION*, MUTATIONS*, RED-RUN*, GREEN-RUN*) anywhere;
# the phrase "reference fix" (any case) inside labs/.
found=0
hits=$(find . -path ./.git -prune -o -type f \( -name 'SOLUTION*' -o -name 'MUTATIONS*' -o -name 'RED-RUN*' -o -name 'GREEN-RUN*' \) -print)
if [ -n "$hits" ]; then echo "SCAN FAIL: answer files remain:"; echo "$hits"; found=1; fi
hits=$(grep -rIni 'reference fix' labs 2>/dev/null || true)
if [ -n "$hits" ]; then echo "SCAN FAIL: 'reference fix' text remains:"; echo "$hits"; found=1; fi
if [ "$found" = 1 ]; then exit 1; fi
echo "export-learner: scan clean; learner copy ready in $DEST"
