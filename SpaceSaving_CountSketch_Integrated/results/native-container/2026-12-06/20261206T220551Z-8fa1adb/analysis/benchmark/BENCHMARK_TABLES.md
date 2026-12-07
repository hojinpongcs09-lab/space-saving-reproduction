# Generated benchmark tables

Rounds per stream (excluding warm-up): 5; batch checksums identical across rounds: PASS; CPUs observed by the benchmark process: [10]

Per-packet replays with the same checksum as the batch replay (same queries executed; if 0, the run predates this and per-packet minus batch also contains the effect of queries on later updates): 3375/3375

## Update cost pooled over scenarios and alphas (ns/packet; mean of condition means [min, max])

 total_counters     method                     batch                per-packet
            400     Block2 16.2 [10.9, 20.8] cv~0.9% 28.5 [24.1, 32.5] cv~0.7%
            400     Block4 16.6 [11.1, 21.3] cv~1.0% 28.8 [24.5, 33.0] cv~0.7%
            400     Block8 17.1 [11.3, 22.2] cv~0.9% 29.4 [24.5, 33.7] cv~0.8%
            400 Cumulative  13.9 [7.3, 19.0] cv~1.1% 27.4 [22.6, 31.3] cv~0.7%
            400   Periodic 15.7 [10.6, 20.1] cv~1.0% 28.4 [24.3, 32.1] cv~1.2%
           1600     Block2 16.2 [10.9, 20.8] cv~1.0% 28.7 [24.2, 33.0] cv~0.8%
           1600     Block4 16.3 [11.1, 20.8] cv~0.9% 28.5 [24.4, 32.4] cv~0.8%
           1600     Block8 16.8 [11.1, 21.6] cv~1.0% 28.9 [24.5, 33.1] cv~0.8%
           1600 Cumulative  14.5 [9.3, 19.9] cv~1.0% 28.3 [23.9, 32.8] cv~0.9%
           1600   Periodic 16.2 [10.8, 21.4] cv~1.0% 29.3 [24.7, 33.9] cv~1.2%
           6400     Block2 16.4 [11.2, 22.7] cv~0.8% 29.1 [24.5, 35.2] cv~0.7%
           6400     Block4 16.5 [11.3, 21.7] cv~0.9% 29.0 [24.6, 34.0] cv~0.8%
           6400     Block8 16.6 [11.4, 21.4] cv~0.8% 29.0 [24.7, 33.4] cv~0.7%
           6400 Cumulative  14.3 [6.9, 22.4] cv~1.2% 28.8 [22.6, 36.4] cv~0.8%
           6400   Periodic 15.9 [11.0, 23.6] cv~1.1% 29.3 [24.9, 36.8] cv~1.2%

## Timer overhead (per-packet minus batch)

 total_counters     method   n  overhead_ns_median  ratio_median
            400     Block2 225              12.166         1.798
            400     Block4 225              12.133         1.769
            400     Block8 225              12.080         1.728
            400 Cumulative 225              13.284         2.053
            400   Periodic 225              12.715         1.869
           1600     Block2 225              12.372         1.828
           1600     Block4 225              12.132         1.797
           1600     Block8 225              11.999         1.711
           1600 Cumulative 225              13.806         2.016
           1600   Periodic 225              12.924         1.876
           6400     Block2 225              12.614         1.846
           6400     Block4 225              12.453         1.837
           6400     Block8 225              12.224         1.784
           6400 Cumulative 225              14.308         2.067
           6400   Periodic 225              13.397         1.977

## Execution-order residual (% of config mean) by position

timer_mode  order_position  size   mean  median
     batch               1   405  0.119  -0.061
     batch               2   270  0.077   0.053
     batch               3   405 -0.028  -0.126
     batch               4   270 -0.030  -0.026
     batch               5   405 -0.125  -0.190
     batch               6   270  0.070   0.023
     batch               7   405 -0.041  -0.062
     batch               8   270  0.022  -0.080
     batch               9   405  0.016  -0.034
     batch              10   270 -0.051  -0.119
per-packet               1   270 -0.043   0.009
per-packet               2   405  0.011  -0.111
per-packet               3   270 -0.001  -0.022
per-packet               4   405 -0.016  -0.129
per-packet               5   270 -0.011  -0.024
per-packet               6   405 -0.033  -0.174
per-packet               7   270  0.004  -0.037
per-packet               8   405 -0.024  -0.092
per-packet               9   270  0.061   0.024
per-packet              10   405  0.056  -0.023

