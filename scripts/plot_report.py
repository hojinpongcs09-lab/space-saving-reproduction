#!/usr/bin/env python3
"""Report figures from per-stream values and individual batch query times."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import NullLocator
import numpy as np
import pandas as pd

import analyze_accuracy as accuracy
from analyze_benchmark import load_grid
from measurements import read_measurements, require_unique, valid_seed_grid
from official import collect, verified_run

plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "font.size": 10, "legend.frameon": False})
BLUE, GREEN, RED, GRAY = "#2166ac", "#008264", "#bc4526", "#60697a"
COLORS = [GRAY, RED, BLUE, GREEN]
BLOCKS = ["Periodic", "Block2", "Block4", "Block8"]
BLOCK_COLORS = [RED, "#5194c5", BLUE, "#143e70"]
FAMILIES = ["Cumulative", "Periodic-Reset", "Naive B=2", "Bound-Aware B=2"]
SEEDS = "Mean ± sample SD across 3 seeds per fixed setting"
OUT = Path("outputs")


def save(fig, folder, stem, title, note, columns=4):
    for ax in fig.axes:
        ax.grid(axis="y", color="#e3e8ee", linewidth=.7)
        ax.set_axisbelow(True)
    fig.suptitle(title, fontsize=15, weight="bold", y=.985)
    handles, labels = fig.axes[0].get_legend_handles_labels()
    if handles:
        fig.legend(handles, labels, ncol=columns, loc="lower center", bbox_to_anchor=(.5, .045))
    fig.text(.5, .02, note, ha="center", color="#455468", fontsize=9)
    fig.tight_layout(rect=(0, .16, 1, .93), w_pad=1.5)
    folder.mkdir(exist_ok=True, parents=True)
    fig.savefig(folder / (stem + ".png"), dpi=240, facecolor="white")
    plt.close(fig)


def grouped(ax, data, x, series, metric, names, colors, *, scale=1, sd=True):
    """Offset points horizontally so equal means and short error bars stay visible."""
    ticks = sorted(data[x].unique())
    offsets = np.linspace(-.29, .29, len(names))
    for offset, name, color in zip(offsets, names, colors):
        group = data[data[series] == name].groupby(x)[metric].agg(["mean", "std", "count"]).reindex(ticks)
        if group["mean"].isna().any() or (sd and (group["count"] < 3).any()):
            raise ValueError(f"missing replicates: {name} / {metric}")
        ax.errorbar(np.arange(len(ticks)) + offset, group["mean"] * scale,
                    yerr=group["std"] * scale if sd else None, fmt="o", ms=5,
                    capsize=3, color=color, label=name)
    ax.set_xticks(range(len(ticks)), [str(t).capitalize() for t in ticks])
    ax.margins(x=.09, y=.14)


def zipf(path, folder, sweep=False, smoke=False):
    d = read_measurements(path)
    require_unique(d, ["alpha", "repeat", "algorithm"])
    config_path = Path("results/sensitivity/configuration.json" if sweep else "results/configuration.json")
    spec = json.loads(config_path.read_text())
    if sweep:
        spec = spec["figure6_ss"]
        names = [f"Space-Saving (fixed-{m})" for m in spec["fixed_budgets"]] + ["Space-Saving (alpha-specific)"]
    else:
        names = ["Space-Saving", "CountSketch"]
    repeats = 1 if smoke else spec["repeats"]
    expected = pd.MultiIndex.from_product([spec["alphas"], range(repeats), names])
    if len(expected) != len(d) or len(expected.difference(pd.MultiIndex.from_frame(
            d[["alpha", "repeat", "algorithm"]]))):
        raise ValueError(f"unexpected Zipf grid in {path}")
    if not valid_seed_grid(d, ["alpha"], repeats):
        raise ValueError(f"expected {repeats} distinct seeds per alpha shared across methods: {path}")
    if (d[["events", "alphabet", "topk", "stream_order"]].nunique(dropna=False) != 1).any():
        raise ValueError(f"inconsistent Zipf stream parameters: {path}")
    folder.mkdir(parents=True, exist_ok=True)
    metrics = ["tie_recall", "tie_precision", "topk_set_valid"] if sweep else ["precision", "recall", "runtime_ms"]
    if d[metrics + ["memory_bytes"]].isna().any().any():
        raise ValueError(f"incomplete measurements: {path}")
    stats = d.groupby(["alpha", "algorithm"])[metrics + ["memory_bytes"]].agg(["mean", "std", "count"])
    stats.columns = ["_".join(key) for key in stats.columns]
    stats.to_csv(folder / "summary_by_alpha.csv")
    fields = ["events", "alphabet", "topk", "stream_order", "countsketch_width",
              "countsketch_depth", "countsketch_delta", "ss_budget_mode"]
    config = {field: d[field].unique().tolist() for field in fields}
    config.update(repeats=repeats, alphas=sorted(d.alpha.unique().tolist()),
                  algorithms=names, streams=d[["alpha", "repeat", "seed"]].drop_duplicates().to_dict("records"))
    (folder / "configuration.json").write_text(json.dumps(config, indent=2) + "\n")
    if sweep:
        fig, ax = plt.subplots(figsize=(10, 5.2))
        labels = [f"M={m:,}" for m in spec["fixed_budgets"]] + ["α policy"]
        d["budget"] = d.algorithm.map(dict(zip(names, labels)))
        grouped(ax, d, "alpha", "budget", "tie_recall", labels,
                [*plt.cm.viridis(np.linspace(.08, .84, 6)), RED], scale=100)
        ax.set(xlabel="Zipf α", ylabel="Tie-aware Recall (%)")
        save(fig, folder, "ss_tie_recall", "Space-Saving counter budget sensitivity", SEEDS, 7)
        return
    fig, axes = plt.subplots(2, 2, figsize=(10, 7))
    for ax, metric, unit, scale in zip(axes.flat, metrics + ["memory_bytes"],
                                      ["Precision (%)", "Recall (%)", "Runtime (ms)", "Persistent memory (kB)"],
                                      [100, 100, 1, .001]):
        grouped(ax, d, "alpha", "algorithm", metric, names, [BLUE, RED], scale=scale,
                sd=not smoke and metric != "memory_bytes")
        ax.set(xlabel="Zipf α", ylabel=unit)
    save(fig, folder, "figure6_comparison", f"Zipf Top-{d.topk.iloc[0]}   |   Space-Saving vs. CountSketch",
         "Smoke test · one seed" if smoke else SEEDS + " · memory by accounting (1 kB = 1,000 B)")


def windows(run, folder):
    df = accuracy.load(run)
    if not accuracy.completeness(df, accuracy.read_params(run), folder):
        raise ValueError("incomplete grid")
    d = df[df.experiment.isin(["challenging", "sensitivity"])].copy()
    d["B"] = "B=" + d.blocks.astype(str)
    for alpha, a in d.groupby("alpha"):
        suffix = f"α = {alpha:g}"
        mid = a[(a.total_counters == 1600) & a.scenario.isin(["static", "switching", "burst", "repeated"])]
        fig, axes = plt.subplots(1, 3, sharey=True, figsize=(14, 5))
        for ax, field, title in zip(axes, ["tie_recall", "aligned_tie_recall", "nonaligned_tie_recall"],
                                    ["All queries", "At reset boundaries", "Halfway between resets"]):
            grouped(ax, mid, "scenario", "method_label", field, FAMILIES, COLORS, scale=100)
            ax.set_title(title)
        axes[0].set_ylabel("Tie-aware Recall (%)")
        save(fig, folder, f"windowed_recall_{alpha:g}", f"Window coverage   |   M = 1,600   ·   {suffix}", SEEDS)
        fig, axes = plt.subplots(1, 2, sharey=True, figsize=(11, 5))
        high = a[a.scenario == "highcard"]
        for ax, family, palette in zip(axes, ["Naive", "Bound-Aware"],
                                       [BLOCK_COLORS, [RED, "#49aa97", GREEN, "#005447"]]):
            labels = ["Periodic-Reset"] + [f"{family} B={b}" for b in (2, 4, 8)]
            grouped(ax, high, "total_counters", "method_label", "tie_recall", labels, palette, scale=100)
            ax.set(xlabel="Total counters M", title=family)
            ax.legend(loc="lower right", fontsize=9)
            for entry in ax.containers:
                entry.set_label("_nolegend_")
        axes[0].set_ylabel("Tie-aware Recall (%)")
        save(fig, folder, f"highcard_granularity_{alpha:g}", f"High cardinality   |   {suffix}", SEEDS)
        fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
        b = a[(a.total_counters == 1600) & (a.blocks > 0)]
        idx = ["scenario", "workload_params", "seed", "repeat", "B"]
        pairs = b.pivot(index=idx, columns="method", values="tie_recall").reset_index()
        pairs["diff"] = pairs["Bound-Aware-Block-Merge"] - pairs["Naive-Block-Merge"]
        labels = ["B=2", "B=4", "B=8"]
        grouped(axes[0], pairs, "scenario", "B", "diff", labels, BLOCK_COLORS[1:], scale=100)
        axes[0].axhline(0, color=GRAY, lw=.8)
        axes[0].set_ylabel("Bound-Aware − Naive\nTie-aware Recall (pp)")
        grouped(axes[1], b[b.method.str.startswith("Bound")], "scenario", "B",
                "certification_rate", labels, BLOCK_COLORS[1:], scale=100)
        axes[1].set_ylabel("Membership certified (%)")
        save(fig, folder, f"merge_certification_{alpha:g}", f"Accuracy and certification   |   M = 1,600   ·   {suffix}",
             SEEDS + " · differences paired within each stream")

    trace = collect(run, ["trace/query_logs/5tuple*.gz"])
    trace = trace[trace.total_counters == 1600].copy()
    trace["method_label"] = trace.apply(accuracy.label, axis=1)
    trace["phase"] = trace.aligned.map({1: "Aligned", 0: "Non-aligned"})
    segments = trace.groupby(["workload_params", "method_label", "phase"]).tie_recall.mean().reset_index()
    fig, ax = plt.subplots(figsize=(8, 5))
    grouped(ax, segments, "phase", "method_label", "tie_recall", FAMILIES, COLORS, scale=100)
    ax.set_ylabel("Tie-aware Recall (%)")
    save(fig, folder, "mawi", "MAWI 5-tuple   |   M = 1,600",
         "Mean ± sample SD of five consecutive segment means from one link")


def benchmark(run, folder):
    u, q = load_grid(run / "benchmark/main")
    u = u[(u.timer_mode == "batch") & (u["round"] > 0)]
    q = q[(q["round"] > 0) & q.op.isin(["naive", "bound"])]
    seeds = u.groupby(["total_counters", "alpha", "scenario", "seed", "method"]).ns_per_packet.mean().reset_index()
    for m, subset in seeds.groupby("total_counters"):
        fig, axes = plt.subplots(1, 3, figsize=(14, 5), sharey=True)
        for ax, (alpha, data) in zip(axes, subset.groupby("alpha")):
            grouped(ax, data, "scenario", "method", "ns_per_packet", ["Cumulative"] + BLOCKS, [GRAY] + BLOCK_COLORS)
            ax.set_title(f"Zipf α = {alpha:g}")
            ax.tick_params(axis="x", labelrotation=22)
        axes[0].set_ylabel("Batch update (ns/packet)")
        save(fig, folder, f"update_{m}", f"Update latency   |   M = {m:,}", SEEDS + " · five replays averaged per seed", 5)
        fig, axes = plt.subplots(1, 3, figsize=(12, 4.8), sharey=True)
        for ax, (blocks, data) in zip(axes, q[q.total_counters == m].groupby("blocks")):
            for op, name, color in [("naive", "Naive", BLUE), ("bound", "Bound-Aware", GREEN)]:
                v = np.sort(data.loc[data.op == op, "ns"].to_numpy() / 1000)
                ax.step(v, np.arange(1, len(v)+1)/len(v), where="post", label=name, color=color)
            ax.set(xlabel="Query latency (µs, log scale)", xscale="log", title=f"B = {blocks}")
            ticks = np.geomspace(data.ns.min()/1000, data.ns.max()/1000, 5)
            ax.set_xticks(ticks, [f"{v:,.1f}" for v in ticks])
            ax.xaxis.set_minor_locator(NullLocator())
        axes[0].set_ylabel("Empirical CDF")
        save(fig, folder, f"query_cdf_{m}", f"Query latency   |   M = {m:,}",
             "Pooled query observations · 5 scenarios × 3 α × 3 seeds × 5 replays × 39 query points · warm-up excluded")
    memory = u.groupby(["total_counters", "method"]).persistent_bytes
    if (memory.nunique() != 1).any():
        raise ValueError("persistent memory varies within a configuration")
    data = memory.first().unstack()
    fig, ax = plt.subplots(figsize=(8, 5))
    extra = data[BLOCKS[1:]].sub(data.Periodic, axis=0).div(data.Periodic, axis=0) * 100
    extra.plot.bar(ax=ax, legend=False, color=BLOCK_COLORS[1:], rot=0, width=.7)
    ax.set(xlabel="Total counters M", ylabel="Additional persistent memory (%)")
    data.to_csv(folder / "persistent_bytes.csv")
    save(fig, folder, "memory", "Persistent memory relative to Periodic-Reset",
         "Owned bytes · shared block state for both merges · excludes query scratch space and peak RSS")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["smoke", "figure6", "sensitivity", "official"])
    mode = parser.parse_args().mode
    if mode == "official":
        folder = OUT / "plots"
        zipf(Path("results/figure6_comparison.csv"), folder / "figure6")
        zipf(Path("results/sensitivity/ss_sweep.csv"), folder / "sensitivity", sweep=True)
        with verified_run() as run:
            windows(run, folder)
            benchmark(run, folder)
    else:
        folder = OUT / mode
        name = {"smoke": "figure6.csv", "figure6": "figure6_comparison.csv", "sensitivity": "ss_sweep.csv"}[mode]
        zipf(folder / name, folder, sweep=mode == "sensitivity", smoke=mode == "smoke")
    print(f"Figures written to {folder}")


if __name__ == "__main__":
    main()
