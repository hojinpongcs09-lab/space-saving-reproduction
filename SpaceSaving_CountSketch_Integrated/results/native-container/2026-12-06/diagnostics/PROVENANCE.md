# Provenance of `diagnostics/`

These files were **not** produced by `container/run_experiments.sh`. They were
generated after the official run `../20261206T170536Z-35a53fc/` (commit
`35a53fc`), inside the restricted development container (`container/dev.sh`;
non-root, no capabilities, CPUs 0–7, outbound network enabled), and committed
in `d42f56b` (2026-12-06T17:38:52Z).

* `merge_error_diagnostic.csv`, `merge_error_diagnostic_summary.csv`:
  `build/merge_error_diagnostic` (`src/merge_error_diagnostic.cpp`), an
  accuracy-only, deterministic program that regenerates the same streams and
  seeds as the experiments (no timing).
* `SUPPLEMENTARY_TABLES.md` and the other CSVs: `scripts/supplementary_analysis.py`,
  reading the official run directory read-only plus the diagnostic CSV.

Commands (from `SpaceSaving_CountSketch_Integrated/`, see README):

```sh
make build/merge_error_diagnostic
./build/merge_error_diagnostic results/native-container/2026-12-06/diagnostics/merge_error_diagnostic.csv
python3 scripts/supplementary_analysis.py --run-dir results/native-container/2026-12-06/20261206T170536Z-35a53fc \
  --diagnostic results/native-container/2026-12-06/diagnostics/merge_error_diagnostic.csv \
  --out results/native-container/2026-12-06/diagnostics
```

Limitation: unlike the official run, the exact source state, compiler log and
environment were not recorded at generation time. The source files below are
the versions committed in `d42f56b`; that they are identical to what produced
these outputs is assumed, not recorded. Because the computation is
deterministic, it can be checked by rerunning the commands above in the
`bench`/`dev` image and comparing the output checksums below.

## SHA-256 of the generating sources (as committed in d42f56b)

```
1c34dff0c4586acccb3645356af71fb14265a0b6e69cafc0f5af8f0f9a0498a2  src/merge_error_diagnostic.cpp
80822079a57e0497943e81365bc24589f7231c4b2e3ba59682af185d7632f2c9  src/windowed_space_saving.cpp
9bf83c735a128bef34519ad73c450c0895a9707a7abfc2406668ff45e6ccc475  src/space_saving.cpp
b24fddd521a04366e137fb6ac65534ac3405fe4623bb84f6875022204a7d9639  include/workloads.hpp
82effe5a823e027d7fc4f200ea50b8c674a5f2942776d8e185a9dfdcf9b6e42c  include/windowed_space_saving.hpp
0445bf0af72500fcfdfabae79da09410fed429fe0e42fdf1071d450a60d8c13a  include/exact_sliding_window.hpp
a0030d5e44d8a4b2e9febdd7e1c2846f8201c583e50dbc3735ef4ac124c54c2b  include/space_saving.hpp
007f7a8de7a9b1dd2be8e49018e6dfd08b2dbad9014af7933915bdf20d93c353  scripts/supplementary_analysis.py
```

## SHA-256 of the outputs

```
8fd770acfec6ebdd7f1c4b756ea7001010a2f3fd2db70ae07e72d08ec7179a69  best_block_count.csv
7764f2f50f70f37307abdbc69b99554be2b15763c176f36447c71f214c70271c  certification_vs_recall.csv
f360cb0993137f71dc3d52ad1f0b486bb83c9177f7e0e89b8982140108ed4066  merge_error_diagnostic.csv
886c9afe53b0e9e81a89b90a532f0b3852ea0dfda19cfaab356fc5c5e7c02122  merge_error_diagnostic_summary.csv
cdc75750b91af98e8c5aa3b896a5913cb3487d3c9d94b134d5e11e436fdc79b8  paired_block_minus_periodic_all_B.csv
c823326d225f8e65bb930a320a17476f9419e3970e8432d56b88ca4dc0f69759  SUPPLEMENTARY_TABLES.md
```

## Added 2026-12-07: `episode_categories_corrected.csv`

Generated on the host (no project code executed) with `awk` and
`scripts/episode_categories.awk` from the official run's committed
`challenging/queries_M*.csv.gz` and `challenging/episodes_M*.csv`, read-only;
command in the script header. It replaces, for interpretation, the run's
`analysis/accuracy/episode_categories.csv`, which was produced with an earlier
classification rule that also counted aligned queries as "episode before reset"
(that file is kept unchanged). `scripts/analyze_accuracy.py` now uses the same
rule as the awk script; regenerating with it in the container should give the
same numbers (not yet rerun).

```
a3a502edb825fcb000f11f5951548b8ba4d6742b403be26987af389802110590  episode_categories_corrected.csv
5c2129d9fef9a9b4e0d173be8eb1447ac6f40a292edd0d960d7e27a08cc6fc41  scripts/episode_categories.awk
```