## Query latency pooled over all scenarios (µs)

 total_counters     method  blocks         op  n_samples  mean_us  median_us   p95_us   p99_us
            400     Block2       2      bound       8775   45.300     44.966   54.226   58.173
            400     Block2       2 merge_rank       8775   43.595     43.002   51.377   54.407
            400     Block2       2      naive       8775   31.927     31.270   37.655   39.869
            400     Block4       4      bound       8775   48.534     47.663   62.837   65.796
            400     Block4       4 merge_rank       8775   45.416     44.433   57.172   59.854
            400     Block4       4      naive       8775   27.956     27.571   35.318   37.220
            400     Block8       8      bound       8775   51.048     47.975   71.353   76.247
            400     Block8       8 merge_rank       8775   48.521     46.664   64.640   68.497
            400     Block8       8      naive       8775   25.493     25.334   33.634   35.820
            400 Cumulative       0       topk       8775   14.427     14.286   16.054   18.323
            400   Periodic       0       topk       8775   14.312     14.686   16.360   17.653
           1600     Block2       2      bound       8775  167.297    200.795  232.410  244.929
           1600     Block2       2 merge_rank       8775  157.047    189.215  218.973  230.020
           1600     Block2       2      naive       8775  111.238    133.636  157.647  167.522
           1600     Block4       4      bound       8775  185.733    208.520  252.703  263.044
           1600     Block4       4 merge_rank       8775  170.626    189.922  227.577  237.193
           1600     Block4       4      naive       8775  104.836    117.056  136.764  142.858
           1600     Block8       8      bound       8775  206.193    208.093  279.474  294.025
           1600     Block8       8 merge_rank       8775  192.493    191.956  260.107  273.084
           1600     Block8       8      naive       8775  100.503    103.752  129.497  135.821
           1600 Cumulative       0       topk       8775   64.019     67.415   73.750   78.380
           1600   Periodic       0       topk       8775   51.115     63.761   75.008   79.163
           6400     Block2       2      bound       8775  496.541    390.025  918.808  947.002
           6400     Block2       2 merge_rank       8775  467.289    377.171  867.716  911.152
           6400     Block2       2      naive       8775  329.038    265.940  620.163  647.046
           6400     Block4       4      bound       8775  556.797    514.738  953.814  996.752
           6400     Block4       4 merge_rank       8775  536.980    497.632  939.412  982.680
           6400     Block4       4      naive       8775  335.612    314.600  578.035  609.252
           6400     Block8       8      bound       8775  650.990    698.489 1073.891 1139.903
           6400     Block8       8 merge_rank       8775  624.600    652.651 1030.730 1108.282
           6400     Block8       8      naive       8775  342.643    370.586  547.131  593.197
           6400 Cumulative       0       topk       8775  221.545    268.205  335.101  347.578
           6400   Periodic       0       topk       8775  144.276    101.238  328.516  341.806

## Bound-Aware query decomposition (µs; cert+select = bound - merge_rank)

 total_counters method    n  merge_rank_median_us  bound_median_us  naive_median_us  cert_select_median_us  bound_minus_naive_median_us  bound_over_naive_median
            400 Block2 8775                43.002           44.966           31.270                  1.571                       13.862                    1.447
            400 Block4 8775                44.433           47.663           27.571                  2.754                       20.068                    1.751
            400 Block8 8775                46.664           47.975           25.334                  2.385                       24.022                    2.022
           1600 Block2 8775               189.215          200.795          133.636                 11.967                       63.184                    1.529
           1600 Block4 8775               189.922          208.520          117.056                 18.497                       91.672                    1.784
           1600 Block8 8775               191.956          208.093          103.752                 15.785                      106.514                    2.069
           6400 Block2 8775               377.171          390.025          265.940                 22.292                      131.332                    1.495
           6400 Block4 8775               497.632          514.738          314.600                  8.542                      207.883                    1.659
           6400 Block8 8775               652.651          698.489          370.586                 31.294                      331.165                    1.889

## Persistent bytes

 total_counters     method    min    max  bytes_per_counter
            400     Block2  51576  51576            128.940
            400     Block4  51864  51864            129.660
            400     Block8  52440  52440            131.100
            400 Cumulative  51336  51336            128.340
            400   Periodic  51336  51336            128.340
           1600     Block2 205176 205176            128.235
           1600     Block4 205464 205464            128.415
           1600     Block8 206040 206040            128.775
           1600 Cumulative 204936 204936            128.085
           1600   Periodic 204936 204936            128.085
           6400     Block2 819576 819576            128.059
           6400     Block4 819864 819864            128.104
           6400     Block8 820440 820440            128.194
           6400 Cumulative 819336 819336            128.021
           6400   Periodic 819336 819336            128.021

## Peak RSS probe (one process per method)

    method  blocks  total_counters  persistent_bytes  maxrss_kb_before  maxrss_kb_after  peak_rss_delta_kb
    Block2       2             400             51576             11552            11552                  0
    Block4       4             400             51864             11468            11660                192
    Block8       8             400             52440             11544            11544                  0
Cumulative       0             400             51336             11572            11572                  0
  Periodic       0             400             51336             11604            11604                  0
    Block2       2            1600            205176             11508            11668                160
    Block4       4            1600            205464             11564            11772                208
    Block8       8            1600            206040             11508            11508                  0
Cumulative       0            1600            204936             11356            11564                208
  Periodic       0            1600            204936             11508            11508                  0
    Block2       2            6400            819576             11536            13104               1568
    Block4       4            6400            819864             11552            12672               1120
    Block8       8            6400            820440             11548            12668               1120
Cumulative       0            6400            819336             11536            12176                640
  Periodic       0            6400            819336             11576            12216                640

## Original instrumented vs independent replay (ns/packet)

scenario  total_counters bench_method  n_seed_alpha  instrumented_ns  independent_per_packet_ns  independent_batch_ns  instrumented_over_batch
   shift            1600       Block2             9           28.336                     27.661                15.036                    1.885
   shift            1600       Block4             9           27.809                     27.650                15.276                    1.820
   shift            1600       Block8             9           27.469                     28.113                15.838                    1.734
   shift            1600   Cumulative             9           30.028                     27.203                12.985                    2.313
   shift            1600     Periodic             9           26.351                     28.379                15.010                    1.756
  static            1600       Block2             9           28.424                     28.072                15.402                    1.845
  static            1600       Block4             9           27.756                     27.908                15.499                    1.791
  static            1600       Block8             9           27.296                     28.435                16.068                    1.699
  static            1600   Cumulative             9           29.406                     27.367                13.161                    2.234
  static            1600     Periodic             9           25.942                     28.529                15.245                    1.702
