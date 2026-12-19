#!/usr/bin/env python3
"""Amendment A6 (docs/CHALLENGING_WORKLOADS.md): recall as a function of the
query's reset phase phi = (t mod W) / W.

Input: one invocation per B with `--blocks B --query-interval W/B`
(files <phase-dir>/B<b>_M<m>.csv and .queries.csv[.gz]).

Consistency checks (any failure -> exit status 1, the run is not used):
  1. at query points that are multiples of W/2, every method's per-query
     values equal the reference per-query logs (the accuracy stage of the same
     run, or a run given with --official; default Q = W/2);
  2. Cumulative / Periodic-Reset per-query values agree across the B
     invocations at every common query point;
  3. bound_violations = 0 in every row of every invocation CSV.

Reported (A6 "Reported"):
  phase_recall.csv   tie-aware recall per phi, scenario, M, method
                     (mean / SD over runs, query counts). Cumulative and
                     Periodic-Reset from the B = 8 invocation (all phases).
  phase_diff.csv     same-run, same-query Block - Periodic per phi:
                     per-run mean difference over the queries at that phi,
                     then mean, SD, min, max, wins/ties/losses over runs.
  phase_effect.csv   primary effect size: phase-averaged difference (each
                     phase a B observes weighted equally, phi = 0 included),
                     next to the phi = 1/2 difference.
  PHASE.md           the tables above in Markdown.
"""
import argparse
import glob
import os
import re
import sys
from fractions import Fraction

import numpy as np
from measurements import read_measurements
import pandas as pd

KEY = ["scenario", "alpha", "repeat", "seed", "window", "total_counters", "workload_params",
       "method", "blocks", "packet_index"]
VALUES = ["aligned", "observed_span", "tie_precision", "tie_recall", "topk_set_valid",
          "membership_certified"]
RUN = ["scenario", "alpha", "repeat", "seed", "total_counters", "window", "workload_params"]
SHORT = {"Cumulative-SpaceSaving": "Cumulative", "Periodic-Reset-SpaceSaving": "Periodic-Reset",
         "Naive-Block-Merge": "Naive", "Bound-Aware-Block-Merge": "Bound-Aware"}
SCEN_ORDER = ["static", "shift", "gradual", "overlap", "switching", "burst", "neartie",
              "repeated", "highcard"]


def read_str(path):
    # Values are compared as written (same binary formatting), not as floats.
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def label(row):
    m = SHORT[row["method"]]
    return m if row["blocks"] == 0 else f"{m} B={row['blocks']}"


def phase_text(p):
    f = Fraction(p).limit_denominator(64)
    return "0" if f == 0 else f"{f.numerator}/{f.denominator}"


def summary(x):
    x = np.asarray(x, dtype=float)
    return dict(n=len(x), mean=x.mean(), sd=x.std(ddof=1) if len(x) > 1 else np.nan,
                min=x.min(), max=x.max(), wins=int((x > 0).sum()), ties=int((x == 0).sum()),
                losses=int((x < 0).sum()))


