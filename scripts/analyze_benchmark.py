#!/usr/bin/env python3
"""Benchmark analysis for one native-container run directory.

Inputs (written by container/inside/pipeline_benchmark.sh):
  benchmark/main/update_raw.csv, query_raw.csv   batch_benchmark raw measurements
  benchmark/memory/*/update_raw.csv              one process per method/M (peak RSS)
  benchmark/instrumented/round_*.csv             original interleaved per-packet timing
Variability is reported at two levels and never pooled into one n:
  repeat (round) variability: SD / CV across timing rounds of the SAME stream;
  seed variability: SD across the per-seed round means (n = seeds).
Round 0 is the discarded warm-up and is excluded everywhere.
"""
import argparse
import glob
import os
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from measurements import read_measurements, require_unique, valid_seed_grid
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

METHOD_ORDER = ["Cumulative", "Periodic", "Block2", "Block4", "Block8"]
COLORS = {"Cumulative": "#7f7f7f", "Periodic": "#d62728", "Block2": "#9ecae1", "Block4": "#3182bd",
          "Block8": "#08519c"}


def q(x, p):
    return float(np.percentile(x, p)) if len(x) else float("nan")


def validate_grid(updates, queries, params_path):
    """Check the declared design, including streams absent from both CSVs."""
    with open(params_path) as f:
        p = dict(line.strip().split("=", 1) for line in f if "=" in line)
    u = updates[updates["round"] > 0]
    qd = queries[queries["round"] > 0]
    modes = {"batch", "per-packet"} if p["timer"] == "both" else {p["timer"]}
    grid = {
        "scenario": set(p["scenarios"].split(",")),
        "alpha": set(map(float, p["alphas"].split())),
        "repeat": set(range(int(p["repeats"]))),
        "total_counters": set(map(int, p["counters"].split())),
        "method": set(p["methods"].split()),
        "round": set(range(1, int(p["rounds"]) + 1)),
        "timer_mode": modes,
    }
    require_unique(u, list(grid))
    if len(u) != np.prod([len(v) for v in grid.values()]) or any(
            set(u[k]) != values for k, values in grid.items()):
        raise ValueError("incomplete benchmark update grid")
    if not valid_seed_grid(u, ["scenario", "alpha"], len(grid["repeat"])):
        raise ValueError("benchmark repeats require distinct seeds shared across methods and replays")
    keys = [k for k in grid if k != "timer_mode"] + ["seed", "blocks"]
    require_unique(qd, keys + ["query_index", "op"])
    expected = u[u.timer_mode == "batch"][keys].copy()
    expected["op"] = [["naive", "merge_rank", "bound"] if b else ["topk"] for b in expected.blocks]
    expected = expected.explode("op")
    counts = qd.groupby(keys + ["op"]).size().reset_index(name="count")
    paired = expected.merge(counts, on=keys + ["op"], how="outer", indicator=True, validate="one_to_one")
    n = int(p["query_points"])
    interval = int(p["query_interval"])
    first = (int(p["window"]) + interval - 1) // interval * interval
    if not ((paired._merge == "both").all() and (paired["count"] == n).all()
            and qd.query_index.between(0, n - 1).all()
            and (qd.packet_index == first + interval * qd.query_index).all()):
        raise ValueError("incomplete or unpaired benchmark queries")


