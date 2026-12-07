#!/usr/bin/env bash
# Build, all unit tests, workload regression vs. the pre-change binary, small
# validation, Periodic-Reset counter sensitivity, challenging workloads and the
# pre-registered factor sweeps. Usage: pipeline_accuracy.sh [full|quick]
PIPELINE=pipeline_accuracy
source "$(dirname "$0")/common.sh"
MODE="${1:-full}"; JOBS="${JOBS:-6}"
mkdir -p "$OUT"/{tests,regression,validation,sensitivity,challenging,sweeps}

if [[ $MODE == full ]]; then
  EV=2000000; A=10000; W=100000; K=20; Q=50000; R=3; ALPHAS=1,1.5,2
  MS="10000 6400 3200 1600 800 400"; SWEEP_MS="400 1600"; MID=1600
  WS="50000 100000 200000"
  SMALL="--events 200000 --alphabet 100 --window 20000 --counters 80 --topk 10 --query-interval 10000 --repeats 1 --alphas 1,1.5"
else
  EV=200000; A=1000; W=20000; K=10; Q=10000; R=1; ALPHAS=1,2
  MS="160 80"; SWEEP_MS="80"; MID=160
  WS="20000 40000"
  SMALL="--events 60000 --alphabet 100 --window 10000 --counters 80 --topk 10 --query-interval 5000 --repeats 1 --alphas 1"
fi
COMMON="--events $EV --alphabet $A --window $W --topk $K --query-interval $Q --repeats $R --alphas $ALPHAS"
cat > "$OUT/accuracy_parameters.txt" <<P
mode=$MODE
events=$EV alphabet=$A window=$W topk=$K query_interval=$Q repeats(seeds)=$R alphas=$ALPHAS base_seed=2026
counters=$MS
sweep_counters=$SWEEP_MS windows_for_window_sweep=$WS
blocks=2,4,8 (fixed in windowed_experiment)
seed derivation: base=2026+alpha_index*1000003+repeat*1009; per-scenario stream seed in include/workloads.hpp
P

log "copy source + checksums"
copy_source
source_checksums "$OUT/source_sha256.txt"
cd "$WORK/src"
{ g++ --version | head -1; grep -E '^(CXX|CXXFLAGS) \?=' Makefile; } > "$OUT/logs/compiler.txt"

run_checked build "$OUT/logs/build.log" make -j"$JOBS" all build/windowed_walkthrough build/test_topk_metrics build/test_periodic_reset_space_saving
run_checked "unit tests (make test)" "$OUT/tests/unit_tests.log" make test
grep -E 'passed|PASS|OK|ok' "$OUT/tests/unit_tests.log" | head -50 > "$OUT/tests/summary.txt" || true

# ---- regression: pre-change binary (baseline commit) vs this branch ----------
log "build baseline windowed_experiment"
rm -rf "$WORK/baseline"; mkdir -p "$WORK/baseline"
tar -xf "$OUT/.inputs/baseline_src.tar" -C "$WORK/baseline"
BASE_DIR="$WORK/baseline/baseline/SpaceSaving_CountSketch_Integrated"
run_checked "baseline build" "$OUT/logs/baseline_build.log" make -C "$BASE_DIR" build/windowed_experiment
OLD="$BASE_DIR/build/windowed_experiment"; NEW="$WORK/src/build/windowed_experiment"
run_checked "regression small (old)" "$OUT/regression/small_old.log" "$OLD" $SMALL --validate --output "$OUT/regression/small_old.csv"
run_checked "regression small (new)" "$OUT/regression/small_new.log" "$NEW" $SMALL --validate --output "$OUT/regression/small_new.csv"
run_checked "regression small compare" "$OUT/regression/small_compare.txt" \
  python3 "$SRC/scripts/compare_windowed_csv.py" "$OUT/regression/small_old.csv" "$OUT/regression/small_new.csv"

# ---- small validation ---------------------------------------------------------
run_checked "small validation, all 9 scenarios" "$OUT/validation/small_everything.log" \
  "$NEW" $SMALL --scenarios everything --validate --output "$OUT/validation/small_everything.csv" \
  --query-log "$OUT/validation/small_everything_queries.csv" --episode-log "$OUT/validation/small_everything_episodes.csv"
run_checked "windowed walkthrough" "$OUT/validation/walkthrough.log" ./build/windowed_walkthrough
run_checked "figure6 smoke (unchanged code path)" "$OUT/validation/figure6_smoke.log" \
  ./build/figure6_comparison --events 100000 --alphabet 500 --topk 20 --cs-width 512 --cs-depth 5 --validate \
  --output "$OUT/validation/figure6_smoke.csv"

