#!/usr/bin/env python3
"""Real-trace experiment (amendment A5, docs/REAL_TRACE.md): "Reported" section.

Input
  --runs DIR    windowed_experiment --trace-file CSVs, one per key x segment x M
                (workload_params "key=<k>;segment=<i>"; file names do not matter)
  --stats CSV   per-segment statistics written by build/pcap_to_ids
  --logs DIR    optional: the jobs' console logs; each must end with "Saved"
                (a run that aborted under --validate leaves no "Saved" line)

Output (--out)
  trace_recall.csv       tie-aware recall all / aligned / non-aligned, mean ± SD
                         over segments, per key, M and method
  trace_paired.csv       same-segment Block − Periodic-Reset (pp) for all /
                         aligned / non-aligned: mean, SD, min, max, W/T/L
  trace_validation.csv   bound violations and certified queries per key, M, method
  trace_segments.csv     trace description (copy of the converter statistics)
  TRACE_RESULTS.md       the tables in Markdown

Non-aligned recall of a run is exact from its CSV row:
  (tie_recall * query_count - aligned_tie_recall * aligned_query_count)
  / (query_count - aligned_query_count).
The expected design is fixed, not taken from the input: keys {5tuple, src},
segments 1..--segments, M = --counters, and the 8 methods (Cumulative,
Periodic-Reset, Naive and Bound-Aware with B = 2, 4, 8). Defaults are the
pre-registered full run (5 segments, M 400,800,1600,3200,6400,10000).
Exit status 1 if a bound violation, a missing or unexpected (key, segment, M,
method) combination (also when a whole key is absent), a duplicate, a missing
statistics row, or a job log without "Saved" is found.
"""
import argparse
import glob
import os
import sys

import numpy as np
from measurements import read_measurements
import pandas as pd

KEYS = ["5tuple", "src"]
METHODS = sorted(["Cumulative", "Periodic-Reset"] +
                 [f"{m} B={b}" for m in ("Naive", "Bound-Aware") for b in (2, 4, 8)])

SHORT = {"Cumulative-SpaceSaving": "Cumulative", "Periodic-Reset-SpaceSaving": "Periodic-Reset",
         "Naive-Block-Merge": "Naive", "Bound-Aware-Block-Merge": "Bound-Aware"}


def label(r):
    m = SHORT[r["method"]]
    return m if r["blocks"] == 0 else f"{m} B={r['blocks']}"


def summary(x):
    x = np.asarray(x, dtype=float)
    return dict(n=len(x), mean=x.mean(), sd=x.std(ddof=1) if len(x) > 1 else np.nan, min=x.min(),
                max=x.max(), wins=int((x > 0).sum()), ties=int((x == 0).sum()), losses=int((x < 0).sum()))


