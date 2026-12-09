#!/bin/sh
# Cross-language proof (CON-1, G-5): for every file in contracts/examples, the Python writer and the Java writer
# produce the same bytes, and both equal the example. Usage: libs/xlang-check/check.sh   (offline; needs ./lab setup)
cd "$(dirname "$0")/../.." || exit 1
export UV_OFFLINE=1
./mvnw -o -q -pl libs/contract-java compile dependency:build-classpath -Dmdep.outputFile=target/xlang.cp >/dev/null 2>&1 \
  || { echo "xlang: Maven build failed; run ./lab setup"; exit 1; }
CP="libs/contract-java/target/classes:$(cat libs/contract-java/target/xlang.cp)"
out=$(mktemp -d); fail=0; n=0
for f in contracts/examples/*.json; do
  name=$(basename "$f" .json); schema=${name%.*}
  uv run --frozen python -c 'import sys; from claims_contract.canonical import roundtrip
sys.stdout.write(roundtrip(sys.argv[1], open(sys.argv[2], encoding="utf-8", newline="").read()))' "$schema" "$f" > "$out/py" 2>/dev/null
  java -cp "$CP" libs/xlang-check/Dump.java "$schema" "$f" > "$out/java" 2>/dev/null
  n=$((n + 1))
  if cmp -s "$out/py" "$out/java" && cmp -s "$out/py" "$f"; then
    echo "byte-equal  $(sha256sum < "$f" | cut -c1-12)  $name"
  else
    echo "DIFFERENT   $name"; fail=1
  fi
done
rm -rf "$out"
java -cp "$CP" libs/xlang-check/JavaChecks.java 2>/dev/null || fail=1
[ "$fail" = 0 ] && echo "xlang: $n of $n examples byte-equal (python, java, file)" || echo "xlang: FAILED"
exit $fail
