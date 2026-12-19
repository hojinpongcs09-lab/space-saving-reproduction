#!/usr/bin/env python3
"""Accuracy analysis for one native-container run directory.

Reads the raw windowed_experiment CSVs written by
container/inside/pipeline_accuracy.sh (sensitivity/, challenging/, sweeps/),
checks completeness and invariants, and writes:
  runs.csv                     every raw row + derived columns (one row per run x method)
  completeness.txt             expected/actual counts and invariant checks (PASS/FAIL)
  summary_by_config.csv        mean / SD / n over seeds per config (scenario, params, W, alpha, M, method)
  paired_vs_periodic.csv       same-seed differences, block method minus Periodic-Reset (pp)
  paired_vs_cumulative.csv     same-seed differences, block method minus Cumulative (pp)
  paired_bound_vs_naive.csv    same-seed differences, Bound-Aware minus Naive at equal B (pp)
  episode_categories.csv       burst/switching query-level recall by reset-boundary category
  ACCURACY_TABLES.md           generated tables used by the written analysis
  plots/*.png
Seeds are the unit of replication (n = 3 per alpha). Alphas are separate
conditions, never extra samples; pooled-over-alpha numbers are labelled so.
"""
import argparse
import glob
import gzip
import math
import os
from pathlib import Path
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from measurements import read_measurements, CONFIG, RUN, require_unique, valid_seed_grid
import pandas as pd  # noqa: E402


def safe_err(err):
    """Error-bar values for matplotlib: NaN (e.g. a single seed) -> no bar.

    Some matplotlib versions raise StopIteration when every yerr is NaN.
    The statistics tables keep the NaN; only the drawing treats it as 0.
    """
    e = np.asarray(err, dtype=float)
    if e.size == 0 or np.all(np.isnan(e)):
        return None
    return np.nan_to_num(e, nan=0.0)

T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306,
       9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179, 14: 2.145, 17: 2.110, 26: 2.056}
RUN_KEY = RUN
CONFIG_KEY = CONFIG + ["method_label"]
METRICS = ["tie_recall", "aligned_tie_recall", "nonaligned_tie_recall", "tie_precision",
           "topk_set_valid_rate", "recall", "certification_rate", "order_certification_rate",
           "detection_coverage", "avg_detection_delay_packets", "avg_candidates", "memory_bytes",
           "observed_window_fraction", "bound_violations"]
ORDER = ["Cumulative", "Periodic-Reset", "Naive B=2", "Bound-Aware B=2", "Naive B=4",
         "Bound-Aware B=4", "Naive B=8", "Bound-Aware B=8"]
STYLE = {"Cumulative": ("#7f7f7f", "-", "x"), "Periodic-Reset": ("#d62728", "-", "s"),
         "Naive B=2": ("#9ecae1", "--", "o"), "Naive B=4": ("#3182bd", "--", "o"),
         "Naive B=8": ("#08519c", "--", "o"), "Bound-Aware B=2": ("#a1d99b", "-", "^"),
         "Bound-Aware B=4": ("#31a354", "-", "^"), "Bound-Aware B=8": ("#006d2c", "-", "^")}


def t95(n):
    if n < 2:
        return float("nan")
    df = n - 1
    keys = sorted(T95)
    for k in keys:
        if df <= k:
            return T95[k]
    return 1.96


def label(row):
    m = row["method"]
    if m == "Cumulative-SpaceSaving":
        return "Cumulative"
    if m == "Periodic-Reset-SpaceSaving":
        return "Periodic-Reset"
    if m not in ("Naive-Block-Merge", "Bound-Aware-Block-Merge"):
        raise ValueError(f"unknown method: {m}")
    if m == "Naive-Block-Merge":
        return f"Naive B={int(row['blocks'])}"
    return f"Bound-Aware B={int(row['blocks'])}"


def read_params(run_dir):
    p = {}
    path = Path(run_dir) / "accuracy_parameters.txt"
    if path.exists():
        for line in path.read_text().splitlines():
            if line.startswith("sweep_counters="):
                counters, windows = line.split(" windows_for_window_sweep=")
                p["sweep_ms"] = counters.partition("=")[2].split()
                p["windows"] = windows.split()
                continue
            if line.startswith("window_sweep "):
                continue
            if line.startswith("counters="):
                p["counters"] = line.partition("=")[2].split()
                continue
            for tok in line.split():
                if "=" in tok:
                    k, v = tok.split("=", 1)
                    p[k] = v
    return p


