# Generated benchmark tables

Rounds per stream (excluding warm-up): 5; batch checksums identical across rounds: PASS; CPUs observed by the benchmark process: [10]

Per-packet vs batch checksums (same queries in both modes): PASS: 3375/3375 pairs with the same checksum; 0 different; batch replays without a per-packet replay: 0; per-packet replays without a batch replay: 0

## Update cost pooled over scenarios and alphas (ns/packet; mean of condition means [min, max])

 total_counters     method                     batch                per-packet
            400     Block2 15.6 [10.5, 19.8] cv~0.8% 27.7 [23.7, 31.5] cv~0.6%
            400     Block4 15.9 [10.7, 20.0] cv~0.7% 27.9 [23.8, 31.7] cv~0.6%
            400     Block8 16.4 [10.9, 21.0] cv~0.7% 28.4 [24.0, 32.3] cv~0.6%
            400 Cumulative  13.2 [7.1, 17.9] cv~0.7% 26.6 [22.3, 30.3] cv~0.6%
            400   Periodic 15.5 [10.5, 19.9] cv~0.8% 27.9 [24.2, 31.3] cv~0.9%
           1600     Block2 15.6 [10.6, 20.1] cv~0.8% 27.9 [23.6, 32.1] cv~0.6%
           1600     Block4 15.6 [10.6, 20.0] cv~0.7% 27.7 [23.6, 31.7] cv~0.6%
           1600     Block8 16.1 [10.7, 20.6] cv~0.7% 28.0 [23.8, 32.1] cv~0.6%
           1600 Cumulative  13.9 [9.0, 18.7] cv~0.8% 27.5 [23.2, 31.7] cv~0.8%
           1600   Periodic 16.1 [10.6, 20.9] cv~0.8% 28.6 [24.1, 32.9] cv~1.0%
           6400     Block2 15.9 [10.8, 21.6] cv~0.6% 28.3 [23.9, 33.8] cv~0.6%
           6400     Block4 16.0 [10.8, 20.5] cv~0.6% 28.2 [23.9, 32.6] cv~0.4%
           6400     Block8 16.1 [11.1, 20.4] cv~0.6% 28.1 [24.1, 32.1] cv~0.4%
           6400 Cumulative  13.8 [6.8, 21.1] cv~0.9% 28.2 [22.3, 35.2] cv~0.8%
           6400   Periodic 15.9 [10.8, 23.2] cv~0.8% 28.9 [24.5, 35.6] cv~1.1%

## Timer overhead (per-packet minus batch)

 total_counters     method   n  overhead_ns_median  ratio_median
            400     Block2 225              11.883         1.787
            400     Block4 225              11.883         1.774
            400     Block8 225              11.870         1.747
            400 Cumulative 225              13.161         2.079
            400   Periodic 225              12.209         1.848
           1600     Block2 225              12.120         1.839
           1600     Block4 225              11.930         1.794
           1600     Block8 225              11.783         1.732
           1600 Cumulative 225              13.579         2.041
           1600   Periodic 225              12.373         1.840
           6400     Block2 225              12.369         1.856
           6400     Block4 225              12.073         1.838
           6400     Block8 225              11.924         1.779
           6400 Cumulative 225              14.119         2.086
           6400   Periodic 225              12.942         1.950

## Execution-order residual (% of config mean) by position

timer_mode  order_position  size   mean  median
     batch               1   405  0.029  -0.006
     batch               2   270 -0.076  -0.122
     batch               3   405 -0.056  -0.101
     batch               4   270 -0.098  -0.095
     batch               5   405  0.061   0.011
     batch               6   270  0.007   0.014
     batch               7   405  0.033  -0.006
     batch               8   270  0.040  -0.027
     batch               9   405 -0.005  -0.082
     batch              10   270  0.034  -0.008
per-packet               1   270 -0.047  -0.093
per-packet               2   405 -0.010  -0.049
per-packet               3   270  0.041  -0.041
per-packet               4   405 -0.035  -0.116
per-packet               5   270  0.012  -0.049
per-packet               6   405 -0.060  -0.086
per-packet               7   270 -0.003  -0.089
per-packet               8   405  0.015  -0.036
per-packet               9   270  0.041  -0.031
per-packet              10   405  0.061  -0.099