def update_tables(u, out):
    u = u[u["round"] >= 1]
    cfg = ["scenario", "alpha", "repeat", "seed", "total_counters", "method", "blocks", "timer_mode"]
    per_seed = u.groupby(cfg).agg(n_rounds=("ns_per_packet", "size"), ns_mean=("ns_per_packet", "mean"),
                                  ns_sd_round=("ns_per_packet", "std"), mpps_mean=("mpps", "mean"),
                                  update_ms_total_mean=("update_ns_total", lambda v: v.mean() / 1e6)).reset_index()
    per_seed["cv_round"] = per_seed.ns_sd_round / per_seed.ns_mean
    per_seed.to_csv(os.path.join(out, "update_per_seed.csv"), index=False)
    cfg2 = ["scenario", "alpha", "total_counters", "method", "blocks", "timer_mode"]
    summ = per_seed.groupby(cfg2).agg(n_seeds=("ns_mean", "size"), ns_per_packet_mean=("ns_mean", "mean"),
                                      ns_per_packet_sd_seed=("ns_mean", "std"),
                                      mpps_mean=("mpps_mean", "mean"),
                                      median_cv_round=("cv_round", "median"),
                                      max_cv_round=("cv_round", "max")).reset_index()
    summ.to_csv(os.path.join(out, "update_summary.csv"), index=False)
    overall = summ.groupby(["total_counters", "method", "timer_mode"]).agg(
        n_conditions=("ns_per_packet_mean", "size"), ns_per_packet_mean=("ns_per_packet_mean", "mean"),
        ns_per_packet_min=("ns_per_packet_mean", "min"), ns_per_packet_max=("ns_per_packet_mean", "max"),
        median_cv_round=("median_cv_round", "median")).reset_index()
    overall.to_csv(os.path.join(out, "update_overall_pooled.csv"), index=False)

    # Timer overhead: per-packet clock minus batch, same stream/method/round.
    key = ["scenario", "alpha", "repeat", "seed", "total_counters", "method", "round"]
    piv = u.pivot_table(index=key, columns="timer_mode", values="ns_per_packet").reset_index()
    if {"batch", "per-packet"} <= set(piv.columns):
        piv["overhead_ns"] = piv["per-packet"] - piv["batch"]
        piv["ratio"] = piv["per-packet"] / piv["batch"]
        tov = piv.groupby(["total_counters", "method"]).agg(n=("overhead_ns", "size"),
                                                            overhead_ns_median=("overhead_ns", "median"),
                                                            ratio_median=("ratio", "median")).reset_index()
        tov.to_csv(os.path.join(out, "timer_overhead.csv"), index=False)
    else:
        tov = pd.DataFrame()

    # Execution-order effect: residual vs the config mean, by position in round.
    u = u.copy()
    u["resid_pct"] = u.groupby(cfg)["ns_per_packet"].transform(lambda v: (v / v.mean() - 1) * 100)
    order = u.groupby(["timer_mode", "order_position"]).resid_pct.agg(["size", "mean", "median"]).reset_index()
    order.to_csv(os.path.join(out, "order_position_effect.csv"), index=False)

    # Integrity: identical checksums across rounds (batch replays with queries).
    b = u[u.timer_mode == "batch"]
    chk = b.groupby(cfg).checksum.nunique()
    cpu = sorted(set(u.cpu_start) | set(u.cpu_end))
    return per_seed, summ, overall, tov, order, bool((chk == 1).all()), cpu, per_packet_check(u)


def per_packet_check(u):
    """Pairs every batch replay with the per-packet replay of the same stream,
    method and round (warm-up excluded) and compares checksums.

    Both modes run the same queries, so the checksums must be equal: a
    missing partner (either side) or any mismatch is a failure. Runs made
    with an earlier batch_benchmark ran no queries in per-packet mode; there the
    replay checksum is 0 * 31 + processed() = the packet count. Such a run is
    recognised when EVERY per-packet checksum equals its `packets` value and no
    batch checksum does (batch replays always query); it is reported for
    information only. Checksums are compared as exact strings (uint64).
    """
    key = ["scenario", "alpha", "repeat", "seed", "total_counters", "method", "round"]
    pp = u[u.timer_mode == "per-packet"]
    if pp.empty:
        return {"status": "none"}
    b = u[u.timer_mode == "batch"]
    legacy = bool((pp.checksum == pp.packets.astype(str)).all() and
                  not (b.checksum == b.packets.astype(str)).any())
    m = b[key + ["checksum"]].merge(pp[key + ["checksum"]], on=key, how="outer",
                                    suffixes=("_b", "_p"), indicator=True, validate="one_to_one")
    both = m[m._merge == "both"]
    r = {"status": "legacy" if legacy else "checked", "pairs": len(both),
         "match": int((both.checksum_b == both.checksum_p).sum()),
         "missing_per_packet": int((m._merge == "left_only").sum()),
         "missing_batch": int((m._merge == "right_only").sum())}
    r["mismatch"] = r["pairs"] - r["match"]
    r["ok"] = legacy or (r["mismatch"] == 0 and r["missing_per_packet"] == 0 and r["missing_batch"] == 0)
    return r


