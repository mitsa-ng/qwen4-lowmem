#!/bin/sh
# Every hidden test must pass on the reference solution and fail on the untouched starter.
cd "$(dirname "$0")" || exit 1
for t in tasks/*/; do
  id=$(basename "$t"); d=$(mktemp -d)
  [ -d "$t/start" ] && cp -R "$t/start/." "$d/"
  cp -R "$t/hidden/." "$d/"
  (cd "$d" && python3 -m unittest -q test_hidden >/dev/null 2>&1) && s=PASS || s=fail
  cp -R "ref/$id/." "$d/"
  (cd "$d" && python3 -m unittest -q test_hidden >"$d/out.txt" 2>&1) && r=PASS || r=FAIL
  echo "$id starter=$s reference=$r"; [ "$r" = FAIL ] && tail -15 "$d/out.txt"
done