## Query latency pooled over all scenarios (µs)

 total_counters     method  blocks         op  n_samples  mean_us  median_us   p95_us   p99_us
            400     Block2       2      bound       8775   44.265     43.798   52.623   57.777
            400     Block2       2 merge_rank       8775   42.840     42.105   50.160   53.178
            400     Block2       2      naive       8775   31.144     30.490   36.865   38.915
            400     Block4       4      bound       8775   48.326     46.802   62.305   65.149
            400     Block4       4 merge_rank       8775   44.296     43.876   55.887   58.422
            400     Block4       4      naive       8775   27.083     27.237   33.565   35.882
            400     Block8       8      bound       8775   51.044     49.326   69.652   74.415
            400     Block8       8 merge_rank       8775   47.132     45.767   64.095   67.709
            400     Block8       8      naive       8775   24.450     24.339   33.232   35.675
            400 Cumulative       0       topk       8775   14.162     14.060   15.718   16.680
            400   Periodic       0       topk       8775   14.171     14.546   16.090   17.024
           1600     Block2       2      bound       8775  164.290    196.611  227.204  236.865
           1600     Block2       2 merge_rank       8775  152.146    184.213  209.366  219.537
           1600     Block2       2      naive       8775  107.909    130.171  150.679  160.248
           1600     Block4       4      bound       8775  181.789    204.403  246.800  254.602
           1600     Block4       4 merge_rank       8775  166.507    184.564  222.398  230.162
           1600     Block4       4      naive       8775  101.834    113.618  132.924  137.271
           1600     Block8       8      bound       8775  201.967    203.847  273.556  284.906
           1600     Block8       8 merge_rank       8775  187.872    187.574  254.004  264.692
           1600     Block8       8      naive       8775   97.455    100.819  125.679  130.842
           1600 Cumulative       0       topk       8775   63.328     66.793   72.871   76.126
           1600   Periodic       0       topk       8775   50.578     63.231   74.330   77.581
           6400     Block2       2      bound       8775  486.115    379.101  898.822  921.594
           6400     Block2       2 merge_rank       8775  456.879    362.842  847.968  889.927
           6400     Block2       2      naive       8775  319.891    257.353  599.875  621.832
           6400     Block4       4      bound       8775  545.433    501.857  933.761  972.462
           6400     Block4       4 merge_rank       8775  523.068    483.687  912.723  958.872
           6400     Block4       4      naive       8775  326.482    304.896  562.427  589.950
           6400     Block8       8      bound       8775  637.142    679.924 1054.831 1115.688
           6400     Block8       8 merge_rank       8775  610.951    637.675 1012.340 1078.863
           6400     Block8       8      naive       8775  332.445    357.506  527.738  568.118
           6400 Cumulative       0       topk       8775  220.097    268.283  331.464  341.867
           6400   Periodic       0       topk       8775  143.470     99.620  327.733  341.375

## Bound-Aware query decomposition (µs; cert+select = bound - merge_rank)

 total_counters method    n  merge_rank_median_us  bound_median_us  naive_median_us  cert_select_median_us  bound_minus_naive_median_us  bound_over_naive_median
            400 Block2 8775                42.105           43.798           30.490                  1.706                       13.707                    1.456
            400 Block4 8775                43.876           46.802           27.237                  2.998                       20.386                    1.794
            400 Block8 8775                45.767           49.326           24.339                  2.899                       25.409                    2.102
           1600 Block2 8775               184.213          196.611          130.171                 13.485                       63.855                    1.544
           1600 Block4 8775               184.564          204.403          113.618                 18.677                       90.839                    1.795
           1600 Block8 8775               187.574          203.847          100.819                 16.463                      105.251                    2.088
           6400 Block2 8775               362.842          379.101          257.353                 24.674                      129.137                    1.505
           6400 Block4 8775               483.687          501.857          304.896                 13.634                      204.286                    1.671
           6400 Block8 8775               637.675          679.924          357.506                 34.077                      327.290                    1.905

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
    Block2       2             400             51576             11412            11620                208
    Block4       4             400             51864             11572            11572                  0
    Block8       8             400             52440             11392            11628                236
Cumulative       0             400             51336             11452            11644                192
  Periodic       0             400             51336             11612            11820                208
    Block2       2            1600            205176             11524            11684                160
    Block4       4            1600            205464             11540            11744                204
    Block8       8            1600            206040             11532            11532                  0
Cumulative       0            1600            204936             11596            11596                  0
  Periodic       0            1600            204936             11600            11600                  0
    Block2       2            6400            819576             11540            13324               1784
    Block4       4            6400            819864             11540            12868               1328
    Block8       8            6400            820440             11608            12728               1120
Cumulative       0            6400            819336             11504            12144                640
  Periodic       0            6400            819336             11476            12324                848

## Original instrumented vs independent replay (ns/packet)