def update_paired(per_seed, out):
    """Same-stream paired update cost, batch timer: for every (scenario, alpha,
    seed, M) the ratio X / reference - 1 (%), then mean, min and max over the
    pairs of each M. Pairs: every method vs Cumulative, and each Block vs
    Periodic-Reset. Written to update_paired.csv."""
    b = per_seed[per_seed.timer_mode == "batch"]
    pv = b.pivot_table(index=["scenario", "alpha", "repeat", "seed", "total_counters"], columns="method",
                       values="ns_mean")
    rows = []
    comps = [(x, "Cumulative") for x in METHOD_ORDER[1:]] + [(x, "Periodic") for x in METHOD_ORDER[2:]]
    for x, ref in comps:
        if x not in pv or ref not in pv:
            continue
        r = (pv[x] / pv[ref] - 1) * 100
        for m, g in r.dropna().groupby(level="total_counters"):
            rows.append(dict(total_counters=m, method=x, reference=ref, n_pairs=len(g),
                             mean_pct=g.mean(), min_pct=g.min(), max_pct=g.max()))
    d = pd.DataFrame(rows)
    d.to_csv(os.path.join(out, "update_paired.csv"), index=False)
    return d


def query_vs_update(run_dir, overall, lat_all, out):
    """Median query time divided by the batch update time of the Q packets
    between two queries (same M and method): a derived ratio, not an
    end-to-end throughput. Written to query_vs_update.csv."""
    params = os.path.join(run_dir, "benchmark", "main", "run_parameters.txt")
    q = None
    if os.path.exists(params):
        for line in open(params):
            if line.startswith("query_interval="):
                q = int(line.split("=", 1)[1])
    if q is None or lat_all is None or lat_all.empty:
        return pd.DataFrame()
    upd = overall[overall.timer_mode == "batch"][["total_counters", "method", "ns_per_packet_mean"]]
    d = lat_all.merge(upd, on=["total_counters", "method"], how="inner")
    d["query_interval"] = q
    d["update_us_per_interval"] = d.ns_per_packet_mean * q / 1000
    d["query_over_update_pct"] = 100 * d.median_us / d.update_us_per_interval
    d = d[["total_counters", "method", "op", "median_us", "query_interval", "update_us_per_interval",
           "query_over_update_pct"]]
    d.to_csv(os.path.join(out, "query_vs_update.csv"), index=False)
    return d


def per_packet_line(r):
    if r["status"] == "none":
        return "Per-packet replays: none in this run"
    counts = (f"{r['match']}/{r['pairs']} pairs with the same checksum; {r['mismatch']} different; "
              f"batch replays without a per-packet replay: {r['missing_per_packet']}; "
              f"per-packet replays without a batch replay: {r['missing_batch']}")
    if r["status"] == "legacy":
        return ("Per-packet vs batch checksums: INFO (earlier batch_benchmark: every per-packet checksum "
                "equals the packet count, i.e. per-packet replays ran no queries, so per-packet minus "
                "batch also contains the effect of queries on later updates): " + counts)
    return f"Per-packet vs batch checksums (same queries in both modes): {'PASS' if r['ok'] else 'FAIL'}: " + counts


