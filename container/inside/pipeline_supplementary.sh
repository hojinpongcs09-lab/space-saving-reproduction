#!/usr/bin/env bash
# Supplementary run (amendments A3/A4 in docs/CHALLENGING_WORKLOADS.md).
# Reference accuracy run (see reference_run in common.sh): the accuracy stage
# of this same run, which run_experiments.sh always runs before this stage, or
# a run given with --official (read-only from /source/results/...). Writes
# only to this run's /results.
#  * A3: shift-interval sweep; its epoch 1.3 rows must reproduce the reference
#    run's challenging `repeated` rows.
#  * A4: block-boundary analysis of the reference run's burst logs.
#  * Only for --official: re-run of analyze_accuracy.py on that run
#    (reanalysis/accuracy) and the awk cross-check of its episode categories.
#    For this run's own accuracy results the analysis stage does both.
# Usage: pipeline_supplementary.sh [full|quick]
PIPELINE=pipeline_supplementary
source "$(dirname "$0")/common.sh"
MODE="${1:-full}"; JOBS="${JOBS:-6}"
reference_run
mkdir -p "$OUT"/{tests,sweeps/shift_interval}

if [[ $MODE == full ]]; then
  EV=2000000; A=10000; W=100000; K=20; Q=50000; R=3; ALPHAS=1,1.5,2; MS="400 1600"
else
  EV=200000; A=1000; W=20000; K=10; Q=10000; R=1; ALPHAS=1,2; MS="80"
fi
EPOCHS="0.25 0.5 0.75 1.0 1.3 2.0"
COMMON="--events $EV --alphabet $A --window $W --topk $K --query-interval $Q --repeats $R --alphas $ALPHAS"
cat > "$OUT/supplementary_parameters.txt" <<P
mode=$MODE reference_run=$REF_KIND
events=$EV alphabet=$A window=$W topk=$K query_interval=$Q repeats(seeds)=$R alphas=$ALPHAS base_seed=2026
shift_interval sweep (A3): scenario=repeated epoch_w=$EPOCHS counters=$MS
P

log "copy source + checksums"
copy_source
source_checksums "$OUT/supplementary_source_sha256.txt"
cd "$WORK/src"
{ g++ --version | head -1; grep -E '^(CXX|CXXFLAGS) \?=' Makefile; } > "$OUT/logs/supplementary_compiler.txt"
run_checked build "$OUT/logs/supplementary_build.log" make -j"$JOBS" all
run_checked "unit tests (make test)" "$OUT/tests/supplementary_unit_tests.log" make test

# ---- A3: shift-interval sweep -------------------------------------------------
jobs_dir="$OUT/logs/supplementary_jobs"; rm -rf "$jobs_dir"; mkdir -p "$jobs_dir"; n=0
dir="$OUT/sweeps/shift_interval"
for e in $EPOCHS; do for m in $MS; do
  n=$((n + 1))
  printf 'set -o pipefail\n%s\n' "$WORK/src/build/windowed_experiment $COMMON --counters $m --scenarios repeated --repeated-epoch-w $e --validate --output $dir/epoch${e}_M$m.csv --query-log $dir/epoch${e}_M$m.queries.csv > $dir/epoch${e}_M$m.log 2>&1" \
    > "$jobs_dir/$(printf 'job_%03d.sh' $n)"
done; done
log "running $n shift-interval jobs with $JOBS workers"
: > "$OUT/logs/supplementary_failed_jobs.txt"; export FAILED_LIST="$OUT/logs/supplementary_failed_jobs.txt"
set +e
find "$jobs_dir" -name 'job_*.sh' -print0 | sort -z | \
  xargs -0 -P "$JOBS" -n 1 bash -c 'bash "$1" || echo "$1" >> "$FAILED_LIST"' _
set -e
[[ -s "$OUT/logs/supplementary_failed_jobs.txt" ]] && { log "FAILED jobs: $(wc -l < "$OUT/logs/supplementary_failed_jobs.txt")"; exit 1; }
gzip -9 "$dir"/*.queries.csv

status=0

run_checked "A3 shift-interval analysis" "$OUT/analysis_shift_interval.log" \
  python3 "$SRC/scripts/shift_interval_analysis.py" --run-dir "$OUT" --official "$REF" \
  --out "$OUT/analysis/shift_interval" || status=1

# ---- A4 on the reference run's logs (read-only) -------------------------------
run_checked "A4 block-boundary analysis" "$OUT/analysis_block_boundary.log" \
  python3 "$SRC/scripts/block_boundary_analysis.py" --run-dir "$REF" \
  --out "$OUT/analysis/block_boundary" || status=1
if [[ "$REF" != "$OUT" ]]; then
  mkdir -p "$OUT/reanalysis"
  run_checked "re-run analyze_accuracy on the --official run" "$OUT/reanalysis/accuracy.log" \
    python3 "$SRC/scripts/analyze_accuracy.py" --run-dir "$REF" --out "$OUT/reanalysis/accuracy" --mode "$MODE" || status=1
  run_checked "episode categories: python == awk" "$OUT/reanalysis/episode_categories_compare.txt" \
    episode_categories_check "$REF" "$OUT/reanalysis/accuracy" || status=1
fi
log "supplementary pipeline done (status $status)"
exit $status