scenario  total_counters bench_method  n_seed_alpha  instrumented_ns  independent_per_packet_ns  independent_batch_ns  instrumented_over_batch
   shift            1600       Block2             9           27.811                     26.845                14.565                    1.909
   shift            1600       Block4             9           27.280                     26.800                14.737                    1.851
   shift            1600       Block8             9           26.827                     27.237                15.257                    1.758
   shift            1600   Cumulative             9           29.368                     26.491                12.549                    2.340
   shift            1600     Periodic             9           25.812                     27.766                14.970                    1.724
  static            1600       Block2             9           27.886                     27.246                14.856                    1.877
  static            1600       Block4             9           27.214                     27.093                14.912                    1.825
  static            1600       Block8             9           26.780                     27.468                15.381                    1.741
  static            1600   Cumulative             9           28.745                     26.506                12.630                    2.276
  static            1600     Periodic             9           25.447                     27.806                15.089                    1.686

## Same-stream paired update cost, batch (% vs reference; mean [min, max] over scenario x alpha x seed pairs per M)

 total_counters   method  reference  n_pairs  mean_pct  min_pct  max_pct
            400 Periodic Cumulative       45    19.291    8.772   51.403
           1600 Periodic Cumulative       45    15.845    6.418   25.649
           6400 Periodic Cumulative       45    17.129    6.338   62.323
            400   Block2 Cumulative       45    19.882    4.301   50.290
           1600   Block2 Cumulative       45    12.971    2.030   22.197
           6400   Block2 Cumulative       45    17.658    2.094   61.531
            400   Block4 Cumulative       45    22.126    0.757   54.079
           1600   Block4 Cumulative       45    13.469   -4.893   22.432
           6400   Block4 Cumulative       45    18.677   -3.640   64.918
            400   Block8 Cumulative       45    26.293   -0.528   58.061
           1600   Block8 Cumulative       45    16.708   -8.954   29.634
           6400   Block8 Cumulative       45    19.954   -9.484   65.518
            400   Block2   Periodic       45     0.419   -4.161    5.456
           1600   Block2   Periodic       45    -2.507   -8.952    2.783
           6400   Block2   Periodic       45     0.457   -7.460    7.500
            400   Block4   Periodic       45     2.228   -7.369    8.775
           1600   Block4   Periodic       45    -2.083  -14.517    7.015
           6400   Block4   Periodic       45     1.257  -11.837   10.894
            400   Block8   Periodic       45     5.734   -8.954   18.911
           1600   Block8   Periodic       45     0.693  -18.834   14.499
           6400   Block8   Periodic       45     2.367  -17.716   15.651

## Median query time / batch update time of one query interval (%)

 total_counters     method         op  median_us  query_interval  update_us_per_interval  query_over_update_pct
            400     Block2      bound     43.798           50000                 779.047                  5.622
            400     Block2 merge_rank     42.105           50000                 779.047                  5.405
            400     Block2      naive     30.490           50000                 779.047                  3.914
            400     Block4      bound     46.802           50000                 792.917                  5.903
            400     Block4 merge_rank     43.876           50000                 792.917                  5.533
            400     Block4      naive     27.237           50000                 792.917                  3.435
            400     Block8      bound     49.326           50000                 818.436                  6.027
            400     Block8 merge_rank     45.767           50000                 818.436                  5.592
            400     Block8      naive     24.339           50000                 818.436                  2.974
            400 Cumulative       topk     14.060           50000                 660.401                  2.129
            400   Periodic       topk     14.546           50000                 777.470                  1.871
           1600     Block2      bound    196.611           50000                 781.349                 25.163
           1600     Block2 merge_rank    184.213           50000                 781.349                 23.576
           1600     Block2      naive    130.171           50000                 781.349                 16.660
           1600     Block4      bound    204.403           50000                 782.316                 26.128
           1600     Block4 merge_rank    184.564           50000                 782.316                 23.592
           1600     Block4      naive    113.618           50000                 782.316                 14.523
           1600     Block8      bound    203.847           50000                 803.024                 25.385
           1600     Block8 merge_rank    187.574           50000                 803.024                 23.358
           1600     Block8      naive    100.819           50000                 803.024                 12.555
           1600 Cumulative       topk     66.793           50000                 693.990                  9.624
           1600   Periodic       topk     63.231           50000                 804.462                  7.860
           6400     Block2      bound    379.101           50000                 792.596                 47.830
           6400     Block2 merge_rank    362.842           50000                 792.596                 45.779
           6400     Block2      naive    257.353           50000                 792.596                 32.470
           6400     Block4      bound    501.857           50000                 797.625                 62.919
           6400     Block4 merge_rank    483.687           50000                 797.625                 60.641
           6400     Block4      naive    304.896           50000                 797.625                 38.225
           6400     Block8      bound    679.924           50000                 803.086                 84.664
           6400     Block8 merge_rank    637.675           50000                 803.086                 79.403
           6400     Block8      naive    357.506           50000                 803.086                 44.517
           6400 Cumulative       topk    268.283           50000                 691.258                 38.811
           6400   Periodic       topk     99.620           50000                 793.290                 12.558