def load(run_dir):
    frames = []
    for path in sorted(glob.glob(os.path.join(run_dir, "sensitivity", "window_M*.csv"))):
        frames.append(read_measurements(path).assign(experiment="sensitivity", source=os.path.relpath(path, run_dir)))
    for path in sorted(glob.glob(os.path.join(run_dir, "challenging", "challenging_M*.csv"))):
        frames.append(read_measurements(path).assign(experiment="challenging", source=os.path.relpath(path, run_dir)))
    for path in sorted(glob.glob(os.path.join(run_dir, "sweeps", "*", "*.csv"))):
        if ".queries" in path or ".episodes" in path:
            continue
        name = os.path.basename(os.path.dirname(path))
        frames.append(read_measurements(path).assign(experiment=f"sweep:{name}", source=os.path.relpath(path, run_dir)))
    if not frames:
        sys.exit("no accuracy CSVs found")
    df = pd.concat(frames, ignore_index=True)
    df["workload_params"] = df["workload_params"].fillna("legacy")
    df["method_label"] = df.apply(label, axis=1)
    require_unique(df, CONFIG + ["repeat", "method_label"])
    if (df.query_count <= 0).any() or not df.tie_recall.between(0, 1).all():
        raise ValueError("invalid query count or recall")
    qc, ac = df["query_count"], df["aligned_query_count"]
    with np.errstate(invalid="ignore", divide="ignore"):
        df["nonaligned_tie_recall"] = np.where(
            qc > ac, (df["tie_recall"] * qc - df["aligned_tie_recall"].fillna(0) * ac) / (qc - ac), np.nan)
    return df


def completeness(df, params, out):
    lines, ok = [], True

    def check(name, cond, detail=""):
        nonlocal ok
        ok &= bool(cond)
        lines.append(f"{'PASS' if cond else 'FAIL'} {name} {detail}")

    n_alpha = len(params.get("alphas", "1,1.5,2").split(","))
    seeds = int(params.get("repeats(seeds)", 3))
    budgets = set(map(int, params["counters"]))
    alphas = set(map(float, params["alphas"].split(",")))
    for exp, scenarios in (("sensitivity", {"static", "shift", "gradual", "overlap"}),
                           ("challenging", {"switching", "burst", "neartie", "highcard", "repeated"})):
        sub = df[df.experiment == exp]
        expected = len(budgets) * len(scenarios) * n_alpha * seeds * len(ORDER)
        check(f"{exp} rows", len(sub) == expected, f"actual={len(sub)} expected={expected}")
        check(f"{exp} grid", set(sub.total_counters) == budgets and set(sub.scenario) == scenarios
              and all((sub[c] == int(params[c])).all() for c in
                      ("events", "alphabet", "window", "query_interval", "topk"))
              and not sub.duplicated(["scenario", "alpha", "total_counters", "repeat", "method_label"]).any())
    check("alpha and repeat grid", set(df.alpha) == alphas and set(df.repeat) == set(range(seeds))
          and (df.groupby(CONFIG_KEY).size() == seeds).all()
          and (df.groupby([c for c in CONFIG_KEY if c != "alpha"]).alpha.nunique() == n_alpha).all())
    # The generator also reuses the input across counter budgets.
    stream_settings = [c for c in CONFIG if c != "total_counters"]
    check("distinct seeds per setting shared across methods and budgets",
          valid_seed_grid(df, stream_settings, seeds), f"expected={seeds}")
    sweep_sizes = {"switch_period": 5, "highcard_share": 3, "burst_shape": 12,
                   "window": 2 * len(params["windows"])}
    if (df.experiment == "sweep:shift_interval").any():
        sweep_sizes["shift_interval"] = 6
    for name, size in sweep_sizes.items():
        sweep = df[df.experiment == f"sweep:{name}"]
        counts = sweep.groupby("total_counters").size()
        check(f"{name} grid", set(counts.index) == set(map(int, params["sweep_ms"]))
              and (counts == size * n_alpha * seeds * len(ORDER)).all())
    check("method labels", set(df.method_label) == set(ORDER))
    per_run = df.groupby(RUN_KEY).method_label.nunique()
    check("8 method configs per run", (per_run == 8).all(), f"runs={len(per_run)}")
    check("zero bound violations (all experiments)", (df.bound_violations == 0).all(),
          f"total={int(df.bound_violations.sum())}")
    blocks = df[df.blocks > 0]
    check("block methods: every query covers the full W", (blocks.full_window_query_rate == 1).all())
    check("block methods: per-block counters x B = M",
          ((blocks.per_block_counters * blocks.blocks) == blocks.total_counters).all())
    per = df[df.method_label == "Periodic-Reset"]
    check("periodic: aligned queries are full-window, others partial",
          ((per.full_window_query_rate * per.query_count).round() == per.aligned_query_count).all())
    qn = df.groupby(RUN_KEY).query_count.nunique()
    check("same query positions for all methods", (qn == 1).all())
    cert = df[df.method_label.str.startswith("Bound")]
    check("certification fields present only for Bound-Aware",
          cert.certification_rate.notna().all() and
          df[~df.method_label.str.startswith("Bound")].certification_rate.isna().all())
    text = "\n".join(lines) + "\n"
    (Path(out) / "completeness.txt").write_text(text)
    print(text)
    return ok


