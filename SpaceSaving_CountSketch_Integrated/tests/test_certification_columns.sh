#!/usr/bin/env bash
# Per-query certification columns: only Bound-Aware certifies membership of the
# recent-window Top-k. Cumulative (whose guarantee is about the cumulative
# stream), Periodic-Reset and Naive must be "not applicable": nan in the
# windowed_experiment per-query log, -1 in the batch_benchmark query log.
# Usage: tests/test_certification_columns.sh path/to/windowed_experiment path/to/batch_benchmark
set -euo pipefail
wexe="$1"; bexe="$2"; tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
fail() { echo "FAIL: $*" >&2; exit 1; }
shape=(--events 100000 --alphabet 1000 --window 20000 --topk 10 --query-interval 10000 --alphas 1 --repeats 1)

# windowed_experiment: static (Cumulative is often "certified" there) and burst.
"$wexe" "${shape[@]}" --counters 80 --scenarios static,burst --validate --output "$tmp/w.csv" \
  --query-log "$tmp/w.q.csv" > /dev/null
col=$(head -1 "$tmp/w.q.csv" | tr ',' '\n' | grep -n '^membership_certified$' | cut -d: -f1)
mcol=$(head -1 "$tmp/w.q.csv" | tr ',' '\n' | grep -n '^method$' | cut -d: -f1)
[[ -n $col && -n $mcol ]] || fail "query log header lacks method/membership_certified"
for m in Cumulative-SpaceSaving Periodic-Reset-SpaceSaving Naive-Block-Merge; do
  v=$(awk -F, -v c="$col" -v mc="$mcol" -v m="$m" 'NR > 1 && $mc == m {print $c}' "$tmp/w.q.csv" | sort -u | tr '\n' ' ')
  [[ "$v" == "nan " ]] || fail "windowed_experiment $m membership_certified = '$v', expected nan only"
done
v=$(awk -F, -v c="$col" -v mc="$mcol" 'NR > 1 && $mc == "Bound-Aware-Block-Merge" {print ($c == 0 || $c == 1) ? "ok" : $c}' "$tmp/w.q.csv" | sort -u | tr '\n' ' ')
[[ "$v" == "ok " ]] || fail "Bound-Aware membership_certified not 0/1: '$v'"
# The summary CSV keeps certification_rate empty (nan) for every method but Bound-Aware.
crow=$(head -1 "$tmp/w.csv" | tr ',' '\n' | grep -n '^certification_rate$' | cut -d: -f1)
mrow=$(head -1 "$tmp/w.csv" | tr ',' '\n' | grep -n '^method$' | cut -d: -f1)
v=$(awk -F, -v c="$crow" -v mc="$mrow" 'NR > 1 && $mc != "Bound-Aware-Block-Merge" {print $c}' "$tmp/w.csv" | sort -u | tr '\n' ' ')
[[ "$v" == "nan " ]] || fail "summary certification_rate for non-Bound-Aware = '$v'"

# batch_benchmark: every op except "bound" writes -1.
mkdir -p "$tmp/b"
"$bexe" "${shape[@]}" --counters 80 --scenarios static --rounds 1 --no-warmup --timer batch \
  --output-dir "$tmp/b" > /dev/null || fail "batch_benchmark failed"
v=$(awk -F, 'NR == 1 {for (i = 1; i <= NF; i++) {if ($i == "op") o = i; if ($i == "membership_certified") c = i}; next}
             $o != "bound" {print $c}' "$tmp/b/query_raw.csv" | sort -u | tr '\n' ' ')
[[ "$v" == "-1 " ]] || fail "batch_benchmark non-bound membership_certified = '$v', expected -1 only"
v=$(awk -F, 'NR == 1 {for (i = 1; i <= NF; i++) {if ($i == "op") o = i; if ($i == "membership_certified") c = i}; next}
             $o == "bound" {print $c}' "$tmp/b/query_raw.csv" | sort -u | tr '\n' ' ')
[[ "$v" == "0 1 " || "$v" == "1 " || "$v" == "0 " ]] || fail "batch_benchmark bound membership_certified = '$v'"
echo "PASS: certification columns (Cumulative/Periodic/Naive not applicable, Bound-Aware 0/1)"