def query_tables(qd, out):
    qd = qd[qd["round"] >= 1].copy()
    qd["op_label"] = qd.method + ":" + qd.op
    run = ["scenario", "alpha", "repeat", "seed", "total_counters", "method", "blocks", "op", "round"]
    per_run = qd.groupby(run).agg(n_queries=("ns", "size"), total_ms=("ns", lambda v: v.sum() / 1e6),
                                  mean_us=("ns", lambda v: v.mean() / 1e3)).reset_index()
    per_seed = per_run.groupby(run[:-1]).agg(total_ms_mean=("total_ms", "mean"),
                                             total_ms_sd_round=("total_ms", "std"),
                                             n_rounds=("total_ms", "size"),
                                             n_queries=("n_queries", "first")).reset_index()
    per_seed.to_csv(os.path.join(out, "query_total_per_seed.csv"), index=False)
    tot = per_seed.groupby(["scenario", "alpha", "total_counters", "method", "blocks", "op"]).agg(
        n_seeds=("total_ms_mean", "size"), total_query_ms_mean=("total_ms_mean", "mean"),
        total_query_ms_sd_seed=("total_ms_mean", "std")).reset_index()
    tot.to_csv(os.path.join(out, "query_total_summary.csv"), index=False)

    rows = []
    for key, sub in qd.groupby(["scenario", "total_counters", "method", "blocks", "op"]):
        v = sub.ns.to_numpy() / 1e3
        later = sub[sub.query_index > 0].ns.to_numpy() / 1e3
        first = sub[sub.query_index == 0].ns.to_numpy() / 1e3
        rows.append(dict(zip(["scenario", "total_counters", "method", "blocks", "op"], key),
                         n_samples=len(v), n_query_points=sub.query_index.nunique(),
                         mean_us=v.mean(), median_us=q(v, 50), p95_us=q(v, 95), p99_us=q(v, 99),
                         max_us=v.max(), first_query_median_us=q(first, 50),
                         later_queries_median_us=q(later, 50),
                         candidates_median=float(sub.candidates.median()),
                         certified_rate=float(sub[sub.membership_certified >= 0].membership_certified.mean())
                         if (sub.membership_certified >= 0).any() else float("nan")))
    lat = pd.DataFrame(rows)
    lat.to_csv(os.path.join(out, "query_latency_pooled.csv"), index=False)
    lat_all = []
    for key, sub in qd.groupby(["total_counters", "method", "blocks", "op"]):
        v = sub.ns.to_numpy() / 1e3
        lat_all.append(dict(zip(["total_counters", "method", "blocks", "op"], key), n_samples=len(v),
                            mean_us=v.mean(), median_us=q(v, 50), p95_us=q(v, 95), p99_us=q(v, 99)))
    lat_all = pd.DataFrame(lat_all)
    lat_all.to_csv(os.path.join(out, "query_latency_pooled_all_scenarios.csv"), index=False)

    # Derived certification + selection cost: bound - merge_rank on the same state.
    blk = qd[qd.blocks > 0]
    inst = ["scenario", "alpha", "repeat", "seed", "total_counters", "method", "blocks", "round", "query_index", "packet_index"]
    p = blk.pivot(index=inst, columns="op", values="ns").reset_index()
    if {"bound", "merge_rank", "naive"} <= set(p.columns):
        p["cert_select_us"] = (p["bound"] - p["merge_rank"]) / 1e3
        p["bound_minus_naive_us"] = (p["bound"] - p["naive"]) / 1e3
        p["bound_over_naive"] = p["bound"] / p["naive"]
        dec = p.groupby(["total_counters", "method"]).agg(
            n=("cert_select_us", "size"), merge_rank_median_us=("merge_rank", lambda v: v.median() / 1e3),
            bound_median_us=("bound", lambda v: v.median() / 1e3),
            naive_median_us=("naive", lambda v: v.median() / 1e3),
            cert_select_median_us=("cert_select_us", "median"),
            bound_minus_naive_median_us=("bound_minus_naive_us", "median"),
            bound_over_naive_median=("bound_over_naive", "median")).reset_index()
        dec["ratio_of_medians"] = dec.bound_median_us / dec.naive_median_us
        dec.to_csv(os.path.join(out, "query_decomposition.csv"), index=False)
    else:
        dec = pd.DataFrame()
    pos = blk.groupby(["op", "op_position"]).ns.median().div(1e3).reset_index(name="median_us")
    pos.to_csv(os.path.join(out, "query_op_position_effect.csv"), index=False)
    return tot, lat, lat_all, dec


def memory_tables(run_dir, u, out):
    rows = []
    for path in glob.glob(os.path.join(run_dir, "benchmark", "memory", "*", "update_raw.csv")):
        m = read_measurements(path)
        m = m[m.timer_mode == "batch"]
        for _, r in m.iterrows():
            rows.append(dict(method=r.method, blocks=r.blocks, total_counters=r.total_counters,
                             persistent_bytes=r.persistent_bytes, maxrss_kb_before=r.maxrss_kb_before,
                             maxrss_kb_after=r.maxrss_kb_after,
                             peak_rss_delta_kb=r.maxrss_kb_after - r.maxrss_kb_before))
    mem = pd.DataFrame(rows)
    pb = u.groupby(["total_counters", "method"]).persistent_bytes.agg(["min", "max"]).reset_index()
    pb["bytes_per_counter"] = pb["max"] / pb.total_counters
    pb.to_csv(os.path.join(out, "persistent_bytes.csv"), index=False)
    if not mem.empty:
        mem = mem.sort_values(["total_counters", "method"])
        mem.to_csv(os.path.join(out, "memory_probe.csv"), index=False)
    return pb, mem