# ---- job list (largest first), run in parallel -------------------------------
jobs_dir="$OUT/logs/jobs"; rm -rf "$jobs_dir"; mkdir -p "$jobs_dir"; njobs=0
add_job() { # one script per job keeps the exact command line for the record
  njobs=$((njobs + 1)); printf 'set -o pipefail\n%s\n' "$*" > "$jobs_dir/$(printf 'job_%03d.sh' "$njobs")"
}
for m in $MS; do
  add_job "$NEW $COMMON --counters $m --scenarios all --validate --output $OUT/sensitivity/window_M$m.csv --query-log $OUT/sensitivity/queries_M$m.csv > $OUT/sensitivity/window_M$m.log 2>&1"
  add_job "$NEW $COMMON --counters $m --scenarios challenging --validate --output $OUT/challenging/challenging_M$m.csv --query-log $OUT/challenging/queries_M$m.csv --episode-log $OUT/challenging/episodes_M$m.csv > $OUT/challenging/challenging_M$m.log 2>&1"
done
add_job "$OLD $COMMON --counters $MID --scenarios all --validate --output $OUT/regression/full_old_M$MID.csv > $OUT/regression/full_old_M$MID.log 2>&1"
sweep() { # dir tag scenario extra-args
  local dir="$OUT/sweeps/$1"; mkdir -p "$dir"
  for m in $SWEEP_MS; do
    add_job "$NEW $COMMON --counters $m --scenarios $3 $4 --validate --output $dir/$2_M$m.csv --query-log $dir/$2_M$m.queries.csv --episode-log $dir/$2_M$m.episodes.csv > $dir/$2_M$m.log 2>&1"
  done
}
for p in 0.25 0.5 0.75 1.0 1.5; do sweep switch_period "p$p" switching "--switch-period-w $p"; done
for l in 0.05 0.1 0.2 0.5; do for s in 0.1 0.3 0.5; do
  sweep burst_shape "len${l}_share$s" burst "--burst-length-w $l --burst-share $s"; done; done
for h in 0.25 0.5 0.75; do sweep highcard_share "u$h" highcard "--highcard-share $h"; done
gcd() { local a=$1 b=$2; while (( b )); do local t=$((a % b)); a=$b; b=$t; done; echo "$a"; }
for w in $WS; do
  # Block-aligned queries need Q % (W/B) == 0 for B=2,4,8, i.e. Q % (W/2) == 0.
  # Use the smallest such Q >= the pre-registered Q (amendment A1 in
  # docs/CHALLENGING_WORKLOADS.md; only W=200,000 changes, to Q=100,000).
  half=$((w / 2)); QW=$(( Q / $(gcd "$Q" "$half") * half ))
  echo "window_sweep W=$w query_interval=$QW" >> "$OUT/accuracy_parameters.txt"
  for sc in switching burst; do
    dir="$OUT/sweeps/window"; mkdir -p "$dir"
    for m in $SWEEP_MS; do
      add_job "$NEW --events $EV --alphabet $A --window $w --topk $K --query-interval $QW --repeats $R --alphas $ALPHAS --counters $m --scenarios $sc --validate --output $dir/${sc}_W${w}_M$m.csv --query-log $dir/${sc}_W${w}_M$m.queries.csv --episode-log $dir/${sc}_W${w}_M$m.episodes.csv > $dir/${sc}_W${w}_M$m.log 2>&1"
    done
  done
done
log "running $njobs accuracy jobs with $JOBS workers"
: > "$OUT/logs/failed_jobs.txt"
export FAILED_LIST="$OUT/logs/failed_jobs.txt"
set +e
find "$jobs_dir" -name 'job_*.sh' -print0 | sort -z | \
  xargs -0 -P "$JOBS" -n 1 bash -c 'bash "$1" || echo "$1" >> "$FAILED_LIST"' _
set -e
if [[ -s "$OUT/logs/failed_jobs.txt" ]]; then
  log "FAILED jobs: $(wc -l < "$OUT/logs/failed_jobs.txt"); logs kept"; exit 1
fi
log "all accuracy jobs finished"

run_checked "regression full M=$MID compare" "$OUT/regression/full_compare.txt" \
  python3 "$SRC/scripts/compare_windowed_csv.py" "$OUT/regression/full_old_M$MID.csv" "$OUT/sensitivity/window_M$MID.csv"
log "compress per-query logs"
find "$OUT/sensitivity" "$OUT/challenging" "$OUT/sweeps" -name '*queries*.csv' -exec gzip -9 {} +
# RQ3 mechanism diagnostic (accuracy only, deterministic, regenerates the same
# streams). Its parameters are fixed to the full grid, so full mode only; the
# analysis stage turns it into analysis/supplementary/.
if [[ $MODE == full ]]; then
  mkdir -p "$OUT/diagnostics"
  run_checked "merge-error diagnostic" "$OUT/diagnostics/merge_error_diagnostic.log" \
    "$WORK/src/build/merge_error_diagnostic" "$OUT/diagnostics/merge_error_diagnostic.csv"
fi
log "accuracy pipeline done"
