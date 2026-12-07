# Challenging workloads — pre-registration

Written and committed **before any of these workloads was run** (branch
`research/bare-metal-container-experiments`). Parameters, seeds, methods and
sweep grids below are fixed; results are reported for all of them, including
the ones where Block-based methods do not win. Implementation:
`include/workloads.hpp`; tests: `tests/test_workloads.cpp`,
`tests/test_windowed_properties.cpp`.

## Why new workloads

On the legacy Zipf scenarios (static / shift / gradual / overlap) every
windowed method is close to 100 % tie-aware recall at M = 1600, so the
question “when is Block-based worth it over Periodic-Reset?” cannot be
answered there. The new workloads stress the three mechanisms that separate
the methods:

* **coverage** – Periodic-Reset sees only `t mod W` packets at a non-aligned
  query; Block-based always sees the last `W` at a block-aligned query;
* **counter pressure** – Block-based splits `M` into `B` summaries of `M/B`;
* **ranking near ties** – Bound-Aware ranks by interval midpoints, Naive by
  summed stored counts.

## Common setting

N = 2,000,000, background Zipf(alpha) over A = 10,000 IDs, W = 100,000,
k = 20, Q = 50,000 (39 query points, 20 of them at multiples of W),
B = 2/4/8, alpha = 1, 1.5, 2, three seeds per alpha (base seed 2026,
`base = 2026 + alpha_index·1000003 + repeat·1009`; per-scenario stream seed
`base XOR 0xd1b54a32d192ed03·(index+1)`), exact sliding-window oracle,
tie-aware metrics. All eight method configurations (Cumulative,
Periodic-Reset, Naive B=2/4/8, Bound-Aware B=2/4/8) are evaluated on the same
stream and the same query points. Injected flows use fresh IDs > A, so they
never collide with the background. All lengths are fractions of W.

| name | definition (defaults) | what it tests |
|---|---|---|
| `switching` | every 0.75·W packets a fresh set of k/2 = 10 hot IDs takes 20 % of traffic (uniform among them) | frequent hot-flow turnover; 0.75·W is not a multiple of W or W/8, so switches fall at varying phases w.r.t. resets and block boundaries |
| `burst` | periods of 0.6·W; in each, a burst of 0.2·W packets starts at a uniform offset in [0, 0.4·W]; 5 fresh IDs share 30 % of the traffic during the burst | short-lived heavy flows that may straddle a reset or block boundary |
| `neartie` | 2k = 40 fresh plateau IDs share 20 % of traffic uniformly, for the whole stream | many-way near-tie at the k-th boundary (gaps are sampling noise only) |
| `repeated` | every 1.3·W the rank→ID map of the Zipf background is rotated by a fresh uniform non-zero offset | repeated full distribution shifts |
| `highcard` | 50 % of packets carry a never-repeated fresh ID; the rest is Zipf | high cardinality / counter pollution at low M |

## Grids (all fixed in advance)

1. **Main grid**: the five workloads × M ∈ {400, 800, 1600, 3200, 6400, 10000}
   × 3 alphas × 3 seeds × 8 method configs = **2,160 rows**.
2. **Factor sweeps** (M ∈ {400, 1600}, 3 alphas, 3 seeds, all 8 configs):
   * hot-flow duration: `switching` period ∈ {0.25, 0.5, 0.75, 1.0, 1.5}·W;
   * burst shape: `burst` length ∈ {0.05, 0.1, 0.2, 0.5}·W × share ∈ {0.1, 0.3, 0.5};
   * flow cardinality: `highcard` unique share ∈ {0.25, 0.5, 0.75};
   * window size: W ∈ {50,000, 100,000, 200,000} for `switching` and `burst`
     (with B = 8 this also changes block size W/8 ∈ {6,250, 12,500, 25,000};
     Q stays 50,000, so the number of query points changes with W).
3. Counter budget is covered by the main grid; block size by B = 2/4/8.

Query-level logs (`--query-log`) and the injected-episode schedule
(`--episode-log`) are kept so that each query can be classified by whether an
injected episode overlapping the recent window started before the latest
Periodic-Reset boundary (the part Periodic-Reset cannot see).

