#!/usr/bin/env python3
"""Supplementary statistics for the final report, computed from the raw CSVs
of one native-container run (read-only) plus the merge-error diagnostic.

The analysis stage (container/inside/pipeline_analysis.sh) runs it on its own
run with --out <run>/analysis/supplementary, before the MANIFEST is written.
Run by hand on a finished run, --out must be outside the run directory
(its MANIFEST is fixed).

Tables:
  1. paired Block - Periodic-Reset (all / aligned / non-aligned queries), all
     B and both merges, per scenario x M: mean, SD over the 9 same-seed pairs
     (3 alphas x 3 seeds; not independent across alphas), wins/ties/losses.
  2. certification soundness and certification-vs-recall from per-query logs.
  3. best block count per scenario x M (by mean tie recall, Naive and Bound).
  4. merge-error diagnostic summary (Bound-Aware vs Naive mechanism).
  5. accuracy / query-cost table joining batch-benchmark query medians.
"""
import argparse
import glob
import os

import numpy as np
from measurements import CONFIG, RUN, read_measurements, require_unique, valid_seed_grid
import pandas as pd

LABEL = {
    ("Cumulative-SpaceSaving", 0): "Cumulative",
    ("Periodic-Reset-SpaceSaving", 0): "Periodic-Reset",
}
for b in (2, 4, 8):
    LABEL[("Naive-Block-Merge", b)] = f"Naive B={b}"
    LABEL[("Bound-Aware-Block-Merge", b)] = f"Bound-Aware B={b}"
BLOCK_LABELS = [f"{m} B={b}" for b in (2, 4, 8) for m in ("Naive", "Bound-Aware")]


def load_runs(run_dir):
    frames = []
    for exp, pattern in (("sensitivity", "sensitivity/window_M*.csv"),
                         ("challenging", "challenging/challenging_M*.csv")):
        for f in sorted(glob.glob(os.path.join(run_dir, pattern))):
            d = read_measurements(f)
            d["experiment"] = exp
            frames.append(d)
    d = pd.concat(frames, ignore_index=True).fillna({"workload_params": "legacy"})
    d["label"] = [LABEL[(m, int(b))] for m, b in zip(d.method, d.blocks)]
    return d


def md(df, floatfmt=2):
    """Minimal GitHub markdown table (no tabulate dependency)."""
    def cell(v):
        if isinstance(v, (float, np.floating)):
            return "" if np.isnan(v) else f"{v:.{floatfmt}f}"
        return str(v)
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join(cell(v) for v in row) + " |")
    return "\n".join(lines)


def paired_vs_periodic(d):
    rows = []
    key = RUN
    require_unique(d, key + ["label"])
    per = d[d.label == "Periodic-Reset"].set_index(key).sort_index()
    for metric, col in (("all", "tie_recall"), ("aligned", "aligned_tie_recall"),
                        ("nonaligned", None)):
        for lab in BLOCK_LABELS:
            blk = d[d.label == lab].set_index(key).sort_index()
            if not blk.index.equals(per.index):
                raise ValueError("unpaired periodic and block measurements")
            if col is None:
                # non-aligned recall reconstructed from all/aligned and counts
                def nonal(x):
                    n, na = x.query_count, x.aligned_query_count
                    return (x.tie_recall * n - x.aligned_tie_recall * na) / (n - na)
                diff = (nonal(blk) - nonal(per)) * 100
            else:
                diff = (blk[col] - per[col]) * 100
            g = diff.groupby(level=["experiment", "scenario", "total_counters"])
            for (exp, sc, m), s in g:
                rows.append(dict(experiment=exp, scenario=sc, M=m, method=lab, queries=metric,
                                 mean_pp=s.mean(), sd_pp=s.std(ddof=1), min_pp=s.min(), max_pp=s.max(),
                                 wins=int((s > 1e-9).sum()), ties=int((s.abs() <= 1e-9).sum()),
                                 losses=int((s < -1e-9).sum()), n_pairs=len(s)))
    return pd.DataFrame(rows)


def certification(run_dir, runs):
    rows = []
    for exp, pattern in (("sensitivity", "sensitivity/queries_M*.csv.gz"),
                         ("challenging", "challenging/queries_M*.csv.gz")):
        parts = []
        for f in sorted(glob.glob(os.path.join(run_dir, pattern))):
            q = read_measurements(f).assign(experiment=exp).fillna({"workload_params": "legacy"})
            q = q[q.method == "Bound-Aware-Block-Merge"]
            parts.append(q)
        if not parts:
            raise ValueError(f"missing query logs for {exp}")
        q = pd.concat(parts, ignore_index=True)
        key = ["experiment", "scenario", "workload_params", "alpha", "repeat", "seed", "window",
               "total_counters", "blocks"]
        require_unique(q, key + ["packet_index"])
        expected = runs[(runs.method == "Bound-Aware-Block-Merge") &
                        (runs.experiment == exp)].fillna({"workload_params": "legacy"})
        counts = q.groupby(key).size()
        expected_counts = expected.set_index(key).query_count
        if (not counts.sort_index().equals(expected_counts.sort_index())
                or not q.membership_certified.isin([0, 1]).all()
                or not q.topk_set_valid.isin([0, 1]).all()):
            raise ValueError(f"incomplete certification data for {exp}")
        for (sc, m, b, cert), g in q.groupby(["scenario", "total_counters", "blocks",
                                              "membership_certified"]):
            rows.append(dict(experiment=exp, scenario=sc, M=m, B=b, certified=int(cert),
                             queries=len(g), tie_recall_pct=g.tie_recall.mean() * 100,
                             set_valid_pct=g.topk_set_valid.mean() * 100))
    return pd.DataFrame(rows)


