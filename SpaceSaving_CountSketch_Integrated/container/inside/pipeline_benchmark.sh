#!/usr/bin/env bash
# Serial, CPU-pinned benchmark stage: batch-timed independent replays, a
# per-method memory probe, and the original instrumented (interleaved,
# per-packet clock) timing on the same machine for comparison.
# Usage: pipeline_benchmark.sh [full|quick]
PIPELINE=pipeline_benchmark
source "$(dirname "$0")/common.sh"
MODE="${1:-full}"; PIN="${BENCH_PIN:-10}"
mkdir -p "$OUT/benchmark"/{main,memory,instrumented}
copy_source
source_checksums "$OUT/benchmark/source_sha256.txt"
cd "$WORK/src"
run_checked "benchmark build" "$OUT/logs/benchmark_build.log" make -j2 build/batch_benchmark build/windowed_experiment

if [[ $MODE == full ]]; then
  SHAPE="--events 2000000 --alphabet 10000 --window 100000 --topk 20 --query-interval 50000"
  MAIN="--scenarios static,shift,switching,burst,highcard --alphas 1,1.5,2 --repeats 3 --counters 400,1600,6400 --rounds 5 --timer both"
  MEM_MS="400 1600 6400"; INSTR_ROUNDS=3
  INSTR="--events 2000000 --alphabet 10000 --window 100000 --topk 20 --query-interval 50000 --counters 1600 --repeats 3 --alphas 1,1.5,2 --scenarios all"
else
  SHAPE="--events 200000 --alphabet 1000 --window 20000 --topk 10 --query-interval 10000"
  MAIN="--scenarios static,burst --alphas 1 --repeats 1 --counters 80,160 --rounds 2 --timer both"
  MEM_MS="80"; INSTR_ROUNDS=1
  INSTR="--events 200000 --alphabet 1000 --window 20000 --topk 10 --query-interval 10000 --counters 160 --repeats 1 --alphas 1 --scenarios all"
fi
cpu_state() {
  echo "utc=$(date -u +%FT%TZ) loadavg=$(cat /proc/loadavg)"
  echo "pin=$PIN cur_freq_khz=$(cat /sys/devices/system/cpu/cpu$PIN/cpufreq/scaling_cur_freq 2>/dev/null || echo n/a)"
  grep 'Cpus_allowed_list' /proc/self/status
}
{ echo "pin_cpu=$PIN"; echo "shape=$SHAPE"; echo "main=$MAIN"; echo "memory_counters=$MEM_MS"
  echo "instrumented_rounds=$INSTR_ROUNDS instrumented=$INSTR"
  g++ --version | head -1; grep -E '^CXXFLAGS' Makefile; cpu_state; } > "$OUT/benchmark/parameters.txt"

log "main batch benchmark (pinned to CPU $PIN)"
cpu_state > "$OUT/benchmark/main/conditions_before.txt"
run_checked "batch benchmark" "$OUT/benchmark/main/run.log" \
  taskset -c "$PIN" ./build/batch_benchmark $SHAPE $MAIN --output-dir "$OUT/benchmark/main"
cpu_state > "$OUT/benchmark/main/conditions_after.txt"

log "memory probe: one process per method and budget"
for M in $MEM_MS; do for method in Cumulative Periodic Block2 Block4 Block8; do
  d="$OUT/benchmark/memory/${method}_M$M"; mkdir -p "$d"
  run_checked "memory $method M=$M" "$d/run.log" taskset -c "$PIN" ./build/batch_benchmark $SHAPE \
    --scenarios static --alphas 1 --repeats 1 --counters "$M" --methods "$method" --rounds 1 \
    --timer batch --no-warmup --output-dir "$d"
done; done

log "original instrumented timing (windowed_experiment, interleaved per-packet clock)"
for r in $(seq 1 "$INSTR_ROUNDS"); do
  cpu_state > "$OUT/benchmark/instrumented/round_${r}_conditions.txt"
  run_checked "instrumented round $r" "$OUT/benchmark/instrumented/round_$r.log" \
    taskset -c "$PIN" ./build/windowed_experiment $INSTR --output "$OUT/benchmark/instrumented/round_$r.csv"
  cpu_state >> "$OUT/benchmark/instrumented/round_${r}_conditions.txt"
done
log "benchmark pipeline done"
