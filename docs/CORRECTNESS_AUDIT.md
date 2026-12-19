# Correctness audit

Scope: the code used by the final run
`results/native-container/2026-12-07/20261207T151750Z-dbe7258/` (commit
`dbe7258`). Each item lists what the implementation does, how it was checked,
and the result. "Run evidence" means checks that executed in that run (logs
under the run directory); "tests" are `make test` (13 items, all passed in
`tests/unit_tests.log`, exit code 0). Legacy tests use `assert`, which is
active because the Makefile does not define `NDEBUG`; the new tests use
always-on `CHECK`.

Method of the audit: code reading of every item below, plus the tests and
run-time validation listed. Reading alone is not counted as verification;
each item names the executed check that backs it.

## Items

| # | Item | Implementation | Executed checks | Result |
|---|---|---|---|---|
| 1 | Space-Saving counter replacement | `src/space_saving.cpp` `update()`: unknown ID takes the head of the minimum-count bucket; `error = min`; count becomes `min + 1` | `test_space_saving`: hand cases (e.g. element 3 replaced with `count=2, error=1`), differential test of every prefix incl. ties/evictions/hash collisions, ID 0 and capacity 1; `validate()` checks bucket order, list links, hash index, `Σcount = processed` | pass |
| 2 | Frequency error bounds `c − e ≤ f ≤ c` | `CountEstimate::lower_bound()` | `test_space_saving` asserts the interval for every monitored item and `f ≤ min_count` for every unmonitored item; `test_periodic_reset_space_saving` and the property test check the interval against exact counts at aligned points | pass |
| 3 | Block rotation | `BlockWindowedSpaceSaving::update()`: when the current block holds `W/B` packets the next ring slot is replaced by a fresh summary of `M/B` counters | `test_windowed_space_saving` readiness sequence; `test_windowed_properties`: `ready() == (t ≥ W && t mod (W/B) == 0)` at every packet in 53 random cases (B ∈ {1,2,3,4,8}); `validate()` checks current-block fill and number of initialised blocks | pass |
| 4 | Block expiration | rotation discards the oldest block's summary | property test: every merged candidate has exact window count ≥ 1 (nothing from an expired block survives); `windowed_walkthrough` rebuilds the last-W counts directly from the raw packets (hand-checkable fixture) | pass |
| 5 | Periodic-Reset boundary | `include/periodic_reset_space_saving.hpp`: reset happens before the first packet of the next interval, so a query at `t = nW` covers exactly the last W | `test_periodic_reset_space_saving`: `active_span` and `complete_window()` at every step, interval vs exact counts; property test: `active_span == (t mod W or W)`; run completeness check "periodic: aligned queries are full-window, others partial" (PASS, `analysis/accuracy/completeness.txt`) | pass |
| 6 | Naive block merge | sums the stored counts of blocks that track an ID; missing entries add 0 (no bound guarantee, by design) | property test: Naive score ≤ Bound-Aware upper bound for every candidate, same candidate universe; `test_windowed_space_saving` | pass (design limitation documented, not a bug) |
| 7 | Bound-Aware merge | lower = Σ(c − e) over tracking blocks; upper = Σc + Σ(min count of full blocks not tracking the ID); ranking by interval midpoint; inverted interval throws | `test_windowed_space_saving` randomized differential check for B = 2/4/8; property test for every in-window ID; **run evidence**: every accuracy job ran with `--validate`, which checks every in-window ID's bounds at every query → `bound_violations = 0` in all 1,728 + 2,160 + 3,744 sweep rows. This includes merged candidates with true count 0 (F1); the property test also asserts it | pass |
| 8 | Upper bound of untracked flows | `unseen_upper = Σ` min count over **full** blocks (a non-full block tracks every ID it saw, so contributes 0) | `test_windowed_space_saving` and property test: max exact count of IDs outside the candidate union ≤ `unseen_upper_bound`; run `--validate` | pass |
| 9 | Membership certification | certified iff min lower bound of the returned k > max(upper bound of excluded candidates, unseen upper); strict, so ties are never certified | `test_windowed_space_saving` tie case is not certified; property test: certified ⇒ returned set = exact top-k and k-th count > (k+1)-th; **run evidence**: `--validate` aborts if a certified set is wrong; 44,078 certified queries, all correct (`analysis/supplementary/SUPPLEMENTARY_TABLES.md` §1) | pass |
| 10 | Order certification | position i certified iff its lower bound > max upper bound of all later returned items | property test: certified ⇒ strictly decreasing exact counts; run `--validate` aborts on a wrong certified order | pass |
| 11 | Exact sliding-window ground truth | `include/exact_sliding_window.hpp`: FIFO of the last W IDs + count map | `validate()` rebuilds the map from the FIFO (run with `--validate` at every query); `windowed_walkthrough` recomputes from raw packets | pass |
| 12 | Tie-aware evaluation | `include/topk_metrics.hpp`: mandatory items (> k-th count) plus at most the remaining slots from tied items; duplicates and zero-frequency items never count | `test_topk_metrics`: alternative ties, missing mandatory item, duplicate output, short and long results | pass |
| 13 | Counter budget | Block: constructor requires `M mod B = 0`, each block gets `M/B`; Cumulative and Periodic get `M` | run completeness check "per-block counters × B = M" (PASS); persistent bytes ≈ 128 B/counter for all methods (`analysis/benchmark/persistent_bytes.csv`) | pass |
| 14 | Query alignment | `windowed_experiment` rejects `Q mod (W/B) ≠ 0`; every query calls `ready()` and throws otherwise | property test: off-boundary query throws; run check "block methods: every query covers the full W" and "same query positions for all methods" (PASS). Found issue F3 below | pass after A1 |
| 15 | Random seeds | `workloads::base_seed` = `seed + αᵢ·1000003 + repeat·1009`; static uses base, other legacy scenarios `base XOR golden`, challenging scenarios their own pre-registered constants | `test_workloads`: seed derivation and bit-identical legacy streams vs a frozen copy of the `cabdc85` loop (full N = 2M shape and a small shape); distinct seeds per challenging scenario; **run evidence**: CSV of the new binary vs the `cabdc85` binary, small config and full M = 1600: IDENTICAL on every non-timing column | pass |
| 16 | CSV metrics | per-run means over query points; aligned/non-aligned split; certification fields NaN for non-Bound methods | run completeness checks (9/9 PASS); regression comparison above; aligned/non-aligned split cross-checked against the per-query logs (done ad hoc during the 2026-12-06 review for M=1600, challenging and sensitivity: max difference 1e-16 aligned, 5e-9 all-query; no committed script) | pass, with caveat F7 |

