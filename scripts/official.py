"""Read the immutable submission archive in a private temporary directory."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import tarfile
import tempfile

import pandas as pd

from measurements import read_measurements, require_unique

ARCHIVE = Path("results/native-container/2026-12-07/20261207T151750Z-dbe7258")
# The original manifest predates compression, so pin both files separately.
DIGESTS = {
    "raw.tar.gz": "19b36c6cdcc49eee8b707d04be4d1f727a26987e7e354717809c65f091224391",
    "MANIFEST.sha256": "c2f8654173a30ac2fcc490d837e5bebd0403f15414e2b5a107f1811056543403",
}


@contextmanager
def verified_run():
    for name, digest in DIGESTS.items():
        if sha256((ARCHIVE / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"archive changed: {name}")
    with tempfile.TemporaryDirectory() as tmp:
        run = Path(tmp)
        with tarfile.open(ARCHIVE / "raw.tar.gz") as tar:
            for item in tar:
                if item.isdir():
                    continue
                path = run / item.name
                if not item.isfile() or not path.resolve().is_relative_to(run.resolve()):
                    raise ValueError(f"invalid archive entry: {item.name}")
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as target:
                    target.write(tar.extractfile(item).read())
        lines = (ARCHIVE / "MANIFEST.sha256").read_text().splitlines()
        for line in lines:
            digest, name = line.split(maxsplit=1)
            source = run / name
            if not source.is_file():
                source = ARCHIVE / name
            if sha256(source.read_bytes()).hexdigest() != digest:
                raise ValueError(f"checksum mismatch: {name}")
        print(f"{ARCHIVE.name}: verified raw.tar.gz and {len(lines)} manifest entries")
        (run / "accuracy_parameters.txt").write_bytes((ARCHIVE / "accuracy_parameters.txt").read_bytes())
        yield run


def collect(run, patterns):
    files = [p for pattern in patterns for p in sorted(run.glob(pattern))]
    if not files:
        raise FileNotFoundError(patterns)
    return pd.concat([read_measurements(p) for p in files], ignore_index=True)


def audit_queries(run):
    """Recompute comparisons from query logs, independent of archived summaries."""
    grids = {}
    for name, pattern in (("sensitivity", "sensitivity/queries_M*.csv.gz"),
                          ("challenging", "challenging/queries_M*.csv.gz"),
                          ("MAWI", "trace/query_logs/*.queries.csv.gz")):
        q = collect(run, [pattern]).fillna({"workload_params": "legacy"})
        stream = ["scenario", "workload_params", "alpha", "repeat", "seed", "window", "total_counters"]
        method = stream + ["method", "blocks"]
        require_unique(q, method + ["packet_index"])
        if not (q.groupby(stream + ["packet_index"]).size() == 8).all():
            raise ValueError(f"unpaired queries in {name}")
        b = q[q.method == "Bound-Aware-Block-Merge"]
        certified = b[b.membership_certified == 1]
        bad = (certified.topk_set_valid != 1).sum()
        if bad or not b.membership_certified.isin([0, 1]).all():
            raise ValueError(f"invalid certification in {name}")
        print(f"{name}: {q.groupby(method).ngroups} rows, {q.groupby(stream).ngroups} streams, "
              f"{len(certified)}/{len(b)} certified, {bad} invalid")
        grids[name] = q
    main = pd.concat([grids["sensitivity"], grids["challenging"]])
    bound = main[main.method == "Bound-Aware-Block-Merge"]
    print(f"Main grid: {int(bound.membership_certified.sum())}/{len(bound)} "
          f"({bound.membership_certified.mean():.2%}) membership certified")
    trace = grids["MAWI"]
    for title, subset in (
            ("Switching M=1600", main[(main.scenario == "switching") & (main.total_counters == 1600)]),
            ("Highcard M=400", main[(main.scenario == "highcard") & (main.total_counters == 400)]),
            ("MAWI 5-tuple M=1600 non-aligned", trace[trace.workload_params.str.startswith("key=5tuple;")
                                                     & (trace.total_counters == 1600) & (trace.aligned == 0)])):
        recalls = subset.groupby(method).tie_recall.mean().groupby(level=["method", "blocks"]).mean()
        print(title, "(equal-weight run means, %)")
        print((100 * recalls).round(2).to_string())
        print(f"Naive B=2 minus Periodic: {100 * (recalls['Naive-Block-Merge', 2] - recalls['Periodic-Reset-SpaceSaving', 0]):+.2f} pp")
    for pattern in ["sensitivity/window_M*.csv", "challenging/challenging_M*.csv",
                    "sweeps/*/*_M*[0-9].csv", "phase/B*_M*[0-9].csv", "trace/runs/*.csv"]:
        rows = collect(run, [pattern])
        if not (rows.bound_violations == 0).all():
            raise ValueError(f"bound violations in {pattern}")
        print(f"{pattern}: {len(rows)} rows, zero bound violations")


if __name__ == "__main__":
    with verified_run() as run:
        audit_queries(run)
