# Benchmark methodology (batch timing, bare-metal host, container)

This complements, and does not replace, the historical timing in
`windowed_experiment` (per-packet `steady_clock` reads, all methods
interleaved in one event loop in a fixed order). That timing and the historical
Linux-VM rerun (`results/linux/2026-12-01`, Colima VM on macOS/ARM64) are
kept unchanged and labelled **original instrumented timing**.

## `build/batch_benchmark` (`src/batch_benchmark.cpp`)

| issue in the original timing | treatment in `batch_benchmark` |
|---|---|
| a clock read before and after every update (~20–40 ns each) | `batch` mode reads the clock only at segment ends (query points, every Q = 50,000 packets) |
| all methods interleaved in one loop, fixed order → shared cache state and order bias | each update method replays the **same pre-generated stream** in its own pass on a freshly constructed structure |
| fixed method order | method order shuffled per round (`--order-seed`, recorded); batch/per-packet order alternated per round |
| stream generation / oracle in the same loop | stream generated once before timing; no oracle in the benchmark |
| work could be optimised away | results feed a checksum sink; compiler barriers around timed regions; checksum must be identical across rounds |
| Naive and Bound-Aware reported as two update costs | one update method per B (`Block2/4/8`), three query operations on the same state: `naive`, `bound` (merge+rank+select+certify), `merge_rank` (`merged_bounds()` only) |

`per-packet` mode keeps the original per-update clock reads but in an
independent replay, which separates timer overhead (per-packet − batch,
same replay type) from execution-order/interleaving effects (original
instrumented − independent per-packet).

Both modes execute the same queries at the same packet positions (each
query is timed in both modes but never counted in the update time), so the
two modes differ only in the clock reads and the per-packet bookkeeping
around them, and end with the same checksum (`BENCHMARK_TABLES.md` reports
how many per-packet replays match; `analyze_benchmark.py` exits 1 on any
mismatch or unpaired replay). Runs made with an earlier `batch_benchmark`,
in which per-packet mode ran no queries, are recognised (every per-packet
checksum equals the packet count) and reported for information only; for
them per-packet − batch also contains any effect of queries on later
updates.

During a replay, both modes only append the query records to a buffer
reserved before the replay; batch mode writes that buffer to the query log
after the replay and all its timing have finished, so no formatting or file
I/O happens between timed update segments.

The per-query `membership_certified` column is "not applicable" (−1 in
the benchmark, NaN in `windowed_experiment`) for Cumulative and
Periodic-Reset: their `guaranteed_topk_strict` refers to the cumulative
stream or the current reset interval, not the most recent W events. Only
Bound-Aware certifies window membership.

### Queries

Queries are executed at the same positions as in the accuracy experiment
(t ≥ W, t mod Q = 0), **once per position on the state reached there**; no
state is queried repeatedly to inflate sample sizes. For block methods the
three operations are run back-to-back on that state with their order rotated
per query point; the median latency by position is reported to expose
warm-cache effects. `cert+select = bound − merge_rank` is a difference of two
separate executions, not an independently timed phase. First-query (cold)
and later-query medians are reported separately. Percentiles pool queries,
rounds and seeds: the sample count is reported and the samples are not
independent (same streams, repeated rounds).

`query_decomposition.csv` reports two summaries for each M and B. Pair by
stream, replay and query position before computing `median(bound/naive)`.
For M=1600, B=2 this is 1.54×. Taking each operation's median first gives
`median(bound)/median(naive)` = 196.611 / 130.171 = 1.51×. The empirical CDF
pools 5 scenarios × 3 alphas × 3 seeds × 5 measured replays × 39 queries.
These observations are correlated. Operation rotation reduces position
bias but cannot eliminate cache or scheduling effects.

### Variability and replication

* round (repeat) variability: SD/CV across timing rounds of the same stream;
* seed variability: SD across per-seed round means, n = 3 seeds;
* alphas and scenarios are separate conditions, not extra samples;
* round 0 is a discarded warm-up (kept in the raw CSV).

### Memory

Three different quantities, never conflated:
1. counter budget M (the design parameter);
2. persistent bytes of the structure (`allocated_bytes()`, deterministic on an
   ABI; excludes allocator metadata and temporary query workspace);
3. peak RSS delta of a process that runs one method only (`benchmark/memory/`),
   which includes query workspace and allocator effects (coarse, kB).
Equal M does not mean equal bytes: Block-based stores B summaries with their
own hash tables and bucket pools.

### Environment and isolation

The original run used `container/run_experiments.sh` on the bare-metal host in a
`--network none` container from the pinned `debian:bookworm-slim` image,
GCC 12, `-O3 -std=c++17`. The benchmark container gets one whole P-core
(cpuset `10,11`, i.e. both SMT threads of core 5) and the process is pinned
to CPU 10 with `taskset`, so no other container thread shares that core.
Frequency scaling, turbo and governor are **not** changed (host settings are
read and recorded only); other host activity is not controlled. The cpuset
and memory limits are verified from inside the container
(`env/*/checks.txt`) and with enforcement probes (`env/probe_checks.txt`).

The current launcher defaults to portable CPU selection. See [resource profiles](../container/README.md) for `--profile original` and local overrides.

### Timing columns of the accuracy CSVs

`update_ms`, `query_ms` and `runtime_ms` in the accuracy experiment CSVs
(`sensitivity/`, `challenging/`, `sweeps/` of a run) come from the original
per-packet, interleaved timer in `windowed_experiment`, recorded while up to
`--jobs` (6 on the original host) accuracy jobs ran concurrently on the accuracy cpuset.
They are kept only for column compatibility with earlier CSVs and must not be
used for performance conclusions; use `benchmark/` (single process, pinned,
serial) instead.

### What is *not* claimed

* Update+query sums are not end-to-end throughput (no packet I/O, parsing or
  hashing of real headers).
* Numbers from the historical VM and from this host are different environments
  and are not combined into one comparison.
