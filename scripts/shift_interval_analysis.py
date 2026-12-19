#!/usr/bin/env python3
"""Amendment A3 (docs/CHALLENGING_WORKLOADS.md): shift-interval sweep of the
`repeated` workload.

Reads <run>/sweeps/shift_interval/epoch*_M*.csv (per-run CSVs of
windowed_experiment) and writes, to --out:
  shift_interval_summary.csv   mean/SD over seed-alpha runs of all-query,
                               aligned and non-aligned tie-aware recall
  shift_interval_paired.csv    same-run difference vs Periodic-Reset (pp):
                               mean, SD, min, max, wins/ties/losses
  consistency.txt              epoch 1.3 rows vs the reference run's
                               challenging/ `repeated` rows (non-timing columns);
                               the reference is the accuracy stage of the same
                               run or a run given with --official, and must
                               contain challenging_M<m>.csv for every swept M
  SHIFT_INTERVAL.md
Exit code 1 if the consistency check fails.
"""
import argparse
import glob
import os
import re
import sys

import numpy as np
from measurements import read_measurements
import pandas as pd

TIMING = {"update_ms", "query_ms", "runtime_ms"}


def label(row):
    m, b = row["method"], int(row["blocks"])
    if m.startswith("Cumulative"):
        return "Cumulative"
    if m.startswith("Periodic"):
        return "Periodic-Reset"
    return ("Naive" if m.startswith("Naive") else "Bound-Aware") + f" B={b}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--official", required=True,
                    help="reference accuracy run directory (this run or --official), for the consistency check")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    frames = []
    for p in sorted(glob.glob(os.path.join(a.run_dir, "sweeps", "shift_interval", "epoch*_M*.csv"))):
        if ".queries" in p:
            continue
        frames.append(read_measurements(p).assign(source=os.path.basename(p)))
    if not frames:
        sys.exit("no shift_interval CSVs")
    df = pd.concat(frames, ignore_index=True)
    df["epoch_w"] = df.workload_params.str.extract(r"epoch_w=([0-9.]+)")[0].astype(float)
    df["method_label"] = df.apply(label, axis=1)
    qc, ac = df.query_count, df.aligned_query_count
    df["nonaligned_tie_recall"] = (df.tie_recall * qc - df.aligned_tie_recall.fillna(0) * ac) / (qc - ac)
    bad = int(df.bound_violations.sum())

    keys = ["epoch_w", "total_counters", "method_label"]
    summ = df.groupby(keys).agg(
        n_runs=("tie_recall", "size"),
        all_mean=("tie_recall", "mean"), all_sd=("tie_recall", "std"),
        aligned_mean=("aligned_tie_recall", "mean"),
        nonaligned_mean=("nonaligned_tie_recall", "mean"), nonaligned_sd=("nonaligned_tie_recall", "std"),
    ).reset_index()
    for c in summ.columns:
        if c.endswith("_mean") or c.endswith("_sd"):
            summ[c] = summ[c] * 100
    summ.to_csv(os.path.join(a.out, "shift_interval_summary.csv"), index=False)

    run = ["epoch_w", "scenario", "workload_params", "window", "query_interval",
           "total_counters", "alpha", "repeat", "seed"]
    per = df.set_index(run + ["method_label"])
    rows = []
    for metric in ["tie_recall", "nonaligned_tie_recall"]:
        wide = per[metric].unstack("method_label")
        if wide.isna().any().any():
            raise ValueError("incomplete epoch pairs")
        for ml in wide.columns:
            if ml == "Periodic-Reset":
                continue
            d = (wide[ml] - wide["Periodic-Reset"]) * 100
            for (e, m), g in d.groupby(level=["epoch_w", "total_counters"]):
                g = g.dropna()
                rows.append(dict(metric=metric, epoch_w=e, total_counters=m, method_label=ml, n_pairs=len(g),
                                 diff_mean_pp=g.mean(), diff_sd_pp=g.std(), diff_min_pp=g.min(),
                                 diff_max_pp=g.max(), wins=int((g > 1e-9).sum()), ties=int((g.abs() <= 1e-9).sum()),
                                 losses=int((g < -1e-9).sum())))
    pairs = pd.DataFrame(rows)
    pairs.to_csv(os.path.join(a.out, "shift_interval_paired.csv"), index=False)

    # Consistency: epoch 1.3 must reproduce the reference run's `repeated` rows.
    lines, ok = [], True
    for m in sorted(df.total_counters.unique()):
        offp = os.path.join(a.official, "challenging", f"challenging_M{m}.csv")
        if not os.path.exists(offp):
            lines.append(f"M={m}: reference {offp} missing: consistency check FAILED")
            ok = False
            continue
        off = read_measurements(offp)
        off = off[off.scenario == "repeated"].reset_index(drop=True)
        new = df[(df.epoch_w == 1.3) & (df.total_counters == m)].drop(
            columns=["source", "epoch_w", "method_label", "nonaligned_tie_recall"]).reset_index(drop=True)
        cols = [c for c in off.columns if c not in TIMING]
        same = len(off) == len(new) and off[cols].astype(str).equals(new[cols].astype(str))
        ok &= same
        lines.append(f"M={m}: reference repeated rows={len(off)} new epoch1.3 rows={len(new)} "
                     f"non-timing columns {'IDENTICAL' if same else 'DIFFER'}")
    lines.append(f"bound_violations total={bad}")
    ok &= bad == 0
    open(os.path.join(a.out, "consistency.txt"), "w").write("\n".join(lines) + "\n")

    fmt = lambda v: f"{v:.2f}"
    show = pairs[pairs.method_label.isin(["Naive B=2", "Naive B=8", "Bound-Aware B=2", "Bound-Aware B=8", "Cumulative"])]
    md = ["# Shift-interval sweep (amendment A3)", "", *lines, "",
          "## Recall (%), mean/SD over seed-alpha runs", "", summ.to_string(index=False, float_format=fmt), "",
          "## Same-run difference vs Periodic-Reset (pp)", "", show.to_string(index=False, float_format=fmt)]
    open(os.path.join(a.out, "SHIFT_INTERVAL.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
