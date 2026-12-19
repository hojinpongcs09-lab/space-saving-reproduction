#!/usr/bin/env python3
"""Compare two windowed_experiment CSVs row by row on every shared column
except the timing columns (update_ms, query_ms, runtime_ms). Used to show the
workload-generator refactor did not change any accuracy/certification/memory
output. Exit status 1 on any difference."""
import csv
import sys

TIMING = {"update_ms", "query_ms", "runtime_ms"}


def main(old_path, new_path):
    with open(old_path, newline="") as f:
        old = list(csv.DictReader(f))
    with open(new_path, newline="") as f:
        new = list(csv.DictReader(f))
    required = {"scenario", "method", "seed", "tie_recall"}
    if not old or not new or not required <= old[0].keys() <= new[0].keys():
        raise ValueError("empty CSV or incompatible columns")
    shared = [c for c in old[0].keys() if c in new[0] and c not in TIMING] if old and new else []
    only_new = [c for c in (new[0].keys() if new else []) if c not in (old[0] if old else {})]
    print(f"old={old_path} rows={len(old)}")
    print(f"new={new_path} rows={len(new)}")
    print(f"compared columns={len(shared)} (timing columns ignored: {sorted(TIMING)})")
    print(f"columns only in new file (not compared): {only_new}")
    diffs = 0
    if len(old) != len(new):
        print("ROW COUNT DIFFERS")
        diffs += 1
    for i, (a, b) in enumerate(zip(old, new)):
        for c in shared:
            if a[c] != b[c]:
                diffs += 1
                if diffs <= 20:
                    print(f"row {i + 2} column {c}: old={a[c]} new={b[c]} "
                          f"({a['scenario']},{a['alpha']},{a['repeat']},{a['method']},{a['blocks']})")
    print("IDENTICAL" if diffs == 0 else f"DIFFERENCES={diffs}")
    return 0 if diffs == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