def instrumented_tables(run_dir, per_seed_u, qtot_seed, out):
    paths = sorted(glob.glob(os.path.join(run_dir, "benchmark", "instrumented", "round_*.csv")))
    if not paths:
        return pd.DataFrame()
    frames = [read_measurements(p).assign(round=i + 1) for i, p in enumerate(paths)]
    ins = pd.concat(frames, ignore_index=True)
    ins = ins[ins.method != "Bound-Aware-Block-Merge"].copy()   # shared update path with Naive
    ins["bench_method"] = ins.apply(
        lambda r: {"Cumulative-SpaceSaving": "Cumulative", "Periodic-Reset-SpaceSaving": "Periodic"}.get(
            r.method, f"Block{int(r.blocks)}"), axis=1)
    ins["ns_per_packet"] = ins.update_ms * 1e6 / ins.events
    g = ins.groupby(["scenario", "alpha", "repeat", "seed", "total_counters", "bench_method"]).agg(
        instrumented_ns=("ns_per_packet", "mean"), instrumented_sd_round=("ns_per_packet", "std"),
        n_rounds=("ns_per_packet", "size")).reset_index()
    b = per_seed_u.pivot_table(index=["scenario", "alpha", "repeat", "seed", "total_counters", "method"],
                               columns="timer_mode", values="ns_mean").reset_index()
    b = b.rename(columns={"method": "bench_method", "batch": "independent_batch_ns",
                          "per-packet": "independent_per_packet_ns"})
    j = g.merge(b, on=["scenario", "alpha", "repeat", "seed", "total_counters", "bench_method"], how="inner", validate="one_to_one")
    j.to_csv(os.path.join(out, "instrumented_vs_batch_per_seed.csv"), index=False)
    s = j.groupby(["scenario", "total_counters", "bench_method"]).agg(
        n_seed_alpha=("instrumented_ns", "size"), instrumented_ns=("instrumented_ns", "mean"),
        independent_per_packet_ns=("independent_per_packet_ns", "mean"),
        independent_batch_ns=("independent_batch_ns", "mean")).reset_index()
    s["instrumented_over_batch"] = s.instrumented_ns / s.independent_batch_ns
    s.to_csv(os.path.join(out, "instrumented_vs_batch.csv"), index=False)
    # Rank agreement per scenario: does the old method ordering survive?
    return s


