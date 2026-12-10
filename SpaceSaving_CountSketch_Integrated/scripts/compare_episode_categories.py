#!/usr/bin/env python3
"""Check that analyze_accuracy.py's (fixed) episode_categories.csv matches the
awk-computed diagnostics/episode_categories_corrected.csv for the main grid.
Usage: compare_episode_categories.py PYTHON_CSV AWK_CSV  (exit 1 on mismatch)"""
import sys

import pandas as pd

py = pd.read_csv(sys.argv[1])
py = py[py.experiment == "challenging"]
aw = pd.read_csv(sys.argv[2])
m = py.merge(aw, on=["scenario", "total_counters", "category", "method_label"], how="outer", indicator=True)
missing = m[m._merge != "both"]
d_mean = (m.tie_recall_mean * 100 - m.tie_recall_mean_pct).abs().max()
d_sd = (m.tie_recall_sd.fillna(0) * 100 - m.tie_recall_sd_pct).abs().max()
d_n = (m.n_queries_x != m.n_queries_y).sum()
print(f"rows python={len(py)} awk={len(aw)} unmatched={len(missing)} "
      f"max|mean diff|={d_mean:.6f}pp max|sd diff|={d_sd:.6f}pp n_queries mismatches={d_n}")
ok = len(missing) == 0 and d_mean < 1e-3 and d_sd < 1e-3 and d_n == 0
print("MATCH" if ok else "MISMATCH")
if len(missing):
    print(missing.head(20).to_string())
sys.exit(0 if ok else 1)
