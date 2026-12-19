#!/usr/bin/env bash
# Amendment A6 (docs/CHALLENGING_WORKLOADS.md): recall by query phase.
# One windowed_experiment invocation per B in {2,4,8} with --blocks B and
# Q = W/B, all 9 scenarios, M in {400,1600}, --validate, per-query logs; then
# scripts/query_phase_analysis.py (consistency checks + tables).
# The B=2 rows are checked against the reference accuracy run's per-query logs
# (sensitivity/ + challenging/, same parameters, Q = W/2): the accuracy stage
# of this same run, which run_experiments.sh always runs before this stage, or
# a run given with --official (see reference_run in common.sh). The quick
# parameters below match the accuracy stage's quick parameters (M 80, 160).
# Usage: pipeline_phase.sh [full|quick]
PIPELINE=pipeline_phase
source "$(dirname "$0")/common.sh"
MODE="${1:-full}"; JOBS="${JOBS:-6}"
reference_run
mkdir -p "$OUT"/{tests,phase,analysis}

if [[ $MODE == full ]]; then
  EV=2000000; A=10000; W=100000; K=20; R=3; ALPHAS=1,1.5,2; MS="400 1600"
else
  EV=200000; A=1000; W=20000; K=10; R=1; ALPHAS=1,2; MS="80 160"
fi
BS="2 4 8"
COMMON="--events $EV --alphabet $A --window $W --topk $K --repeats $R --alphas $ALPHAS --scenarios everything --validate"
cat > "$OUT/phase_parameters.txt" <<P
mode=$MODE reference_run=$REF_KIND
events=$EV alphabet=$A window=$W topk=$K repeats(seeds)=$R alphas=$ALPHAS base_seed=2026 scenarios=everything
query phase (A6): blocks=$BS (one invocation each, query_interval = W/B) counters=$MS
P

log "copy source + checksums"
copy_source
source_checksums "$OUT/phase_source_sha256.txt"
cd "$WORK/src"
{ g++ --version | head -1; grep -E '^(CXX|CXXFLAGS) \?=' Makefile; } > "$OUT/logs/phase_compiler.txt"
run_checked build "$OUT/logs/phase_build.log" make -j"$JOBS" all
run_checked "unit tests (make test)" "$OUT/tests/phase_unit_tests.log" make test

jobs_dir="$OUT/logs/phase_jobs"; rm -rf "$jobs_dir"; mkdir -p "$jobs_dir"; n=0
add_job() { n=$((n + 1)); printf 'set -o pipefail\n%s\n' "$1" > "$jobs_dir/$(printf 'job_%03d.sh' $n)"; }
dir="$OUT/phase"
for b in $BS; do for m in $MS; do
  add_job "$WORK/src/build/windowed_experiment $COMMON --counters $m --blocks $b --query-interval $((W / b)) --output $dir/B${b}_M$m.csv --query-log $dir/B${b}_M$m.queries.csv > $dir/B${b}_M$m.log 2>&1"
done; done
REFS=()
for m in $MS; do
  for f in "$REF/sensitivity/queries_M$m.csv" "$REF/challenging/queries_M$m.csv"; do
    if [[ -f "$f.gz" ]]; then REFS+=("$f.gz"); elif [[ -f "$f" ]]; then REFS+=("$f")
    else log "FAILED: reference log missing: $f(.gz)"; exit 1; fi
  done
done
log "running $n phase jobs with $JOBS workers"
: > "$OUT/logs/phase_failed_jobs.txt"; export FAILED_LIST="$OUT/logs/phase_failed_jobs.txt"
set +e
find "$jobs_dir" -name 'job_*.sh' -print0 | sort -z | \
  xargs -0 -P "$JOBS" -n 1 bash -c 'bash "$1" || echo "$1" >> "$FAILED_LIST"' _
set -e
[[ -s "$OUT/logs/phase_failed_jobs.txt" ]] && { log "FAILED jobs: $(wc -l < "$OUT/logs/phase_failed_jobs.txt")"; exit 1; }
gzip -9 -n "$dir"/*.queries.csv

run_checked "A6 query-phase analysis (consistency checks + tables)" "$OUT/analysis_phase.log" \
  python3 "$SRC/scripts/query_phase_analysis.py" --phase-dir "$dir" --reference "${REFS[@]}" \
  --out "$OUT/analysis/phase"
log "phase pipeline done"