def plots(summ, lat, inst, acc, out):
    os.makedirs(os.path.join(out, "plots"), exist_ok=True)
    b = summ[summ.timer_mode == "batch"]
    for m in sorted(b.total_counters.unique()):
        s = b[b.total_counters == m]
        scen = list(dict.fromkeys(s.scenario))
        fig, ax = plt.subplots(figsize=(1.8 * len(scen) * len(METHOD_ORDER) / 3, 4))
        width = 0.8 / len(METHOD_ORDER)
        x = np.arange(len(scen))
        for i, meth in enumerate(METHOD_ORDER):
            c = s[s.method == meth].groupby("scenario").agg(mean=("ns_per_packet_mean", "mean"),
                                                            sd=("ns_per_packet_sd_seed", "mean"))
            c = c.reindex(scen)
            ax.bar(x + i * width, c["mean"], width, yerr=safe_err(c["sd"]), capsize=2, color=COLORS[meth], label=meth)
        ax.set_xticks(x + 0.4 - width / 2)
        ax.set_xticklabels(scen)
        ax.set_ylabel("update ns/packet (batch timing)")
        ax.set_ylim(bottom=0)
        ax.set_title(f"Update cost, M={m}; bars = mean over alphas of seed means, "
                     "error = mean seed SD", fontsize=9)
        ax.legend(fontsize=7, ncol=5)
        fig.tight_layout()
        fig.savefig(os.path.join(out, "plots", f"update_ns_per_packet_M{m}.png"), dpi=130)
        plt.close(fig)
    if not inst.empty:
        for m in sorted(inst.total_counters.unique()):
            s = inst[inst.total_counters == m].groupby("bench_method")[
                ["instrumented_ns", "independent_per_packet_ns", "independent_batch_ns"]].mean().reindex(METHOD_ORDER)
            fig, ax = plt.subplots(figsize=(7, 3.8))
            x = np.arange(len(s))
            for i, (col, name, color) in enumerate([
                    ("instrumented_ns", "original: interleaved, per-packet clock", "#bdbdbd"),
                    ("independent_per_packet_ns", "independent replay, per-packet clock", "#fdae6b"),
                    ("independent_batch_ns", "independent replay, batch clock", "#31a354")]):
                ax.bar(x + i * 0.27, s[col], 0.27, color=color, label=name)
            ax.set_xticks(x + 0.27)
            ax.set_xticklabels(s.index)
            ax.set_ylabel("update ns/packet")
            ax.set_ylim(bottom=0)
            ax.set_title(f"Timing method comparison, M={m} (scenarios {', '.join(sorted(inst.scenario.unique()))})",
                         fontsize=9)
            ax.legend(fontsize=7)
            fig.tight_layout()
            fig.savefig(os.path.join(out, "plots", f"timing_method_comparison_M{m}.png"), dpi=130)
            plt.close(fig)
    if not lat.empty:
        ms = sorted(lat.total_counters.unique())
        fig, axes = plt.subplots(1, len(ms), figsize=(5 * len(ms), 4), sharey=True, squeeze=False)
        for ax, m in zip(axes[0], ms):
            s = lat[lat.total_counters == m].groupby(["method", "op"]).agg(
                median=("median_us", "median"), p95=("p95_us", "median"), p99=("p99_us", "median")).reset_index()
            s["name"] = s.method + ":" + s.op
            s = s.sort_values("median")
            y = np.arange(len(s))
            ax.barh(y, s["median"], color="#3182bd", label="median")
            ax.scatter(s["p95"], y, color="#d62728", marker="|", s=80, label="p95")
            ax.scatter(s["p99"], y, color="black", marker="x", s=20, label="p99")
            ax.set_yticks(y)
            ax.set_yticklabels(s["name"], fontsize=7)
            ax.set_xscale("log")
            ax.set_xlabel("query latency (µs, log)")
            ax.set_title(f"M={m} (median over scenarios of per-scenario stats)", fontsize=9)
            ax.grid(alpha=0.3, axis="x")
        axes[0][0].legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(os.path.join(out, "plots", "query_latency.png"), dpi=130)
        plt.close(fig)
    if acc is not None and not lat.empty:
        lab = {("Cumulative", "topk"): "Cumulative", ("Periodic", "topk"): "Periodic-Reset"}
        for bb in (2, 4, 8):
            lab[(f"Block{bb}", "naive")] = f"Naive B={bb}"
            lab[(f"Block{bb}", "bound")] = f"Bound-Aware B={bb}"
        l2 = lat.copy()
        l2["method_label"] = [lab.get((m, o)) for m, o in zip(l2.method, l2.op)]
        l2 = l2.dropna(subset=["method_label"])
        a = acc[acc.experiment.isin(["sensitivity", "challenging"])]
        a = a.groupby(["scenario", "total_counters", "method_label"]).tie_recall_mean.mean().reset_index()
        j = l2.merge(a, on=["scenario", "total_counters", "method_label"], how="inner")
        if not j.empty:
            j.to_csv(os.path.join(out, "accuracy_latency_tradeoff.csv"), index=False)
            ms = sorted(j.total_counters.unique())
            fig, axes = plt.subplots(1, len(ms), figsize=(5 * len(ms), 4), sharey=True, squeeze=False)
            for ax, m in zip(axes[0], ms):
                s = j[j.total_counters == m]
                for sc, mk in zip(sorted(s.scenario.unique()), "osD^vP*"):
                    t = s[s.scenario == sc]
                    for _, r in t.iterrows():
                        color = {"Cumulative": "#7f7f7f", "Periodic-Reset": "#d62728"}.get(
                            r.method_label, "#31a354" if r.method_label.startswith("Bound") else "#3182bd")
                        ax.scatter(r.median_us, r.tie_recall_mean * 100, color=color, marker=mk, s=25)
                    ax.scatter([], [], color="black", marker=mk, label=sc)
                ax.set_xscale("log")
                ax.set_xlabel("median query latency (µs, log)")
                ax.set_title(f"M={m}; grey=Cumulative red=Periodic blue=Naive green=Bound", fontsize=8)
                ax.grid(alpha=0.3)
            axes[0][0].set_ylabel("tie-aware recall (%), mean over alphas/seeds")
            axes[0][-1].legend(fontsize=7)
            fig.tight_layout()
            fig.savefig(os.path.join(out, "plots", "accuracy_vs_query_latency.png"), dpi=130)
            plt.close(fig)