def summarize(df):
    g = df.groupby(CONFIG_KEY, dropna=False)
    rows = []
    for key, sub in g:
        r = dict(zip(CONFIG_KEY, key))
        r["n_seeds"] = len(sub)
        for m in METRICS:
            v = sub[m].astype(float)
            r[f"{m}_mean"] = v.mean()
            r[f"{m}_sd"] = v.std(ddof=1) if v.notna().sum() > 1 else float("nan")
        rows.append(r)
    return pd.DataFrame(rows)


def paired(df, a_filter, b_label_fn, name):
    """Differences a - b for each run key; a rows chosen by a_filter, b by label."""
    metrics = ["tie_recall", "aligned_tie_recall", "nonaligned_tie_recall", "topk_set_valid_rate"]
    a = df[df.method_label.apply(a_filter)].copy()
    a["b_label"] = a.method_label.apply(b_label_fn)
    b = df[RUN_KEY + ["method_label"] + metrics].rename(
        columns={"method_label": "b_label", **{m: f"{m}_b" for m in metrics}})
    j = a.merge(b, on=RUN_KEY + ["b_label"], how="left", validate="many_to_one")
    if j.tie_recall_b.isna().any():
        raise ValueError("unpaired method or different stream")
    for m in metrics:
        j[f"d_{m}_pp"] = (j[m] - j[f"{m}_b"]) * 100.0
    rows = []
    keys = CONFIG_KEY + ["b_label"]
    for key, sub in j.groupby(keys, dropna=False):
        r = dict(zip(keys, key))
        r["comparison"] = name
        r["n_pairs"] = len(sub)
        for m in metrics:
            d = sub[f"d_{m}_pp"].dropna()
            n = len(d)
            r[f"d_{m}_mean_pp"] = d.mean() if n else float("nan")
            r[f"d_{m}_sd_pp"] = d.std(ddof=1) if n > 1 else float("nan")
            r[f"d_{m}_ci95_half_pp"] = t95(n) * d.std(ddof=1) / math.sqrt(n) if n > 1 else float("nan")
            r[f"d_{m}_min_pp"] = d.min() if n else float("nan")
            r[f"d_{m}_max_pp"] = d.max() if n else float("nan")
            r[f"d_{m}_n_pos"] = int((d > 1e-9).sum())
            r[f"d_{m}_n_neg"] = int((d < -1e-9).sum())
        rows.append(r)
    return j, pd.DataFrame(rows)


def pooled_over_alpha(pairs, metric):
    """Scenario x M mean of same-seed differences pooled over alpha (labelled as pooled)."""
    keys = ["experiment", "scenario", "workload_params", "window", "total_counters", "method_label"]
    d = pairs.groupby(keys)[f"d_{metric}_pp"].agg(["mean", "std", "count", "min", "max"]).reset_index()
    return d


