"""Compare deterministic CSV fields with measured results, preserving integer text."""
import csv
from pathlib import Path

from official import verified_run

VOLATILE = {"update_ms", "query_ms", "runtime_ms", "allocator_live_delta_bytes"}


def compare(reference, actual, scenario=None):
    with reference.open(newline="") as f:
        expected = [r for r in csv.DictReader(f) if not scenario or r["scenario"] == scenario]
    with actual.open(newline="") as f:
        observed = list(csv.DictReader(f))
    if not expected or len(expected) != len(observed):
        raise ValueError(f"{actual}: {len(observed)} vs expected {len(expected)} rows")
    fields = expected[0].keys() - VOLATILE
    for i, (old, new) in enumerate(zip(expected, observed), 2):
        for field in sorted(fields):
            if old[field] != new[field]:
                raise ValueError(f"{actual}:{i} {field}: {new[field]} vs {old[field]}")
    print(f"{actual}: {len(observed)} rows x {len(fields)} deterministic fields match")
    return len(observed)


if __name__ == "__main__":
    out = Path("outputs")
    count = compare(Path("results/figure6_comparison.csv"), out / "figure6/figure6_comparison.csv")
    count += compare(Path("results/sensitivity/ss_sweep.csv"), out / "sensitivity/ss_sweep.csv")
    with verified_run() as run:
        count += compare(run / "sensitivity/window_M1600.csv", out / "windowed/periodic-comparison.csv")
        count += compare(run / "challenging/challenging_M1600.csv", out / "windowed/challenging.csv")
        count += compare(run / "challenging/challenging_M400.csv", out / "windowed/highcard.csv", "highcard")
    print(f"Matched {count} rows")
