#!/bin/sh
# Shell assertions for ./lab, one per subcommand. Run from anywhere: sh tests/lab/test_lab.sh
# LAB_DRY_RUN=1 makes `lab` print the commands it would run instead of running them.
cd "$(dirname "$0")/../.." || exit 1
LAB=./lab
pass=0; fail=0

# expect <name> <want-exit> <want-text> -- <command...>   (output = stdout+stderr)
expect() {
  name=$1; want_rc=$2; want_txt=$3; shift 4
  out=$("$@" 2>&1); rc=$?
  if [ "$rc" = "$want_rc" ] && printf '%s\n' "$out" | grep -qF -- "$want_txt"; then
    pass=$((pass + 1)); echo "ok   $name"
  else
    fail=$((fail + 1)); echo "FAIL $name (exit $rc, want $want_rc; want text: $want_txt)"
    printf '%s\n' "$out" | head -5 | sed 's/^/     | /'
  fi
}

expect usage-no-args        0 "usage: lab" -- env "$LAB"
expect unknown-subcommand   2 "unknown command: nope" -- "$LAB" nope
expect doctor-ok            0 "doctor: all checks passed" -- "$LAB" doctor
expect doctor-missing-uv    1 "fix:" -- env PATH=/usr/bin:/bin "$LAB" doctor
expect setup-plan           0 "uv sync --frozen" -- env LAB_DRY_RUN=1 "$LAB" setup
expect setup-warms-maven    0 "dependency:go-offline" -- env LAB_DRY_RUN=1 "$LAB" setup
expect setup-ends-in-doctor 0 "+ doctor" -- env LAB_DRY_RUN=1 "$LAB" setup
expect test-python-offline  0 "UV_OFFLINE=1" -- env LAB_DRY_RUN=1 "$LAB" test
expect test-java-offline    0 "mvnw -o -q verify" -- env LAB_DRY_RUN=1 "$LAB" test
expect run-usage            2 "usage: lab run" -- "$LAB" run
expect check-unknown-id     2 "known IDs: B1" -- "$LAB" check ZZ9
expect check-no-id          2 "usage: lab check <ID>" -- "$LAB" check
expect catchup-stub         2 "wave 4" -- "$LAB" catchup F1
expect solution-stub        2 "wave 4" -- "$LAB" solution F1
expect budget-no-bun        0 "bun not found" -- env PATH=/usr/bin:/bin "$LAB" budget
expect budget-delegates     0 "bun tools/budget.ts" -- env LAB_DRY_RUN=1 "$LAB" budget

echo "---"; echo "passed=$pass failed=$fail"
[ "$fail" = 0 ]