def episode_categories(run_dir):
    """Query-level recall for burst/switching split by whether an injected
    episode overlapping the recent window started before the Periodic-Reset
    coverage start (the part Periodic cannot see at that query)."""
    rows = []
    q_paths = sorted(glob.glob(os.path.join(run_dir, "challenging", "queries_M*.csv*")) +
                     glob.glob(os.path.join(run_dir, "sweeps", "*", "*.queries.csv*")))
    for qp in q_paths:
        ep = qp.replace("queries_M", "episodes_M").replace(".queries.csv", ".episodes.csv")
        ep = re.sub(r"\.gz$", "", ep)
        if not os.path.exists(ep) and "shift_interval" in qp:
            continue
        q = read_measurements(qp)
        q = q[q.scenario.isin(["burst", "switching"])]
        if q.empty:
            continue
        e = read_measurements(ep)
        e = e[e.scenario.isin(["burst", "switching"])]
        if q.empty or e.empty:
            continue
        exp = "challenging" if "/challenging/" in qp else "sweep:" + os.path.basename(os.path.dirname(qp))
        keys = ["scenario", "alpha", "repeat", "window", "total_counters", "workload_params", "seed"]
        ep_groups = {k: g for k, g in e.groupby(keys)}
        for key, qs in q.groupby(keys):
            es = ep_groups.get(key)
            if es is None:
                raise ValueError(f"missing episodes for {key}")
            starts = es["start"].to_numpy()
            ends = es["end"].to_numpy()
            W = int(key[3])
            # Categorize each query point once (identical for all methods).
            cats = {}
            for t in qs.packet_index.unique():
                rem = t % W
                cov_start = t - (rem if rem else W)          # Periodic covers (cov_start, t]
                win_start = t - W                             # exact window (t-W, t]
                # episodes are 0-based [start, end); packet p (1-based) = index p-1.
                # Periodic-Reset misses exactly the packets in [win_start, cov_start),
                # which is empty at aligned queries (cov_start == win_start).
                # Fixed 2026-12-07: the earlier rule (overlap with the window AND
                # start < cov_start) also flagged aligned queries whose episode
                # merely began before the window. Same rule as
                # scripts/episode_categories.awk.
                if rem == 0:
                    cats[t] = "aligned"
                elif ((ends > win_start) & (starts < cov_start)).any():
                    cats[t] = "nonaligned_hotflow_before_reset"
                else:
                    cats[t] = "nonaligned_no_hotflow_before_reset"
            qs = qs.assign(category=qs.packet_index.map(cats))
            qs = qs.assign(method_label=qs.apply(label, axis=1))
            for (cat, ml), sub in qs.groupby(["category", "method_label"]):
                rows.append(dict(experiment=exp, scenario=key[0], alpha=key[1], repeat=key[2], seed=key[6], window=W,
                                 total_counters=key[4], workload_params=key[5], category=cat,
                                 method_label=ml, n_queries=len(sub),
                                 tie_recall=sub.tie_recall.mean()))
    if not rows:
        return pd.DataFrame()
    per_seed = pd.DataFrame(rows)
    keys = ["experiment", "scenario", "workload_params", "window", "total_counters", "category", "method_label"]
    agg = per_seed.groupby(keys).agg(n_seed_alpha=("tie_recall", "size"), n_queries=("n_queries", "sum"),
                                     tie_recall_mean=("tie_recall", "mean"),
                                     tie_recall_sd=("tie_recall", "std")).reset_index()
    return agg


def plot_recall_vs_m(summary, exp, scenarios, out, metric="tie_recall"):
    sub = summary[summary.experiment == exp]
    for alpha in sorted(sub.alpha.unique()):
        fig, axes = plt.subplots(1, len(scenarios), figsize=(4.2 * len(scenarios), 3.8), sharey=True)
        axes = np.atleast_1d(axes)
        for ax, sc in zip(axes, scenarios):
            s = sub[(sub.scenario == sc) & (sub.alpha == alpha)]
            for ml in ORDER:
                c = s[s.method_label == ml].sort_values("total_counters")
                if c.empty:
                    continue
                color, ls, mk = STYLE[ml]
                ax.errorbar(c.total_counters, c[f"{metric}_mean"] * 100, yerr=safe_err(c[f"{metric}_sd"] * 100),
                            color=color, ls=ls, marker=mk, ms=4, capsize=2, lw=1.2, label=ml)
            ax.set_xscale("log")
            ax.set_title(f"{sc}")
            ax.set_xlabel("total counters M (log)")
            ax.grid(alpha=0.3)
        axes[0].set_ylabel(f"{metric.replace('_', ' ')} (%)")
        axes[-1].legend(fontsize=7, loc="lower right")
        fig.suptitle(f"{exp}: {metric} vs M, alpha={alpha} (mean ± SD over seeds)")
        fig.tight_layout()
        fig.savefig(os.path.join(out, f"{exp}_{metric}_alpha{alpha}.png"), dpi=130)
        plt.close(fig)


