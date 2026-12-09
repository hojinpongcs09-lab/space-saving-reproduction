#!/usr/bin/env bash
# windowed_experiment --trace-file (real-trace experiment, A5).
# A generated workload written as a trace file must give exactly the same
# per-query results as generating it in place; malformed input is rejected.
# Usage: tests/test_trace_input.sh path/to/windowed_experiment path/to/write_workload_stream
set -euo pipefail
exe="$1"; writer="$2"; tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
fail() { echo "FAIL: $*" >&2; exit 1; }
EV=120000; A=1000; W=20000; K=10; M=80
run_common=(--window $W --topk $K --counters $M --validate)

# 1. Equivalence for a legacy, a challenging (fresh IDs > alphabet) and a
#    rotating scenario, with the default B list and with --blocks 8, Q = W/8.
for scen in shift burst repeated; do
  "$writer" $scen $EV $A $W $K 1.5 2026 1 0 "$tmp/$scen.u32"
  [[ $(stat -c %s "$tmp/$scen.u32") == $((EV * 4)) ]] || fail "$scen: stream size"
  for opt in "--query-interval $((W / 2))" "--blocks 8 --query-interval $((W / 8))"; do
    # alpha index 1 of --alphas 1,1.5 with repeat 0 is the stream written above
    "$exe" --events $EV --alphabet $A "${run_common[@]}" $opt --alphas 1,1.5 --repeats 1 --scenarios $scen \
      --output "$tmp/gen.csv" --query-log "$tmp/gen.q.csv" > /dev/null
    "$exe" --trace-file "$tmp/$scen.u32" --trace-label "key=test;segment=1" "${run_common[@]}" $opt \
      --output "$tmp/tr.csv" --query-log "$tmp/tr.q.csv" > "$tmp/tr.log"
    # columns 8.. = method, blocks, packet_index, aligned, observed_span, metrics
    diff <(awk -F, 'NR > 1 && $2 == "1.500000" {print}' "$tmp/gen.q.csv" | cut -d, -f8-) \
         <(tail -n +2 "$tmp/tr.q.csv" | cut -d, -f8-) > /dev/null || fail "$scen ($opt): per-query results differ"
    [[ $(tail -n +2 "$tmp/tr.q.csv" | wc -l) -gt 0 ]] || fail "$scen: empty query log"
    awk -F, 'NR > 1 && ($1 != "trace" || $2 != 0 || $3 != 0 || $4 != 0 || $8 != '$EV' || $NF != "key=test;segment=1") {bad=1}
             END {exit bad}' "$tmp/tr.csv" || fail "$scen: trace CSV metadata columns"
    awk -F, 'NR > 1 && $27 != 0 {bad=1} END {exit bad}' "$tmp/tr.csv" || fail "$scen: bound violations"
  done
done

# 2. --events uses a prefix of the file.
"$exe" --trace-file "$tmp/shift.u32" --events 40000 "${run_common[@]}" --query-interval $((W / 2)) \
  --output "$tmp/p.csv" > /dev/null
[[ $(awk -F, 'NR == 2 {print $8 "," $15}' "$tmp/p.csv") == "40000,3" ]] || fail "--events prefix"

# 3. Malformed input and options are rejected.
reject() { local why="$1"; shift; if "$exe" "$@" --output "$tmp/x.csv" > "$tmp/x.log" 2>&1; then fail "accepted: $why"; fi; }
head -c 4001 "$tmp/shift.u32" > "$tmp/odd.u32"
reject "size not a multiple of 4" --trace-file "$tmp/odd.u32" "${run_common[@]}" --query-interval $((W / 2))
printf '\x01\x00\x00\x00\x00\x00\x00\x00' | cat - "$tmp/shift.u32" > "$tmp/zero.u32"
reject "ID 0" --trace-file "$tmp/zero.u32" "${run_common[@]}" --query-interval $((W / 2))
head -c $((4 * (W - 1))) "$tmp/shift.u32" > "$tmp/short.u32"
reject "shorter than W" --trace-file "$tmp/short.u32" "${run_common[@]}" --query-interval $((W / 2))
reject "--events beyond the file" --trace-file "$tmp/shift.u32" --events $((EV + 1)) "${run_common[@]}" --query-interval $((W / 2))
reject "comma in label" --trace-file "$tmp/shift.u32" --trace-label "a,b" "${run_common[@]}" --query-interval $((W / 2))
reject "label without trace" --trace-label x --events $EV --alphabet $A "${run_common[@]}" --query-interval $((W / 2))
reject "missing file" --trace-file "$tmp/nope.u32" "${run_common[@]}" --query-interval $((W / 2))
reject "B=2 with Q=W/8" --trace-file "$tmp/shift.u32" "${run_common[@]}" --blocks 2 --query-interval $((W / 8))
echo "PASS: --trace-file (generated stream == trace file per query for shift/burst/repeated, B=2,4,8 and B=8 at Q=W/8; prefix; 8 rejections)"