def load_grid(directory):
    root = Path(directory)
    updates = read_measurements(root / "update_raw.csv")
    path = root / "query_raw.csv"
    queries = read_measurements(path if path.is_file() else root / "query_raw.csv.gz")
    validate_grid(updates, queries, root / "run_parameters.txt")
    return updates, queries


def main():
    ap = argparse.ArgumentParser()
    source = ap.add_mutually_exclusive_group(required=True)
    source.add_argument("--run-dir")
    source.add_argument("--check-grid", metavar="DIR", help="validate raw benchmark CSVs only")
    ap.add_argument("--out")
    ap.add_argument("--accuracy-summary", default=None)
    a = ap.parse_args()
    if a.check_grid:
        load_grid(a.check_grid)
        print("PASS: benchmark seed, replay and query grids")
        return 0
    if not a.out:
        ap.error("--run-dir requires --out")
    os.makedirs(a.out, exist_ok=True)
    u, qd = load_grid(Path(a.run_dir) / "benchmark/main")
    per_seed, summ, overall, tov, order, checks_ok, cpus, pp_check = update_tables(u, a.out)
    tot, lat, lat_all, dec = query_tables(qd, a.out)
    pb, mem = memory_tables(a.run_dir, u, a.out)
    inst = instrumented_tables(a.run_dir, per_seed, tot, a.out)
    paired = update_paired(per_seed, a.out)
    qvu = query_vs_update(a.run_dir, overall, lat_all, a.out)
    acc = read_measurements(a.accuracy_summary) if a.accuracy_summary and os.path.exists(a.accuracy_summary) else None
    plots(summ, lat, inst, acc, a.out)
    n_rounds = int(u[u["round"] >= 1]["round"].nunique())
    lines = ["# Generated benchmark tables", "",
             f"Rounds per stream (excluding warm-up): {n_rounds}; batch checksums identical across rounds: "
             f"{'PASS' if checks_ok else 'FAIL'}; CPUs observed by the benchmark process: {cpus}", "",
             per_packet_line(pp_check), "",
             "## Update cost pooled over scenarios and alphas (ns/packet; mean of condition means [min, max])", ""]
    o = overall.copy()
    o["cell"] = o.apply(lambda r: f"{r.ns_per_packet_mean:.1f} [{r.ns_per_packet_min:.1f}, "
                                  f"{r.ns_per_packet_max:.1f}] cv~{r.median_cv_round * 100:.1f}%", axis=1)
    piv = o.pivot_table(index=["total_counters", "method"], columns="timer_mode", values="cell",
                        aggfunc="first").reset_index()
    lines.append(piv.to_string(index=False))   # plain text; tabulate is not installed
    for title, df in (("Timer overhead (per-packet minus batch)", tov),
                      ("Execution-order residual (% of config mean) by position", order),
                      ("Query latency pooled over all scenarios (µs)", lat_all),
                      ("Bound-Aware query decomposition (µs; cert+select = bound - merge_rank)", dec),
                      ("Persistent bytes", pb), ("Peak RSS probe (one process per method)", mem),
                      ("Original instrumented vs independent replay (ns/packet)", inst),
                      ("Same-stream paired update cost, batch (% vs reference; mean [min, max] over "
                       "scenario x alpha x seed pairs per M)", paired),
                      ("Median query time / batch update time of one query interval (%)", qvu)):
        lines += ["", f"## {title}", ""]
        if df is None or df.empty:
            lines.append("(not available)")
        else:
            lines.append(df.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    open(os.path.join(a.out, "BENCHMARK_TABLES.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[:4]))
    if not pp_check.get("ok", True):
        print("ERROR: " + per_packet_line(pp_check), file=sys.stderr)
    return 0 if checks_ok and pp_check.get("ok", True) else 1


if __name__ == "__main__":
    sys.exit(main())
