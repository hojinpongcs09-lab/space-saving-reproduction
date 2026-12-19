"""CSV contracts shared by the experiment analyses."""
import pandas as pd

CONFIG = ["experiment", "scenario", "workload_params", "events", "alphabet", "window",
          "topk", "query_interval", "alpha", "total_counters"]
RUN = CONFIG + ["repeat", "seed"]


def read_measurements(path, **kwargs):
    # pandas can promote a mixture of int64 and uint64 files to float64 on concat.
    df = pd.read_csv(path, dtype={"seed": "string", "checksum": "string", "workload_params": "string"}, **kwargs)
    if df.empty:
        raise ValueError(f"empty CSV: {path}")
    if "seed" in df:
        seeds = df.seed.drop_duplicates()
        if seeds.isna().any() or not seeds.str.fullmatch(r"0|[1-9][0-9]{0,19}").all() or any(
                int(s) >= 2**64 for s in seeds):
            raise ValueError(f"invalid uint64 seed: {path}")
    return df


def require_unique(df, columns):
    if df[columns].isna().any().any() or df.duplicated(columns).any():
        raise ValueError(f"missing or duplicate key: {columns}")


def valid_seed_grid(df, settings, repeats):
    """Each repeat selects one distinct stream shared by all methods and replays."""
    streams = df[settings + ["repeat", "seed"]].drop_duplicates()
    return (not streams.empty and not streams.isna().any().any()
            and set(streams["repeat"]) == set(range(repeats))
            and not streams.duplicated(settings + ["repeat"]).any()
            and not streams.duplicated(settings + ["seed"]).any()
            and (streams.groupby(settings).size() == repeats).all())