def best_blocks(d):
    s = d.groupby(["experiment", "scenario", "total_counters", "label"]).tie_recall.mean().unstack() * 100
    out = []
    for idx, r in s.iterrows():
        rec = dict(experiment=idx[0], scenario=idx[1], M=idx[2],
                   periodic=r["Periodic-Reset"], cumulative=r["Cumulative"])
        for m in ("Naive", "Bound-Aware"):
            vals = {b: r[f"{m} B={b}"] for b in (2, 4, 8)}
            best = max(vals.values())
            rec[f"best_B_{m}"] = "/".join(str(b) for b, v in vals.items() if abs(v - best) < 1e-9)
            rec[f"best_{m}"] = best
        out.append(rec)
    return pd.DataFrame(out)


def merge_diag(path):
    d = read_measurements(path)
    for c in ("bound_intruder_untracked_inflation_over_kth", "bound_intruder_error_sum_over_kth",
              "bound_intruder_mean_overestimate_over_kth"):
        d[c + "_w"] = d[c] * d.bound_intruders
    g = d.groupby(["scenario", "total_counters", "blocks"]).agg(
        naive_misses=("naive_misses", "sum"), bound_misses=("bound_misses", "sum"),
        naive_intruders=("naive_intruders", "sum"), bound_intruders=("bound_intruders", "sum"),
        naive_intruders_fresh=("naive_intruders_fresh", "sum"),
        bound_intruders_fresh=("bound_intruders_fresh", "sum"),
        infl=("bound_intruder_untracked_inflation_over_kth_w", "sum"),
        err=("bound_intruder_error_sum_over_kth_w", "sum"),
        naive_rel_err_pct=("naive_mean_rel_err", "mean"), mid_rel_err_pct=("midpoint_mean_rel_err", "mean"),
    ).reset_index()
    with np.errstate(invalid="ignore", divide="ignore"):
        g["bound_intr_untracked_inflation_over_kth"] = g.infl / g.bound_intruders
        g["bound_intr_error_sum_over_kth"] = g.err / g.bound_intruders
    g = g.drop(columns=["infl", "err"])
    g["naive_rel_err_pct"] *= 100
    g["mid_rel_err_pct"] *= 100
    return g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--diagnostic", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    d = load_runs(a.run_dir)
    if len(d) != 9 * 3 * 3 * 6 * 8:
        raise ValueError(f"incomplete main grid: {len(d)} rows")
    if not valid_seed_grid(d, CONFIG, 3):
        raise ValueError("the full main grid requires three distinct seeds per setting")

    pv = paired_vs_periodic(d)
    pv.to_csv(os.path.join(a.out, "paired_block_minus_periodic_all_B.csv"), index=False)
    cert = certification(a.run_dir, d)
    cert.to_csv(os.path.join(a.out, "certification_vs_recall.csv"), index=False)
    bb = best_blocks(d)
    bb.to_csv(os.path.join(a.out, "best_block_count.csv"), index=False)
    mg = merge_diag(a.diagnostic)
    mg.to_csv(os.path.join(a.out, "merge_error_diagnostic_summary.csv"), index=False)

    certified = cert[cert.certified == 1]
    if not (certified.set_valid_pct == 100).all():
        raise ValueError("incorrectly certified set")
    with open(os.path.join(a.out, "SUPPLEMENTARY_TABLES.md"), "w") as f:
        f.write("# Supplementary tables\n\nSources within the run include "
                "`sensitivity/`, `challenging/` and the merge-error diagnostic.\n"
                "Pairs: 9 = 3 alphas x 3 seeds per cell, NOT 9 independent samples; "
                "wins/ties/losses count same-seed pairs.\n\n")
        f.write("## 1. Certification soundness (Bound-Aware, every query of the main grids)\n\n")
        f.write(f"{int(certified.queries.sum())} queries certified. "
                "All certified sets passed tie-aware validation.\n\n")
        metrics = ["queries", "tie_recall_pct", "set_valid_pct"]
        agg = cert.groupby(["experiment", "certified"])[metrics].apply(
            lambda g: pd.Series(dict(queries=g.queries.sum(),
                                     tie_recall_pct=np.average(g.tie_recall_pct, weights=g.queries),
                                     set_valid_pct=np.average(g.set_valid_pct, weights=g.queries)))
        ).reset_index()
        f.write(md(agg) + "\n\n")
        f.write("## 2. Block minus Periodic-Reset, tie recall (pp), M in {400, 1600, 10000}\n\n")
        sel = pv[pv.M.isin([400, 1600, 10000])].copy()
        sel["cell"] = sel.apply(lambda r: f"{r.mean_pp:+.2f} ±{r.sd_pp:.2f} ({r.wins}/{r.ties}/{r.losses})", axis=1)
        for qset in ("all", "aligned", "nonaligned"):
            t = sel[sel.queries == qset].pivot_table(index=["experiment", "scenario", "M"], columns="method",
                                                     values="cell", aggfunc="first")[BLOCK_LABELS].reset_index()
            f.write(f"### {qset} queries — mean ±SD (wins/ties/losses of 9 pairs)\n\n" + md(t) + "\n\n")
        f.write("## 3. Best block count per scenario and M (mean tie recall %)\n\n" + md(bb) + "\n\n")
        f.write("## 4. Merge-error diagnostic (sum over 3 alphas x 3 seeds x 39 queries)\n\n"
                "Misses = mandatory true Top-k flows (count strictly above the k-th) not returned. "
                "Intruders = returned flows with true count below the k-th. "
                "untracked_inflation = (upper - naive)/kth = sum of min counters of blocks not tracking "
                "the flow; error_sum = (naive - lower)/kth = sum of per-block e.\n\n"
                + md(mg, 3) + "\n")
    print("supplementary analysis written to", a.out)


if __name__ == "__main__":
    main()