def plot_diff(pairs_pooled, exp, scenarios, out, title, fname, labels):
    sub = pairs_pooled[pairs_pooled.experiment == exp]
    fig, axes = plt.subplots(1, len(scenarios), figsize=(4.2 * len(scenarios), 3.6), sharey=True)
    axes = np.atleast_1d(axes)
    for ax, sc in zip(axes, scenarios):
        s = sub[sub.scenario == sc]
        for ml in labels:
            c = s[s.method_label == ml].sort_values("total_counters")
            if c.empty:
                continue
            color, ls, mk = STYLE[ml]
            ax.errorbar(c.total_counters, c["mean"], yerr=safe_err(c["std"]), color=color, ls=ls, marker=mk,
                        ms=4, capsize=2, lw=1.2, label=ml)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_xscale("log")
        ax.set_title(sc)
        ax.set_xlabel("total counters M (log)")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("difference (percentage points)")
    axes[-1].legend(fontsize=7)
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(os.path.join(out, fname), dpi=130)
    plt.close(fig)


def factor_value(row):
    exp = row["experiment"]
    p = dict(kv.split("=") for kv in str(row["workload_params"]).split(";") if "=" in kv)
    if exp == "sweep:window":
        return float(row["window"])
    if exp == "sweep:switch_period":
        return float(p.get("period_w", "nan"))
    if exp == "sweep:highcard_share":
        return float(p.get("unique_share", "nan"))
    if exp == "sweep:burst_shape":
        return float(p.get("length_w", "nan"))
    return float("nan")


def plot_sweeps(summary, out):
    labels = ["Cumulative", "Periodic-Reset", "Naive B=4", "Bound-Aware B=4", "Naive B=8", "Bound-Aware B=8"]
    for exp in sorted(e for e in summary.experiment.unique() if e.startswith("sweep:")):
        s = summary[summary.experiment == exp].copy()
        s["factor"] = s.apply(factor_value, axis=1)
        groups = [("all", s)]
        if exp == "sweep:burst_shape":
            s["share"] = s.workload_params.str.extract(r"share=([0-9.]+)")[0].astype(float)
            groups = [(f"share={v}", s[s.share == v]) for v in sorted(s.share.unique())]
        if exp == "sweep:window":
            groups = [(sc, s[s.scenario == sc]) for sc in sorted(s.scenario.unique())]
        for gname, g in groups:
            ms = sorted(g.total_counters.unique())
            alphas = sorted(g.alpha.unique())
            fig, axes = plt.subplots(len(ms), len(alphas), figsize=(4 * len(alphas), 3.2 * len(ms)),
                                     sharex=True, sharey=True, squeeze=False)
            for i, m in enumerate(ms):
                for j, a in enumerate(alphas):
                    ax = axes[i][j]
                    c0 = g[(g.total_counters == m) & (g.alpha == a)]
                    for ml in labels:
                        c = c0[c0.method_label == ml].sort_values("factor")
                        if c.empty:
                            continue
                        color, ls, mk = STYLE[ml]
                        ax.errorbar(c.factor, c.tie_recall_mean * 100, yerr=safe_err(c.tie_recall_sd * 100), color=color,
                                    ls=ls, marker=mk, ms=4, capsize=2, lw=1.2, label=ml)
                    ax.set_title(f"M={m}, alpha={a}", fontsize=9)
                    ax.grid(alpha=0.3)
                    if exp == "sweep:window":
                        ax.set_xscale("log")
            axes[0][-1].legend(fontsize=6)
            for ax in axes[-1]:
                ax.set_xlabel({"sweep:window": "window W", "sweep:switch_period": "switch period / W",
                               "sweep:highcard_share": "unique-ID share",
                               "sweep:burst_shape": "burst length / W"}.get(exp, "factor"))
            for row in axes:
                row[0].set_ylabel("tie-aware recall (%)")
            fig.suptitle(f"{exp} ({gname}); mean ± SD over seeds")
            fig.tight_layout()
            safe = re.sub(r"[^A-Za-z0-9_.=-]", "_", f"{exp}_{gname}")
            fig.savefig(os.path.join(out, f"{safe}.png"), dpi=120)
            plt.close(fig)