def md_table(df, cols):
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df[cols].iterrows():
        out.append("| " + " | ".join("" if pd.isna(r[c]) else (f"{r[c]:.2f}" if isinstance(r[c], float) else str(r[c]))
                                     for c in cols) + " |")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", required=True)
    ap.add_argument("--stats", required=True)
    ap.add_argument("--logs")
    ap.add_argument("--out", required=True)
    ap.add_argument("--segments", type=int, default=5, help="expected segments 1..N (default 5)")
    ap.add_argument("--counters", default="400,800,1600,3200,6400,10000",
                    help="expected M list (default: the full run's)")
    a = ap.parse_args()
    exp_segs = list(range(1, a.segments + 1))
    exp_ms = sorted(int(x) for x in a.counters.split(","))
    os.makedirs(a.out, exist_ok=True)
    problems, notes = [], []

    files = sorted(glob.glob(os.path.join(a.runs, "*.csv")))
    if not files:
        sys.exit(f"no CSV files in {a.runs}")
    d = pd.concat([read_measurements(f) for f in files], ignore_index=True)
    if (d.scenario != "trace").any():
        problems.append("non-trace rows in the input")
    kv = d.workload_params.str.extract(r"key=([^;]+);segment=(\d+)")
    d["key"], d["segment"] = kv[0], kv[1].astype(int)
    d["method_label"] = d.apply(label, axis=1)
    d["M"] = d.total_counters
    for c in ["tie_recall", "aligned_tie_recall"]:
        d[c] = 100 * d[c]
    na = d.query_count - d.aligned_query_count
    d["nonaligned_tie_recall"] = (d.tie_recall * d.query_count - d.aligned_tie_recall * d.aligned_query_count) / na
    keys, segs, ms, methods = (sorted(d.key.unique()), sorted(d.segment.unique()), sorted(d.M.unique()),
                               sorted(d.method_label.unique()))
    notes.append(f"{len(files)} CSV files, {len(d)} rows; keys {keys}; segments {segs}; M {ms}; "
                 f"{len(methods)} methods; queries per run {sorted(d.query_count.unique())} "
                 f"(aligned {sorted(d.aligned_query_count.unique())}); W = {sorted(d.window.unique())}, "
                 f"k = {sorted(d.topk.unique())}, events = {sorted(d.events.unique())}")
    expected = pd.MultiIndex.from_product([KEYS, exp_segs, exp_ms, METHODS],
                                          names=["key", "segment", "M", "method_label"])
    got = pd.MultiIndex.from_frame(d[["key", "segment", "M", "method_label"]])
    missing, extra = expected.difference(got), got.difference(expected)
    dup = int(got.duplicated().sum())
    notes.append(f"expected design: keys {KEYS}, segments {exp_segs}, M {exp_ms}, {len(METHODS)} methods "
                 f"= {len(expected)} rows; missing {len(missing)}, unexpected {len(extra)}, duplicates {dup}")
    for k in KEYS:
        if k not in keys:
            problems.append(f"key {k}: no runs at all")
    if len(missing) or len(extra) or dup:
        problems.append(f"expected {len(expected)} (key, segment, M, method) rows, got {len(d)}: "
                        f"{len(missing)} missing (e.g. {list(missing[:3])}), {len(extra)} unexpected "
                        f"(e.g. {list(extra[:3])}), {dup} duplicates")
    bv = int(d.bound_violations.sum())
    notes.append(f"bound_violations total = {bv}")
    if bv:
        problems.append(f"bound_violations total = {bv}")
    if a.logs:
        logs = sorted(glob.glob(os.path.join(a.logs, "*.log")))
        def finished(path):
            lines = open(path).read().splitlines()
            return bool(lines) and lines[-1].startswith("Saved ")
        bad = [os.path.basename(f) for f in logs if not finished(f)]
        notes.append(f"job logs: {len(logs)}, without a final 'Saved' line: {len(bad)}")
        if bad or len(logs) != len(files):
            problems.append(f"job logs: {len(logs)} for {len(files)} CSVs; incomplete: {bad[:5]}")

    # ---- recall ----------------------------------------------------------------
    rows = []
    for (k, m, ml), g in d.groupby(["key", "M", "method_label"]):
        r = dict(key=k, M=m, method=ml, n_segments=len(g))
        for c, n in [("tie_recall", "all"), ("aligned_tie_recall", "aligned"), ("nonaligned_tie_recall", "nonaligned")]:
            r[f"{n}_mean_pct"] = g[c].mean()
            r[f"{n}_sd_pct"] = g[c].std(ddof=1) if len(g) > 1 else np.nan
        rows.append(r)
    rec = pd.DataFrame(rows)
    rec.to_csv(os.path.join(a.out, "trace_recall.csv"), index=False)

    # ---- same-segment Block − Periodic ----------------------------------------
    per = d[d.method_label == "Periodic-Reset"].set_index(["key", "segment", "M"])
    rows = []
    for (k, m, ml), g in d[d.blocks > 0].groupby(["key", "M", "method_label"]):
        g = g.set_index(["key", "segment", "M"])
        r = dict(key=k, M=m, method=ml, blocks=int(g.blocks.iloc[0]), M_per_B=m // int(g.blocks.iloc[0]))
        for c, n in [("tie_recall", "all"), ("aligned_tie_recall", "aligned"), ("nonaligned_tie_recall", "nonaligned")]:
            s = summary(g[c] - per.loc[g.index, c])
            for sk, sv in s.items():
                r[f"{n}_{sk}"] = sv
        rows.append(r)
    pair = pd.DataFrame(rows)
    pair.to_csv(os.path.join(a.out, "trace_paired.csv"), index=False)

    # ---- validation ------------------------------------------------------------
    d["certified_queries"] = (d.certification_rate.fillna(0) * d.query_count).round().astype(int)
    val = d.groupby(["key", "M", "method_label"]).agg(
        bound_violations=("bound_violations", "sum"), queries=("query_count", "sum"),
        certified_queries=("certified_queries", "sum")).reset_index()
    val.to_csv(os.path.join(a.out, "trace_validation.csv"), index=False)
    certified = int(val.certified_queries.sum())
    notes.append(f"certified queries (Bound-Aware, all keys/M/B): {certified}; every run used --validate, "
                 f"which aborts on a wrongly certified set or order, so all {certified} are correct "
                 f"if every job completed")

    # ---- trace description ------------------------------------------------------
    st = read_measurements(a.stats)
    st.to_csv(os.path.join(a.out, "trace_segments.csv"), index=False)
    full_st = st[st.segment.astype(str) != "partial"]
    have = set(zip(full_st.segment.astype(int), full_st.key))
    no_stats = [(i, k) for i in exp_segs for k in KEYS if (i, k) not in have]
    if no_stats:
        problems.append(f"statistics rows missing for (segment, key): {no_stats[:5]}")

    # ---- markdown -----------------------------------------------------------------
    md = ["# Real-trace experiment (A5)", "",
          "Generated by `scripts/analyze_trace.py`; definitions in docs/REAL_TRACE.md.", "",
          "## Checks", ""] + [f"- {n}" for n in notes] + ["", f"**Result: {'FAIL' if problems else 'PASS'}**"] + \
         [f"- {p}" for p in problems]
    desc = full_st.copy()
    desc["top_share_pct"] = 100 * desc.top_share
    md += ["", "## Trace description (per segment and key)", "",
           md_table(desc, ["segment", "key", "packets", "distinct_flows", "top_share_pct", "ipv4", "ipv6",
                           "ports0_not_tcp_udp", "ports0_later_fragment", "ports0_l4_truncated",
                           "skipped_total", "skipped_non_ip", "duration_s"])]
    if (st.segment.astype(str) == "partial").any():
        md += ["", "The trace ended before all segments were full; the incomplete segment (row `partial` in "
               "`trace_segments.csv`) is not used."]
    for k in keys:
        t = rec[rec.key == k].copy()
        for n in ["all", "aligned", "nonaligned"]:
            t[n] = t.apply(lambda r: f"{r[n + '_mean_pct']:.2f} ±{r[n + '_sd_pct']:.2f}", axis=1)
        md += ["", f"## Tie-aware recall (%), key `{k}`, mean ±SD over {len(segs)} segments", "",
               md_table(t, ["M", "method", "all", "aligned", "nonaligned"])]
        p = pair[pair.key == k].copy()
        for n in ["all", "aligned", "nonaligned"]:
            p[n] = p.apply(lambda r: f"{r[n + '_mean']:+.2f} ±{r[n + '_sd']:.2f} [{r[n + '_min']:+.2f}, "
                                     f"{r[n + '_max']:+.2f}] ({r[n + '_wins']}/{r[n + '_ties']}/{r[n + '_losses']})",
                           axis=1)
        md += ["", f"## Same-segment Block − Periodic-Reset (pp), key `{k}`: mean ±SD [min, max] (W/T/L)", "",
               md_table(p, ["M", "method", "M_per_B", "all", "aligned", "nonaligned"])]
    md += ["", "Bound violations and certified queries per key, M and method: `trace_validation.csv`."]
    with open(os.path.join(a.out, "TRACE_RESULTS.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(notes))
    if problems:
        print("FAIL:\n  " + "\n  ".join(problems), file=sys.stderr)
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
