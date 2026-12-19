# Shared helpers for the isolated experiment stages.
set -euo pipefail
SRC="${SRC:-/source}"; OUT="${OUT:-/results}"; WORK="${WORK:-/work}"
mkdir -p "$OUT/logs"
log() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$OUT/logs/$PIPELINE.log"; }
# All stages execute and checksum the same recorded, tracked source snapshot.
copy_source() {
  mkdir -p "$WORK/src"
  tar -xf "$OUT/.inputs/source.tar" -C "$WORK/src"
  log "source: .inputs/source.tar sha256=$(sha256sum < "$OUT/.inputs/source.tar" | cut -d' ' -f1)"
}
source_checksums() {
  (cd "$WORK/src" && find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$1"
}
run_jobs() {
  find "$jobs_dir" -name 'job_*.sh' -print0 | sort -z |
    xargs -0 -r -P "$JOBS" -n 1 bash -c 'bash "$1" || { echo "$1" >> "$FAILED_LIST"; exit 1; }' _
}
run_checked() { # name logfile cmd... ; keeps the log, records exit code, fails loudly
  local name="$1" logf="$2"; shift 2
  local rc=0
  "$@" > "$logf" 2>&1 || rc=$?
  echo "exit_code=$rc" >> "$logf"
  if [[ $rc != 0 ]]; then log "FAILED: $name (exit $rc), see $logf"; return $rc; fi
  log "ok: $name"
}
# reference_run: the accuracy run that supplementary/phase compare against.
# OFFICIAL is set by run_experiments.sh only for --official (a run without an
# accuracy stage); otherwise the accuracy stage of this same run ($OUT) is used.
# There is no built-in default: neither present is an error.
reference_run() {
  if [[ -n "${OFFICIAL:-}" ]]; then REF="$OFFICIAL"; REF_KIND="--official $OFFICIAL"
  elif [[ -d "$OUT/challenging" && -d "$OUT/sensitivity" ]]; then REF="$OUT"; REF_KIND="this run (accuracy stage)"
  else log "FAILED: no reference run: this run has no accuracy results and no --official was given"; exit 1
  fi
  [[ -d "$REF/challenging" && -d "$REF/sensitivity" ]] || { log "FAILED: reference run incomplete: $REF"; exit 1; }
  log "reference run: $REF_KIND"
}
# episode_categories_check RUN DIR: independent awk computation of the episode
# categories (scripts/episode_categories.awk) from RUN's challenging/ logs,
# written to DIR/episode_categories_awk.csv and compared with the Python
# classification DIR/episode_categories.csv (analyze_accuracy.py).
episode_categories_check() {
  local run="$1" dir="$2" q="$WORK/episode_queries.csv"
  mkdir -p "$WORK"
  zcat -f "$run"/challenging/queries_M*.csv* > "$q"
  { echo "scenario,total_counters,category,method_label,n_seed_alpha,n_queries,tie_recall_mean_pct,tie_recall_sd_pct"
    awk -F, -f "$SRC/scripts/episode_categories.awk" "$run"/challenging/episodes_M*.csv "$q" \
      | sort -t, -k1,1 -k2,2n -k3,3 -k4,4; } > "$dir/episode_categories_awk.csv"
  rm -f "$q"
  python3 "$SRC/scripts/compare_episode_categories.py" "$dir/episode_categories.csv" "$dir/episode_categories_awk.csv"
}