## Findings and fixes

| ID | Finding | Severity / effect on results | Fix |
|---|---|---|---|
| F1 | Bound validation iterated only IDs `1..alphabet`, so it would not check fresh IDs (> alphabet) used by the challenging workloads | validation gap only; legacy results unaffected (all their IDs are ≤ alphabet) | iterate the oracle's IDs, and separately check that a merged candidate absent from the oracle (true count 0) has lower bound 0. An intermediate version of the fix omitted the second check; an earlier run made with it has accuracy outputs identical to the final run |
| F2 | `include/workloads.hpp` as committed in one intermediate version was missing a contiguous block and did not compile. Cause, per the session that made the edit (not verifiable from the repository): a Python string replacement located its anchor `if (scenario == "switching") {` at the first occurrence, inside `describe()`, instead of in the generator, and deleted the text in between | no results were produced with it | restored per the pre-registration (amendment A2); bit-identity of legacy streams verified by test and by CSV comparison |
| F3 | Window sweep W = 200,000 with Q = 50,000 is not aligned to B = 2 blocks (100,000) | would have aborted the run | Q′ = lcm(Q, W/2) = 100,000 for that W only (amendment A1), before any full-scale run |
| F4 | Run manifest could miss the last lines of the `tee`-written host log | integrity metadata only | host log excluded from the manifest |
| F5 | Analysis crashed on single-seed (all-NaN SD) error bars | quick run only | error bars omitted when SD is NaN |
| F6 | Episode classification in `scripts/analyze_accuracy.py` also counted aligned queries as "episode before reset" | an earlier run's `analysis/accuracy/episode_categories.csv` overstated Periodic-Reset recall in that category (83.55 % vs 78.46 % for burst); no other output uses it | rule fixed in the script before the final run; the analysis stage also recomputes the table independently with `scripts/episode_categories.awk` and compares the two (`episode_categories_compare.txt`: MATCH) |
| F7 | Timing columns (`update_ms`, `query_ms`, `runtime_ms`) of the accuracy CSVs come from the original per-packet, interleaved timer and were recorded while 6 jobs ran concurrently | not a correctness bug; these columns must not be used for performance | documented in `RESULTS_ZH.md` (RQ4) and `docs/BENCHMARK_METHODOLOGY.md` ; performance comes from `batch_benchmark` only |
| F8 | Files compressed or packed after a run are not where `MANIFEST.sha256` lists them | `sha256sum -c` reports them missing; content unchanged | in the final run, raw files are packed into `raw.tar.gz` after the run; extract it, then verify (`results/native-container/README.md`) |

Not changed, by design: Naive merge has no frequency-bound guarantee; the
Bound-Aware midpoint can be inflated by the conservative upper bound of blocks
that do not track a flow (the RQ3 mechanism). Both are properties of the
methods, not implementation errors.

## Not covered

* No formal proof; checks are differential/property tests on synthetic streams.
* The Figure 6 / CountSketch code path was only exercised by its unit test
  and a smoke run (`validation/figure6_smoke.log`), not re-audited.
* Block-boundary crossing of bursts was analysed only observationally (amendment A4, `RESULTS_ZH.md` section 7); it is not a correctness check.

## Rechecking the archived data

`make verify-results` verifies the original archive and recomputes membership
correctness from the query logs. Read exact seeds from the raw CSVs. The
[analysis notes](../results/README.md) explain the historical floating-point
conversion and the comparison with the corrected tables.
