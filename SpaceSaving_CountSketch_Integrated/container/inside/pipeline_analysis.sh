#!/usr/bin/env bash
# Statistics, completeness checks and plots from the raw CSVs of this run.
PIPELINE=pipeline_analysis
source "$(dirname "$0")/common.sh"
MODE="${1:-full}"
mkdir -p "$OUT/analysis"
status=0
if [[ -d "$OUT/sensitivity" ]]; then
  run_checked "accuracy analysis" "$OUT/analysis/accuracy.log" \
    python3 "$SRC/scripts/analyze_accuracy.py" --run-dir "$OUT" --out "$OUT/analysis/accuracy" --mode "$MODE" || status=1
  # Independent awk computation of the episode categories (RQ1 point 7) must
  # match analyze_accuracy.py's episode_categories.csv.
  if [[ -d "$OUT/challenging" && -f "$OUT/analysis/accuracy/episode_categories.csv" ]]; then
    run_checked "episode categories: python == awk" "$OUT/analysis/accuracy/episode_categories_compare.txt" \
      episode_categories_check "$OUT" "$OUT/analysis/accuracy" || status=1
  fi
fi
if [[ -d "$OUT/benchmark/main" ]]; then
  run_checked "benchmark analysis" "$OUT/analysis/benchmark.log" \
    python3 "$SRC/scripts/analyze_benchmark.py" --run-dir "$OUT" --out "$OUT/analysis/benchmark" \
    --accuracy-summary "$OUT/analysis/accuracy/summary_by_config.csv" || status=1
fi
# Supplementary statistics (formerly diagnostics/SUPPLEMENTARY_TABLES.md, made by
# hand after the run): paired Block - Periodic for all/aligned/non-aligned
# queries, certification soundness, best B, merge-error diagnostic. Needs the
# full grid and the accuracy stage's merge_error_diagnostic.csv.
if [[ $MODE == full && -f "$OUT/diagnostics/merge_error_diagnostic.csv" ]]; then
  run_checked "supplementary statistics" "$OUT/analysis/supplementary.log" \
    python3 "$SRC/scripts/supplementary_analysis.py" --run-dir "$OUT" \
    --diagnostic "$OUT/diagnostics/merge_error_diagnostic.csv" --out "$OUT/analysis/supplementary" || status=1
fi
exit $status
