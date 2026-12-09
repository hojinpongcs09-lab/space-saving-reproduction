#!/usr/bin/env bash
# batch_benchmark --timer both: per-packet replays execute the same queries at
# the same points as batch replays (so the two modes differ only in clock
# reads), end with the same checksum, and do not add rows to the query log;
# the buffered query log keeps the row order of a batch-only run.
# Usage: tests/test_batch_timer_modes.sh path/to/batch_benchmark
set -euo pipefail
exe="$1"; tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
fail() { echo "FAIL: $*" >&2; exit 1; }
mkdir -p "$tmp/both" "$tmp/batch"
shape=(--events 100000 --alphabet 1000 --window 20000 --topk 10 --query-interval 10000 --counters 80
       --alphas 1 --repeats 1 --rounds 2 --scenarios static,burst --order-seed 3)
"$exe" "${shape[@]}" --timer both --output-dir "$tmp/both" > /dev/null || fail "--timer both failed"
"$exe" "${shape[@]}" --timer batch --output-dir "$tmp/batch" > /dev/null || fail "--timer batch failed"

# 1. Same checksum for batch and per-packet replays of the same stream/method/round.
res=$(awk -F, 'NR == 1 {for (i = 1; i <= NF; i++) h[$i] = i; next}
  {k = $h["scenario"] "|" $h["alpha"] "|" $h["repeat"] "|" $h["total_counters"] "|" $h["method"] "|" $h["round"]
   c[k "|" $h["timer_mode"]] = $h["checksum"]; keys[k] = 1}
  END {n = 0; bad = 0; for (k in keys) {n++; if (!((k "|batch") in c) || !((k "|per-packet") in c) ||
       c[k "|batch"] != c[k "|per-packet"]) bad++}; print n, bad}' "$tmp/both/update_raw.csv")
read -r n bad <<< "$res"
(( n > 0 )) || fail "no replays found"
(( bad == 0 )) || fail "$bad of $n replays: per-packet checksum differs from batch"

# 2. The query log holds batch replays only: same rows in the same order
#    (without the timing column) as a batch-only run with the same order seed.
strip() { awk -F, 'NR == 1 {for (i = 1; i <= NF; i++) if ($i == "ns") s = i} {$s = ""; print}' OFS=, "$1"; }
[[ $(wc -l < "$tmp/both/query_raw.csv") -gt 1 ]] || fail "empty query log"
cmp -s <(strip "$tmp/both/query_raw.csv") <(strip "$tmp/batch/query_raw.csv") ||
  fail "query log of --timer both differs from --timer batch (per-packet replays must not log)"
echo "PASS: timer modes (per-packet == batch checksum in $n replays; per-packet replays do not log queries)"