## Amendments (made before any full-scale run, with the reason)

* **A1 (2026-12-06, query interval of the window sweep).** The grid above keeps
  Q = 50,000 for W = 200,000, but then B = 2 has block size 100,000 and
  Q is not block-aligned, so `windowed_experiment` rejects the configuration
  (found in the quick dry run, whose analogous W = 40,000 / Q = 10,000 point
  failed the same check). Fix: for each W use the smallest Q' >= Q with
  Q' mod (W/2) = 0, i.e. Q' = lcm(Q, W/2). This changes only W = 200,000
  (Q' = 100,000; 19 query points instead of 39); W = 50,000 and 100,000 keep
  Q = 50,000. The value used per W is written to `accuracy_parameters.txt`.
* **A2 (2026-12-06, implementation repair).** The committed
  `include/workloads.hpp` was missing a contiguous block (rest of
  `ChallengingParams::describe`, `Episode`, `Stream`, `scenario_seed`,
  `frac_len`, `generate_legacy`, head of `generate_challenging`) and did not
  compile. The block was restored to the definitions in this document: per-scenario seed
  `base XOR 0xd1b54a32d192ed03·(index+1)`, lengths `max(1, round(f·W))`,
  legacy loop verbatim from `windowed_experiment.cpp` @ cabdc85 (bit-identity
  checked by `tests/test_workloads.cpp` and by an end-to-end CSV comparison
  against the cabdc85 binary). No workload parameter was changed.

* **A3 (2026-12-07, added factor: shift interval; written before it was run).**
  The task list asked for the shift interval as a factor, but the grid above
  fixed `repeated` at 1.3·W. Added sweep, run in a separate supplementary run
  (`run_experiments.sh --stages verify,supplementary`): `repeated` epoch
  ∈ {0.25, 0.5, 0.75, 1.0, 1.3, 2.0}·W × M ∈ {400, 1600} × 3 alphas × 3 seeds,
  all 8 method configs, same N, A, W, k, Q, seeds and `--validate` as above.
  1.3·W reproduces the main-grid value and serves as a consistency check
  against the official run. Expectation E6: the shorter the interval, the
  larger the gap between Block-based and Periodic-Reset at non-aligned
  queries; Cumulative degrades for every interval; at 2.0·W the gap shrinks.
* **A4 (2026-12-07, block-boundary analysis of bursts; defined before it was
  computed).** Uses the official run's existing logs only (no new stream):
  `challenging/` burst (length 0.2·W) and `sweeps/burst_shape/` (lengths
  0.05/0.1/0.2/0.5·W × shares 0.1/0.3/0.5), M ∈ {400, 1600}. For each query
  t and each B ∈ {2, 4, 8}, the block boundaries inside the window are
  t − W + j·W/B (j = 1..B−1). A burst episode's in-window part is
  [max(start, t−W), min(end, t)). The query is classified, per B, as
  `all_bursts_in_one_block` if every in-window burst part lies inside one
  block, `some_burst_spans_blocks` otherwise; queries with no burst in the
  window are excluded. Reported: tie-aware recall of Naive B and Bound-Aware B
  per category (mean ± SD over the 9 seed-alpha runs, with query counts).
  Expectation E7: a burst split across blocks has fewer packets per block
  summary, so at small M/B its flows are more likely to be evicted and recall
  is lower than for bursts inside one block; at large M/B no difference.
  Caveat fixed in advance: categories are observational (a burst's position
  relative to t also changes its age in the window), so differences are
  associations, not causal effects; with length ≥ W/B a burst always spans
  blocks, so that cell has no comparison group.
  *Clarifications added 2026-12-07 after an independent review, before the
  supplementary run; the definition above is unchanged.* (i) The category name
  `all_bursts_in_one_block` means each in-window burst part lies inside *a*
  single block; different bursts may lie in different blocks. (ii) "length ≥
  W/B always spans blocks" holds only for bursts entirely inside the window; a
  burst cut off at t−W can be shorter than W/B and stay in one block, so such
  cells can contain a handful of queries (e.g. 1 query at B=8). Same-run
  differences from cells with fewer than 5 queries per run are not interpreted.

* **A6 (2026-12-07, query phase; written before any code or run for it).**
  Motivation: every grid above queries at multiples of Q = W/2, so every
  non-aligned query has the same reset phase φ = (t mod W)/W = 1/2, and A3
  showed that the Periodic-Reset loss depends on where changes fall relative
  to the reset. A6 measures recall as a function of φ.
  - *Code change required first:* `windowed_experiment --blocks LIST`
    (default `2,4,8`, so every existing command and output stays identical;
    the regression comparison against the `cabdc85` binary must remain
    IDENTICAL). Alignment is then required only for the listed B.
  - *Runs:* for each B ∈ {2, 4, 8} one invocation with `--blocks B
    --query-interval W/B` (50,000 / 25,000 / 12,500), all 9 scenarios
    (`--scenarios everything`), M ∈ {400, 1600}, the main grid's N, A, W, k,
    alphas, seeds and `--validate`, with per-query logs. Cumulative and
    Periodic-Reset run in every invocation; the B = 8 invocation gives them
    all phases φ ∈ {0, 1/8, …, 7/8}. B = 2 is observed at φ ∈ {0, 1/2}, B = 4
    at φ ∈ {0, 1/4, 1/2, 3/4}.
  - *Consistency checks (must pass, otherwise the run is not used):* at query
    points that are multiples of W/2, every method's per-query values equal
    the official run's per-query logs (same streams and seeds), and Periodic /
    Cumulative values agree across the three invocations; `bound_violations`
    = 0.
  - *Reported:* tie-aware recall per φ, scenario, M and method (mean ± SD over
    the 9 seed-alpha runs, query counts); same-run, same-query difference
    Block − Periodic per φ (mean, SD, min, max, wins/ties/losses).
    **Primary effect size:** the phase-averaged difference, i.e. the mean over
    the phases a B can observe, weighting each phase equally (B = 8: 8 phases;
    B = 4: 4; B = 2: 2). This replaces the single φ = 1/2 number as the size
    of the Block advantage; the φ = 1/2 value is reported next to it.
  - *Expectation E9:* (a) Periodic-Reset recall at non-aligned φ is lowest at
    φ = 1/8 and rises towards φ = 7/8 in every scenario, steeply in switching,
    burst and repeated, mildly in the stationary legacy scenarios (a shorter
    observed span is a smaller sample). (b) Block-based recall does not depend
    on φ (it always covers W); at M = 400, B = 8 (M/B = 50) it stays at the low
    level already seen in RQ2. (c) Hence the phase-averaged Block − Periodic
    gap for M/B ≥ 200 is larger than the φ = 1/2 gap in the scenarios with
    change. (d) highcard at M = 400 keeps Block below Periodic.
  - *Not changed:* methods, merge rules, metrics and all earlier results; the
    main grid's numbers stay the reported φ = 1/2 results. Detection delay is
    not re-analysed.

## Expectations written down beforehand (to be confirmed or refuted)

* E1 `switching`, `burst`: Periodic-Reset loses recall at non-aligned queries
  when hot flows from before the last reset are still in the recent window;
  at aligned queries it should match Block-based.
* E2 `neartie`: all methods lose tie-aware recall/set validity; Bound-Aware
  may or may not beat Naive; certification should be rare.
* E3 `highcard` at low M: Block-based with large B suffers most (M/B counters
  per block polluted by singletons); Bound-Aware may help Naive here.
* E4 `repeated`: similar to `shift` but repeated; Cumulative should be worst.
* E5 Larger W with fixed M lowers accuracy for all methods; shorter
  switching periods / shorter bursts hurt Periodic-Reset more than
  Block-based.

Negative results (e.g. Periodic-Reset equal or better, Bound-Aware worse than
Naive) are reported with the same prominence.

## Limitations of these workloads

All workloads are synthetic. Packet-count windows, not time windows. The
query grid is block-aligned (multiples of Q = 50,000), which is required by
the Block-based methods; Periodic-Reset is evaluated at the same points and
its aligned-only metrics are reported separately.