def plot_certification(summary, exp, scenarios, out):
    sub = summary[(summary.experiment == exp) & summary.method_label.str.startswith("Bound")]
    fig, axes = plt.subplots(1, len(scenarios), figsize=(4.2 * len(scenarios), 3.6), sharey=True)
    axes = np.atleast_1d(axes)
    for ax, sc in zip(axes, scenarios):
        s = sub[sub.scenario == sc]
        for (ml, alpha), c in s.groupby(["method_label", "alpha"]):
            c = c.sort_values("total_counters")
            color, _, mk = STYLE[ml]
            ls = {1.0: ":", 1.5: "--", 2.0: "-"}.get(alpha, "-")
            ax.plot(c.total_counters, c.certification_rate_mean * 100, color=color, ls=ls, marker=mk, ms=3,
                    lw=1, label=f"{ml}, a={alpha}")
        ax.set_xscale("log")
        ax.set_title(sc)
        ax.set_xlabel("total counters M (log)")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("membership certification rate (%)")
    axes[-1].legend(fontsize=5, ncol=2)
    fig.suptitle(f"{exp}: Bound-Aware Top-k membership certification (mean over seeds)")
    fig.tight_layout()
    fig.savefig(os.path.join(out, f"{exp}_certification.png"), dpi=130)
    plt.close(fig)


def md_table(df, cols, fmt=None):
    fmt = fmt or {}
    head = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    body = ""
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if c in fmt and isinstance(v, (float, np.floating)) and not pd.isna(v):
                cells.append(fmt[c].format(v))
            else:
                cells.append(str(v))
        body += "| " + " | ".join(cells) + " |\n"
    return head + body


