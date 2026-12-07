#!/usr/bin/env bash
# windowed_experiment --blocks (amendment A6, docs/CHALLENGING_WORKLOADS.md).
# Usage: tests/test_blocks_option.sh path/to/windowed_experiment
set -euo pipefail
exe="$1"; tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
W=20000
common=(--events 100000 --alphabet 1000 --window $W --topk 10 --counters 80 --repeats 1 --alphas 1
        --scenarios static,burst --validate)
fail() { echo "FAIL: $*" >&2; exit 1; }

# 1. B=8 alone with Q = W/8 runs; rows exist only for B = 0 (Cumulative, Periodic) and 8;
#    queries every W/8 from t = W: (100000 - 20000) / 2500 + 1 = 33 per stream.
"$exe" "${common[@]}" --blocks 8 --query-interval $((W / 8)) --output "$tmp/b8.csv" \
  --query-log "$tmp/b8.q.csv" > "$tmp/b8.log" 2>&1 || fail "--blocks 8 with Q=W/8 was rejected: $(cat "$tmp/b8.log")"
blocks=$(awk -F, 'NR > 1 {print $6}' "$tmp/b8.csv" | sort -u | tr '\n' ' ')
[[ "$blocks" == "0 8 " ]] || fail "unexpected blocks column: $blocks"
qc=$(awk -F, 'NR > 1 {print $15}' "$tmp/b8.csv" | sort -u | tr '\n' ' ')
[[ "$qc" == "33 " ]] || fail "unexpected query_count: $qc"
grep -q "bound-aware B=8 " "$tmp/b8.log" || fail "console summary does not name B=8"

# 2. B=2 with Q = W/8 is rejected (W/2 does not divide W/8).
if "$exe" "${common[@]}" --blocks 2 --query-interval $((W / 8)) --output "$tmp/b2.csv" > "$tmp/b2.log" 2>&1; then
  fail "--blocks 2 with Q=W/8 was accepted"
fi
grep -q "query interval must be divisible by every block size" "$tmp/b2.log" || fail "wrong error: $(cat "$tmp/b2.log")"

# 3. Default list 2,4,8 explicitly == no option (per-query log is timing-free).
"$exe" "${common[@]}" --query-interval $((W / 2)) --output "$tmp/d.csv" --query-log "$tmp/d.q.csv" > /dev/null
"$exe" "${common[@]}" --query-interval $((W / 2)) --blocks 2,4,8 --output "$tmp/e.csv" --query-log "$tmp/e.q.csv" > /dev/null
cmp -s "$tmp/d.q.csv" "$tmp/e.q.csv" || fail "--blocks 2,4,8 differs from the default"

# 4. Malformed lists are rejected.
for bad in "" "2,2" "0" "2,x"; do
  if "$exe" "${common[@]}" --blocks "$bad" --output "$tmp/x.csv" > /dev/null 2>&1; then fail "--blocks '$bad' accepted"; fi
done
echo "PASS: --blocks (B=8 with Q=W/8 runs, B=2 with Q=W/8 rejected, default list unchanged, bad lists rejected)"
