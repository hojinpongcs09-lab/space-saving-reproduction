#!/usr/bin/env bash
# Real-trace experiment (amendment A5, docs/REAL_TRACE.md).
#  1. verify the trace's SHA-256 against the value recorded in the addendum of
#     docs/REAL_TRACE.md; stop on mismatch
#  2. copy source, build, make test
#  3. zcat | build/pcap_to_ids -> ID streams in $WORK/trace only (never in
#     /results or data/); per-segment statistics go to /results
#  4. windowed_experiment --trace-file for 2 keys x segments x M, --validate
#  5. scripts/analyze_trace.py
# The trace is read in place from the read-only /source mount.
# Usage: pipeline_trace.sh [full|quick]
PIPELINE=pipeline_trace
source "$(dirname "$0")/common.sh"
MODE="${1:-full}"; JOBS="${JOBS:-6}"
TRACE="${TRACE:-$SRC/data/mawi/samplepoint-F/2026-12-06/202612061400.pcap.gz}"
mkdir -p "$OUT"/{tests,trace/runs,trace/job_logs,analysis}

if [[ $MODE == full ]]; then
  SEGS=5; SEGN=2000000; W=100000; K=20; Q=50000; MS="400 800 1600 3200 6400 10000"
else
  SEGS=2; SEGN=200000; W=20000; K=10; Q=10000; MS="80 400"
fi
KEYS="5tuple src"
cat > "$OUT/trace_parameters.txt" <<P
mode=$MODE trace=${TRACE#$SRC/}
segments=$SEGS segment_packets=$SEGN keys=$KEYS window=$W topk=$K query_interval=$Q counters=$MS blocks=2,4,8 validate=yes
P

# ---- 1. trace checksum ---------------------------------------------------------
[[ -r "$TRACE" ]] || { log "trace not found or not readable: $TRACE"; exit 1; }
expected="$(grep -A1 'SHA-256 of `202612061400.pcap.gz`' "$SRC/docs/REAL_TRACE.md" | grep -oE '[0-9a-f]{64}' | head -1)"
[[ -n "$expected" ]] || { log "no SHA-256 found in docs/REAL_TRACE.md"; exit 1; }
log "sha256 of the trace (expected $expected)"
actual="$(sha256sum "$TRACE" | cut -d' ' -f1)"
{ echo "file=${TRACE#$SRC/}"; echo "expected=$expected"; echo "actual=$actual"; } > "$OUT/trace/trace_sha256.txt"
[[ "$actual" == "$expected" ]] || { log "SHA-256 MISMATCH: $actual"; echo "result=MISMATCH" >> "$OUT/trace/trace_sha256.txt"; exit 1; }
echo "result=OK" >> "$OUT/trace/trace_sha256.txt"
log "ok: trace sha256 matches"

# ---- 2. build and test -----------------------------------------------------------
log "copy source + checksums"
copy_source
source_checksums "$OUT/trace_source_sha256.txt"
cd "$WORK/src"
{ g++ --version | head -1; grep -E '^(CXX|CXXFLAGS) \?=' Makefile; } > "$OUT/logs/trace_compiler.txt"
run_checked build "$OUT/logs/trace_build.log" make -j"$JOBS" all
run_checked "unit tests (make test)" "$OUT/tests/trace_unit_tests.log" make test

# ---- 3. convert --------------------------------------------------------------------
streams="$WORK/trace"; rm -rf "$streams"; mkdir -p "$streams"
log "converting: $SEGS segments x $SEGN kept packets, keys $KEYS"
set +e
zcat "$TRACE" | "$WORK/src/build/pcap_to_ids" --segments $SEGS --segment-packets $SEGN --top $K \
  --out-dir "$streams" --stats "$OUT/trace/segments.csv" > "$OUT/trace/convert.log" 2>&1
st=("${PIPESTATUS[@]}")
set -e
echo "exit_codes zcat=${st[0]} pcap_to_ids=${st[1]}" >> "$OUT/trace/convert.log"
# zcat ends with SIGPIPE (141) when the converter stops after the last segment.
if [[ ${st[1]} != 0 || ( ${st[0]} != 0 && ${st[0]} != 141 ) ]]; then
  log "FAILED: conversion (zcat ${st[0]}, pcap_to_ids ${st[1]}), see trace/convert.log"; exit 1
fi
nseg=$(ls "$streams"/5tuple_seg*.u32 | wc -l)
log "ok: conversion, $nseg full segments ($(ls -l "$streams" | awk 'NR>1{s+=$5} END{print s}') bytes in $streams)"
[[ $nseg -lt $SEGS ]] && log "NOTE: only $nseg of $SEGS segments exist (A5: use the full segments and report)"
[[ $nseg -ge 1 ]] || exit 1

# ---- 4. experiment jobs ---------------------------------------------------------------
jobs_dir="$OUT/logs/trace_jobs"; rm -rf "$jobs_dir"; mkdir -p "$jobs_dir"; n=0
runs="$OUT/trace/runs"; jl="$OUT/trace/job_logs"
for key in $KEYS; do for i in $(seq 1 "$nseg"); do for m in $MS; do
  n=$((n + 1)); name="${key}_seg${i}_M$m"
  printf 'set -o pipefail\n%s\n' "$WORK/src/build/windowed_experiment --trace-file $streams/${key}_seg$i.u32 --trace-label 'key=$key;segment=$i' --window $W --topk $K --query-interval $Q --counters $m --validate --output $runs/$name.csv --query-log $runs/$name.queries.csv > $jl/$name.log 2>&1" \
    > "$jobs_dir/$(printf 'job_%03d.sh' $n)"
done; done; done
log "running $n trace jobs with $JOBS workers"
: > "$OUT/logs/trace_failed_jobs.txt"; export FAILED_LIST="$OUT/logs/trace_failed_jobs.txt"
set +e
find "$jobs_dir" -name 'job_*.sh' -print0 | sort -z | \
  xargs -0 -P "$JOBS" -n 1 bash -c 'bash "$1" || echo "$1" >> "$FAILED_LIST"' _
set -e
[[ -s "$OUT/logs/trace_failed_jobs.txt" ]] && { log "FAILED jobs: $(wc -l < "$OUT/logs/trace_failed_jobs.txt")"; exit 1; }
gzip -9 -n "$runs"/*.queries.csv
mkdir -p "$OUT/trace/query_logs"; mv "$runs"/*.queries.csv.gz "$OUT/trace/query_logs/"

# ---- 5. analysis ----------------------------------------------------------------------
run_checked "trace analysis (A5 Reported)" "$OUT/analysis_trace.log" \
  python3 "$SRC/scripts/analyze_trace.py" --runs "$runs" --stats "$OUT/trace/segments.csv" \
  --logs "$jl" --segments "$SEGS" --counters "${MS// /,}" --out "$OUT/analysis/trace"
rm -rf "$streams"
log "trace pipeline done"