def md_table(df, cols, floatfmt="{:.2f}"):
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df[cols].iterrows():
        cells = []
        for c in cols:
            v = r[c]
            cells.append(floatfmt.format(v) if isinstance(v, (float, np.floating)) and not pd.isna(v)
                         else ("" if pd.isna(v) else str(v)))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--phase-dir", required=True, help="directory with B<b>_M<m>.csv / .queries.csv[.gz]")
    ap.add_argument("--reference", nargs="+", required=True,
                    help="reference per-query logs (globs allowed), queried every W/2")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    problems, notes = [], []

    # ---- load the invocations ----------------------------------------------
    csvs, logs = [], []
    for path in sorted(glob.glob(os.path.join(a.phase_dir, "B*_M*.csv"))):
        m = re.fullmatch(r"B(\d+)_M(\d+)\.csv", os.path.basename(path))
        if not m:
            continue
        b, mm = int(m.group(1)), int(m.group(2))
        c = read_measurements(path)
        c["invocation_B"] = b
        csvs.append(c)
        qpath = path[:-4] + ".queries.csv"
        qpath = qpath if os.path.exists(qpath) else qpath + ".gz"
        q = read_str(qpath)
        q["invocation_B"] = b
        logs.append(q)
    if not csvs:
        sys.exit(f"no B<b>_M<m>.csv files in {a.phase_dir}")
    runs = pd.concat(csvs, ignore_index=True)
    q = pd.concat(logs, ignore_index=True)
    invocations = sorted(runs.invocation_B.unique())
    W = int(runs.window.iloc[0])
    notes.append(f"invocations B = {invocations}; M = {sorted(runs.total_counters.unique())}; W = {W}; "
                 f"{len(runs)} CSV rows, {len(q)} per-query rows")

    # ---- check 3: bound violations -----------------------------------------
    bv = int(runs.bound_violations.sum())
    notes.append(f"check bound_violations: total = {bv}")
    if bv:
        problems.append(f"bound_violations total = {bv}")

    # ---- check 1: equality with the reference at multiples of W/2 ----------
    ref_files = sorted({f for g in a.reference for f in glob.glob(g)})
    if not ref_files:
        problems.append(f"no reference per-query logs match {a.reference}")
    else:
        ref = pd.concat([read_str(f) for f in ref_files], ignore_index=True)
        ref = ref[ref.window == str(W)]
        q["_pi"] = q.packet_index.astype(np.int64)
        half = q[q._pi % (W // 2) == 0].drop(columns=["_pi"])
        merged = half.merge(ref, on=KEY, how="left", suffixes=("", "_ref"), indicator=True)
        missing = int((merged["_merge"] == "left_only").sum())
        diff = 0
        both = merged["_merge"] == "both"
        for v in VALUES:
            cmp = both
            if v == "membership_certified":
                # Only Bound-Aware certifies the recent-window Top-k. Older
                # binaries wrote Cumulative's cumulative-stream guarantee here
                # (now nan, "not applicable"), so other methods are not compared.
                cmp = both & (merged["method"] == "Bound-Aware-Block-Merge")
            diff += int((cmp & (merged[v] != merged[v + "_ref"])).sum())
        notes.append(f"check vs reference ({len(ref_files)} files): {len(half)} per-query rows at multiples "
                     f"of W/2, {missing} without a reference row, {diff} differing values")
        if missing or diff or len(half) == 0:
            problems.append(f"reference mismatch: {missing} unmatched rows, {diff} differing values")
        # every reference row of the invoked (scenario, M, method, B) must be covered
        cov = ref.merge(half[KEY], on=KEY, how="left", indicator=True)
        wanted = cov[cov.method.isin(half.method.unique()) &
                     cov.total_counters.isin(half.total_counters.unique()) &
                     cov.scenario.isin(half.scenario.unique()) &
                     (cov.blocks.astype(int).isin([0] + invocations))]
        uncovered = int((wanted["_merge"] == "left_only").sum())
        notes.append(f"check coverage: {uncovered} reference rows (same scenarios, M, methods, B) "
                     f"not reproduced")
        if uncovered:
            problems.append(f"{uncovered} reference rows not reproduced")
    q = q.drop(columns=["_pi"], errors="ignore")

    # ---- check 2: Cumulative / Periodic agree across invocations ----------
    base = q[q.blocks == "0"]
    piv = base.pivot_table(index=[k for k in KEY], columns="invocation_B",
                           values="tie_recall", aggfunc="first")
    allv = base.groupby(KEY)[VALUES].nunique()
    common = base.groupby(KEY).invocation_B.nunique()
    shared = common[common > 1].index
    disagree = int((allv.loc[shared] > 1).any(axis=1).sum())
    notes.append(f"check Cumulative/Periodic across invocations: {len(shared)} query points seen by more "
                 f"than one invocation, {disagree} disagree")
    if disagree:
        problems.append(f"Cumulative/Periodic differ across invocations at {disagree} query points")
    if len(invocations) > 1 and len(shared) == 0:
        problems.append("no common query points across invocations")
    del piv

    # ---- numeric frame -----------------------------------------------------
    for c in ["alpha", "tie_recall"]:
        q[c] = q[c].astype(float)
    for c in ["repeat", "window", "total_counters", "blocks", "packet_index"]:
        q[c] = q[c].astype(np.int64)
    q["phi"] = (q.packet_index % W) / W
    q["method_label"] = q.apply(label, axis=1)
    # Baselines: from the largest-B invocation (all phases); block methods from their own.
    top_b = max(invocations)
    q = q[((q.blocks == 0) & (q.invocation_B == top_b)) | (q.blocks == q.invocation_B)]

    # ---- phase_recall ------------------------------------------------------
    per_run = q.groupby(RUN + ["method_label", "phi"]).agg(
        tie_recall=("tie_recall", "mean"), n_queries=("tie_recall", "size")).reset_index()
    rec = per_run.groupby(["scenario", "total_counters", "method_label", "phi"]).agg(
        n_runs=("tie_recall", "size"), queries_per_run=("n_queries", "mean"),
        recall_mean_pct=("tie_recall", lambda s: 100 * s.mean()),
        recall_sd_pct=("tie_recall", lambda s: 100 * s.std(ddof=1) if len(s) > 1 else np.nan)).reset_index()
    rec["phase"] = rec.phi.map(phase_text)
    rec.to_csv(os.path.join(a.out, "phase_recall.csv"), index=False)

    # ---- per-query Block - Periodic, per phase -----------------------------
    per = q[q.blocks == 0]
    per = per[per.method_label == "Periodic-Reset"][RUN + ["packet_index", "tie_recall"]]
    blk = q[q.blocks > 0]
    d = blk.merge(per, on=RUN + ["packet_index"], suffixes=("", "_periodic"), validate="many_to_one")
    if len(d) != len(blk):
        problems.append("some block queries have no Periodic-Reset query at the same point")
    d["diff_pp"] = 100 * (d.tie_recall - d.tie_recall_periodic)
    run_phase = d.groupby(RUN + ["method_label", "blocks", "phi"]).diff_pp.mean().reset_index()
    rows = []
    for (s, m, ml, b, phi), g in run_phase.groupby(["scenario", "total_counters", "method_label", "blocks", "phi"]):
        rows.append(dict(scenario=s, total_counters=m, method_label=ml, blocks=b, phase=phase_text(phi), phi=phi,
                         **{f"diff_{k}" if k not in ("n", "wins", "ties", "losses") else k: v
                            for k, v in summary(g.diff_pp).items()}))
    diff = pd.DataFrame(rows)
    diff.to_csv(os.path.join(a.out, "phase_diff.csv"), index=False)

    # ---- primary effect: phase-averaged difference vs phi = 1/2 ------------
    rows = []
    for (s, m, ml, b), g in run_phase.groupby(["scenario", "total_counters", "method_label", "blocks"]):
        phases = sorted(g.phi.unique())
        expected = [k / b for k in range(b)]
        if not np.allclose(phases, expected):
            problems.append(f"{s} M={m} {ml}: phases {phases} != expected {expected}")
        avg = g.groupby(RUN).diff_pp.mean()                       # equal weight per phase
        half = g[np.isclose(g.phi, 0.5)].set_index(RUN).diff_pp
        sa, sh = summary(avg), summary(half.reindex(avg.index))
        rows.append(dict(scenario=s, total_counters=m, method_label=ml, blocks=b, n_phases=len(phases),
                         n_runs=sa["n"], phase_avg_mean_pp=sa["mean"], phase_avg_sd_pp=sa["sd"],
                         phase_avg_min_pp=sa["min"], phase_avg_max_pp=sa["max"],
                         phase_avg_wins=sa["wins"], phase_avg_ties=sa["ties"], phase_avg_losses=sa["losses"],
                         half_mean_pp=sh["mean"], half_sd_pp=sh["sd"], half_wins=sh["wins"],
                         half_ties=sh["ties"], half_losses=sh["losses"]))
    eff = pd.DataFrame(rows)
    eff.to_csv(os.path.join(a.out, "phase_effect.csv"), index=False)

    # ---- markdown ----------------------------------------------------------
    order = {s: i for i, s in enumerate(SCEN_ORDER)}
    md = ["# A6: recall by query phase", "",
          "Generated by `scripts/query_phase_analysis.py`; definitions in docs/CHALLENGING_WORKLOADS.md (A6).",
          "", "## Consistency checks", ""] + [f"- {n}" for n in notes] + [
          "", f"**Result: {'FAIL' if problems else 'PASS'}**"] + [f"- {p}" for p in problems]
    eff = eff.sort_values(["scenario", "total_counters", "blocks", "method_label"],
                          key=lambda c: c.map(order) if c.name == "scenario" else c)
    eff_md = eff.copy()
    eff_md["phase-avg (pp)"] = eff_md.apply(
        lambda r: f"{r.phase_avg_mean_pp:+.2f} ±{r.phase_avg_sd_pp:.2f} "
                  f"({r.phase_avg_wins}/{r.phase_avg_ties}/{r.phase_avg_losses})", axis=1)
    eff_md["φ=1/2 (pp)"] = eff_md.apply(
        lambda r: f"{r.half_mean_pp:+.2f} ±{r.half_sd_pp:.2f} ({r.half_wins}/{r.half_ties}/{r.half_losses})", axis=1)
    md += ["", "## Primary effect: phase-averaged Block − Periodic-Reset (pp), next to φ = 1/2",
           "", "Mean ±SD over runs (wins/ties/losses).", "",
           md_table(eff_md.rename(columns={"total_counters": "M", "method_label": "method"}),
                    ["scenario", "M", "method", "n_phases", "phase-avg (pp)", "φ=1/2 (pp)"])]
    base_rec = rec[rec.method_label.isin(["Periodic-Reset", "Cumulative"])]
    for ml in ["Periodic-Reset", "Cumulative"]:
        t = base_rec[base_rec.method_label == ml].pivot_table(
            index=["scenario", "total_counters"], columns="phase", values="recall_mean_pct")
        t = t[[phase_text(p) for p in sorted(rec.phi.unique()) if phase_text(p) in t.columns]]
        t = t.reset_index().sort_values(["scenario", "total_counters"],
                                        key=lambda c: c.map(order) if c.name == "scenario" else c)
        md += ["", f"## {ml}: tie-aware recall (%) by phase φ (mean over runs)", "",
               md_table(t.rename(columns={"total_counters": "M"}), ["scenario", "M"] + list(t.columns[2:]))]
    for ml in sorted(rec.method_label.unique()):
        if ml in ("Periodic-Reset", "Cumulative"):
            continue
        t = rec[rec.method_label == ml].pivot_table(index=["scenario", "total_counters"], columns="phase",
                                                    values="recall_mean_pct")
        t = t[[phase_text(p) for p in sorted(rec.phi.unique()) if phase_text(p) in t.columns]]
        t = t.reset_index().sort_values(["scenario", "total_counters"],
                                        key=lambda c: c.map(order) if c.name == "scenario" else c)
        md += ["", f"## {ml}: tie-aware recall (%) by phase φ", "",
               md_table(t.rename(columns={"total_counters": "M"}), ["scenario", "M"] + list(t.columns[2:]))]
    md += ["", "Per-phase differences with SD, min, max and wins/ties/losses: `phase_diff.csv`; "
           "recall SD and query counts: `phase_recall.csv`."]
    with open(os.path.join(a.out, "PHASE.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    with open(os.path.join(a.out, "consistency.txt"), "w") as f:
        f.write("\n".join(notes + [("FAIL: " + "; ".join(problems)) if problems else "PASS"]) + "\n")
    print("\n".join(notes))
    if problems:
        print("FAIL:\n  " + "\n  ".join(problems), file=sys.stderr)
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