def report(df, summary, pv, bn, out, ok):
    md = ["# Generated accuracy tables\n",
          "Auto-generated by scripts/analyze_accuracy.py. Seeds are the replication unit (n=3 per alpha); "
          "pooled-over-alpha values average 9 same-seed pairs from 3 different alphas and are NOT 9 "
          "independent samples. Differences are in percentage points (pp).\n",
          f"Completeness/invariants: {'ALL PASS' if ok else 'SEE FAILURES in completeness.txt'}\n"]
    for exp in ["sensitivity", "challenging"]:
        s = summary[summary.experiment == exp]
        if s.empty:
            continue
        md.append(f"\n## {exp}: tie-aware recall (%), mean over alphas and seeds\n")
        piv = (s.groupby(["scenario", "total_counters", "method_label"]).tie_recall_mean.mean() * 100).unstack()
        piv = piv[[c for c in ORDER if c in piv.columns]].reset_index()
        md.append(md_table(piv, list(piv.columns), {c: "{:.2f}" for c in ORDER}))
        md.append(f"\n## {exp}: Periodic-Reset recall split by query phase (%), mean over alphas and seeds\n")
        p = s[s.method_label == "Periodic-Reset"].groupby(["scenario", "total_counters"])[
            ["tie_recall_mean", "aligned_tie_recall_mean", "nonaligned_tie_recall_mean",
             "observed_window_fraction_mean"]].mean().reset_index()
        for c in ["tie_recall_mean", "aligned_tie_recall_mean", "nonaligned_tie_recall_mean",
                  "observed_window_fraction_mean"]:
            p[c] = p[c] * 100
        md.append(md_table(p, list(p.columns), {c: "{:.2f}" for c in p.columns}))
        for name, pairs, labels in (("block minus Periodic-Reset", pv,
                                     ["Naive B=4", "Bound-Aware B=4", "Naive B=8", "Bound-Aware B=8"]),
                                    ("Bound-Aware minus Naive (same B)", bn,
                                     ["Bound-Aware B=2", "Bound-Aware B=4", "Bound-Aware B=8"])):
            md.append(f"\n## {exp}: same-seed difference, {name}, all-query tie recall (pp)\n")
            md.append("Cells: mean over 9 pairs (3 alphas x 3 seeds) [min, max].\n\n")
            q = pairs[pairs.experiment == exp]
            q = q[q.method_label.isin(labels)]
            g = q.groupby(["scenario", "total_counters", "method_label"]).d_tie_recall_pp.agg(
                ["mean", "min", "max"]).reset_index()
            g["cell"] = g.apply(lambda r: f"{r['mean']:+.2f} [{r['min']:+.2f}, {r['max']:+.2f}]", axis=1)
            piv = g.pivot_table(index=["scenario", "total_counters"], columns="method_label", values="cell",
                                aggfunc="first").reset_index()
            md.append(md_table(piv, list(piv.columns)))
        b = s[s.method_label.str.startswith("Bound")].groupby(["scenario", "total_counters", "method_label"])\
            .certification_rate_mean.mean().mul(100).unstack().reset_index()
        md.append(f"\n## {exp}: Bound-Aware membership certification rate (%), mean over alphas and seeds\n")
        md.append(md_table(b, list(b.columns), {c: "{:.1f}" for c in b.columns if c.startswith("Bound")}))
    (Path(out) / "ACCURACY_TABLES.md").write_text("\n".join(md))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--mode", default="full")
    a = ap.parse_args()
    os.makedirs(os.path.join(a.out, "plots"), exist_ok=True)
    params = read_params(a.run_dir)
    df = load(a.run_dir)
    df.to_csv(os.path.join(a.out, "runs.csv"), index=False)
    ok = completeness(df, params, a.out)
    if not ok:
        sys.exit("incomplete accuracy grid")
    summary = summarize(df)
    summary.to_csv(os.path.join(a.out, "summary_by_config.csv"), index=False)

    blocks = lambda ml: ml.startswith("Naive") or ml.startswith("Bound")  # noqa: E731
    pv_raw, pv = paired(df, blocks, lambda ml: "Periodic-Reset", "block - periodic")
    pv.to_csv(os.path.join(a.out, "paired_vs_periodic.csv"), index=False)
    pc_raw, pc = paired(df, blocks, lambda ml: "Cumulative", "block - cumulative")
    pc.to_csv(os.path.join(a.out, "paired_vs_cumulative.csv"), index=False)
    bn_raw, bn = paired(df, lambda ml: ml.startswith("Bound"), lambda ml: ml.replace("Bound-Aware", "Naive"),
                        "bound - naive")
    bn.to_csv(os.path.join(a.out, "paired_bound_vs_naive.csv"), index=False)

    ep = episode_categories(a.run_dir)
    if not ep.empty:
        ep.to_csv(os.path.join(a.out, "episode_categories.csv"), index=False)

    plots = os.path.join(a.out, "plots")
    legacy = ["static", "shift", "gradual", "overlap"]
    new = ["switching", "burst", "neartie", "repeated", "highcard"]
    for exp, scs in (("sensitivity", legacy), ("challenging", new)):
        if (summary.experiment == exp).any():
            plot_recall_vs_m(summary, exp, scs, plots, "tie_recall")
            plot_recall_vs_m(summary, exp, scs, plots, "aligned_tie_recall")
            plot_diff(pooled_over_alpha(pv_raw, "tie_recall"), exp, scs, plots,
                      f"{exp}: same-seed difference vs Periodic-Reset, all-query tie recall "
                      "(mean ± SD of 9 pairs pooled over alphas)", f"{exp}_diff_vs_periodic.png",
                      ["Naive B=2", "Naive B=4", "Naive B=8", "Bound-Aware B=2", "Bound-Aware B=4",
                       "Bound-Aware B=8"])
            plot_diff(pooled_over_alpha(bn_raw, "tie_recall"), exp, scs, plots,
                      f"{exp}: same-seed difference Bound-Aware minus Naive (same B), tie recall "
                      "(mean ± SD of 9 pairs pooled over alphas)", f"{exp}_bound_minus_naive.png",
                      ["Bound-Aware B=2", "Bound-Aware B=4", "Bound-Aware B=8"])
            plot_certification(summary, exp, scs, plots)
    plot_sweeps(summary, plots)
    report(df, summary, pv_raw, bn_raw, a.out, ok)
    with gzip.open(os.path.join(a.out, "paired_rows_vs_periodic.csv.gz"), "wt") as f:
        pv_raw.to_csv(f, index=False)
    print("accuracy analysis written to", a.out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
