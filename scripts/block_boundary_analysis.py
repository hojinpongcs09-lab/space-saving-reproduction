#!/usr/bin/env python3
"""Amendment A4 (docs/CHALLENGING_WORKLOADS.md): do bursts that straddle a
block boundary hurt the Block-based methods?

For each query t and B in {2, 4, 8}: block boundaries inside the window are
t - W + j*W/B (j = 1..B-1). A burst's in-window part is
[max(start, t-W), min(end, t)) (0-based packet positions). Per B, a query is
  all_bursts_in_one_block  if every in-window burst part lies inside one block,
  some_burst_spans_blocks  otherwise;
queries with no burst in the window are excluded. Reported: tie-aware recall
of Naive B and Bound-Aware B per category, mean/SD over seed-alpha runs.
Observational: categories are not randomized (see A4 caveat).

Inputs: the official run's challenging/ (burst only) and sweeps/burst_shape/
query + episode logs. Output: CSV + markdown table in --out.
"""
import argparse
import glob
import os
import re
import sys

import numpy as np
from measurements import read_measurements
import pandas as pd

KEYS = ["scenario", "alpha", "repeat", "window", "total_counters", "workload_params", "seed"]


def pairs(run_dir):
    out = []
    for q in sorted(glob.glob(os.path.join(run_dir, "challenging", "queries_M*.csv*"))):
        e = re.sub(r"\.gz$", "", q.replace("queries_M", "episodes_M"))
        out.append(("challenging", q, e))
    for q in sorted(glob.glob(os.path.join(run_dir, "sweeps", "burst_shape", "*.queries.csv*"))):
        e = re.sub(r"\.gz$", "", q.replace(".queries.csv", ".episodes.csv"))
        out.append(("sweep:burst_shape", q, e))
    return out


def categorize(t, W, B, starts, ends):
    """Return category for query t, or None if no burst lies in the window."""
    ws = t - W
    lo = np.maximum(starts, ws)
    hi = np.minimum(ends, t)
    inside = hi > lo
    if not inside.any():
        return None
    block = W // B
    # block index of first and last packet of each in-window part
    first = (lo[inside] - ws) // block
    last = (hi[inside] - 1 - ws) // block
    return "some_burst_spans_blocks" if (last > first).any() else "all_bursts_in_one_block"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True, help="official run directory (read-only)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rows = []
    for exp, qpath, epath in pairs(a.run_dir):
        q = read_measurements(qpath)
        q = q[(q.scenario == "burst") & (q.blocks > 0)]
        e = read_measurements(epath)
        e = e[e.scenario == "burst"]
        if q.empty or e.empty:
            continue
        ep = {k: g for k, g in e.groupby(KEYS)}
        for key, qs in q.groupby(KEYS):
            g = ep.get(key)
            if g is None:
                raise ValueError(f"missing episodes for {key}")
            starts = g["start"].to_numpy(dtype=np.int64)
            ends = g["end"].to_numpy(dtype=np.int64)
            W = int(key[3])
            cats = {}
            for (t, B) in qs[["packet_index", "blocks"]].drop_duplicates().itertuples(index=False):
                cats[(int(t), int(B))] = categorize(int(t), W, int(B), starts, ends)
            qs = qs.assign(category=[cats[(int(t), int(b))] for t, b in zip(qs.packet_index, qs.blocks)])
            qs = qs.dropna(subset=["category"])
            for (cat, method, B), sub in qs.groupby(["category", "method", "blocks"]):
                rows.append(dict(experiment=exp, scenario=key[0], alpha=key[1], repeat=key[2], seed=key[6], window=W,
                                 total_counters=key[4], workload_params=key[5], blocks=int(B),
                                 method="Naive" if method.startswith("Naive") else "Bound-Aware",
                                 category=cat, n_queries=len(sub), tie_recall=sub.tie_recall.mean()))
    if not rows:
        sys.exit("no burst query/episode logs found")
    per_run = pd.DataFrame(rows)
    per_run.to_csv(os.path.join(a.out, "block_boundary_per_run.csv"), index=False)
    keys = ["experiment", "workload_params", "total_counters", "blocks", "method", "category"]
    agg = per_run.groupby(keys).agg(n_runs=("tie_recall", "size"), n_queries=("n_queries", "sum"),
                                    tie_recall_mean_pct=("tie_recall", lambda v: v.mean() * 100),
                                    tie_recall_sd_pct=("tie_recall", lambda v: v.std(ddof=1) * 100)).reset_index()
    agg.to_csv(os.path.join(a.out, "block_boundary_summary.csv"), index=False)
    # Same-run difference (spans - one block), only where a run has both categories.
    w = per_run.pivot_table(index=["experiment", "workload_params", "total_counters", "blocks", "method",
                                   "alpha", "repeat", "seed"], columns="category", values="tie_recall").reset_index()
    if {"some_burst_spans_blocks", "all_bursts_in_one_block"} <= set(w.columns):
        w = w.dropna(subset=["some_burst_spans_blocks", "all_bursts_in_one_block"])
        w["diff_pp"] = (w.some_burst_spans_blocks - w.all_bursts_in_one_block) * 100
        d = w.groupby(["experiment", "workload_params", "total_counters", "blocks", "method"]).diff_pp.agg(
            ["size", "mean", "std", "min", "max"]).reset_index()
        d.columns = ["experiment", "workload_params", "total_counters", "blocks", "method", "n_runs",
                     "diff_mean_pp", "diff_sd_pp", "diff_min_pp", "diff_max_pp"]
        d.to_csv(os.path.join(a.out, "block_boundary_paired_diff.csv"), index=False)
    else:
        d = pd.DataFrame()
    lines = ["# Block-boundary analysis of bursts (amendment A4)", "",
             "Generated by scripts/block_boundary_analysis.py from " + os.path.basename(os.path.normpath(a.run_dir)) +
             ". Observational categories; per-run means over query points, then mean/SD over seed-alpha runs.", "",
             "## Recall by category (%)", "", agg.to_string(index=False, float_format=lambda v: f"{v:.2f}"), "",
             "## Same-run difference: spans blocks minus one block (pp)", "",
             d.to_string(index=False, float_format=lambda v: f"{v:+.2f}") if not d.empty else "(no run has both)"]
    open(os.path.join(a.out, "BLOCK_BOUNDARY.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[:8]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
