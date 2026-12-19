#!/usr/bin/env python3
"""Verify that periodic and block methods process the same query positions."""
import argparse
from pathlib import Path

from measurements import CONFIG, read_measurements, valid_seed_grid


def check(path, repeats=3):
    data = read_measurements(path).fillna({"workload_params": "legacy"})
    settings = [k for k in CONFIG if k != "experiment"]
    if not valid_seed_grid(data, settings, repeats):
        raise ValueError(f"expected {repeats} distinct seeds per setting shared across methods: {path}")
    keys = settings + ["repeat", "seed"]
    expected = {("Cumulative-SpaceSaving", 0), ("Periodic-Reset-SpaceSaving", 0)}
    expected.update((method, b) for method in ("Naive-Block-Merge", "Bound-Aware-Block-Merge")
                    for b in (2, 4, 8))
    runs = {}
    for row in data.to_dict("records"):
        key = tuple(row[c] for c in keys)
        label = row["method"], int(row["blocks"])
        seen = runs.setdefault(key, set())
        if label in seen:
            raise ValueError(f"duplicate row {key}, {label}")
        seen.add(label)
        w, q, n = (int(row[c]) for c in ["window", "query_interval", "events"])
        times = range(((w + q - 1) // q) * q, n + 1, q)
        aligned = sum(t % w == 0 for t in times)
        if not times or len(times) != int(row["query_count"]) or aligned != int(row["aligned_query_count"]):
            raise ValueError(f"inconsistent query count for {key}")
        coverage = full = 1
        if label[0] == "Periodic-Reset-SpaceSaving":
            coverage = sum(((t - 1) % w + 1) / w for t in times) / len(times)
            full = aligned / len(times)
        if not (abs(float(row["observed_window_fraction"]) - coverage) < 1e-7
                and abs(float(row["full_window_query_rate"]) - full) < 1e-7):
            raise ValueError(f"incorrect coverage for {key}, {label}")
    if not runs or any(labels != expected for labels in runs.values()):
        raise ValueError(f"empty or incomplete method pairs in {path}")
    print(f"PASS: {len(runs) * len(expected)} rows, {len(runs)} paired runs, periodic span and alignment correct")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path, nargs="?", default=Path("outputs/windowed/periodic-comparison.csv"))
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    check(args.path, args.repeats)
