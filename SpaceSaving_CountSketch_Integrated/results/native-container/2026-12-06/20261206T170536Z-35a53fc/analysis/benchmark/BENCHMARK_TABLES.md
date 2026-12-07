# Generated benchmark tables

Rounds per stream (excluding warm-up): 5; batch checksums identical across rounds: PASS; CPUs observed by the benchmark process: [10]

## Update cost pooled over scenarios and alphas (ns/packet; mean of condition means [min, max])

 total_counters     method                     batch                per-packet
            400     Block2 15.8 [10.6, 20.0] cv~1.1% 28.2 [24.1, 31.8] cv~0.8%
            400     Block4 16.1 [10.9, 20.5] cv~1.0% 28.5 [24.3, 32.3] cv~0.8%
            400     Block8 16.7 [11.0, 21.4] cv~1.2% 29.1 [24.6, 32.9] cv~0.9%
            400 Cumulative  13.5 [7.3, 18.4] cv~1.1% 27.1 [22.6, 31.3] cv~0.9%
            400   Periodic 16.0 [10.8, 20.6] cv~1.0% 28.4 [24.7, 32.4] cv~1.2%
           1600     Block2 15.9 [10.7, 20.1] cv~1.0% 28.4 [24.0, 32.3] cv~1.0%
           1600     Block4 15.9 [10.8, 20.0] cv~0.9% 28.2 [24.1, 31.9] cv~0.9%
           1600     Block8 16.3 [10.9, 20.6] cv~1.0% 28.6 [24.2, 32.2] cv~0.8%
           1600 Cumulative  14.2 [9.3, 19.3] cv~1.2% 28.2 [23.6, 32.9] cv~0.9%
           1600   Periodic 16.5 [10.9, 21.5] cv~1.1% 29.3 [24.6, 34.0] cv~1.2%
           6400     Block2 16.1 [10.9, 21.9] cv~1.0% 28.9 [24.4, 34.8] cv~0.7%
           6400     Block4 16.2 [11.1, 21.0] cv~1.1% 28.9 [24.5, 33.6] cv~0.8%
           6400     Block8 16.3 [11.1, 20.6] cv~0.9% 28.7 [24.5, 32.6] cv~0.9%
           6400 Cumulative  14.1 [6.9, 21.8] cv~1.3% 28.8 [22.4, 36.5] cv~1.2%
           6400   Periodic 16.3 [11.0, 23.8] cv~1.2% 29.6 [25.1, 36.7] cv~1.2%

## Timer overhead (per-packet minus batch)

 total_counters     method   n  overhead_ns_median  ratio_median
            400     Block2 225              12.276         1.805
            400     Block4 225              12.334         1.792
            400     Block8 225              12.182         1.748
            400 Cumulative 225              13.450         2.088
            400   Periodic 225              12.382         1.830
           1600     Block2 225              12.382         1.835
           1600     Block4 225              12.261         1.792
           1600     Block8 225              12.058         1.738
           1600 Cumulative 225              13.994         2.043
           1600   Periodic 225              12.667         1.804
           6400     Block2 225              12.748         1.857
           6400     Block4 225              12.521         1.833
           6400     Block8 225              12.289         1.785
           6400 Cumulative 225              14.605         2.082
           6400   Periodic 225              13.233         1.919

## Execution-order residual (% of config mean) by position

timer_mode  order_position  size   mean  median
     batch               1   405 -0.043  -0.087
     batch               2   270  0.072  -0.072
     batch               3   405 -0.049  -0.084
     batch               4   270  0.097   0.050
     batch               5   405  0.041  -0.078
     batch               6   270 -0.009  -0.101
     batch               7   405  0.123   0.120
     batch               8   270 -0.027  -0.060
     batch               9   405 -0.030  -0.133
     batch              10   270 -0.195  -0.235
per-packet               1   270 -0.130  -0.118
per-packet               2   405 -0.098  -0.135
per-packet               3   270  0.210   0.034
per-packet               4   405  0.010  -0.042
per-packet               5   270  0.048  -0.028
per-packet               6   405 -0.006  -0.046
per-packet               7   270 -0.007  -0.003
per-packet               8   405  0.039   0.033
per-packet               9   270 -0.056  -0.069
per-packet              10   405  0.011  -0.070

## Query latency pooled over all scenarios (µs)

 total_counters     method  blocks         op  n_samples  mean_us  median_us   p95_us   p99_us
            400     Block2       2      bound       8775   45.615     45.031   54.610   59.999
            400     Block2       2 merge_rank       8775   44.066     43.296   51.235   54.946
            400     Block2       2      naive       8775   31.963     31.375   37.633   40.050
            400     Block4       4      bound       8775   49.419     49.338   63.575   69.210
            400     Block4       4 merge_rank       8775   45.674     44.830   57.237   61.481
            400     Block4       4      naive       8775   27.980     27.786   35.232   37.849
            400     Block8       8      bound       8775   51.499     48.575   71.938   77.507
            400     Block8       8 merge_rank       8775   48.968     47.133   64.911   69.592
            400     Block8       8      naive       8775   25.754     25.601   34.128   36.779
            400 Cumulative       0       topk       8775   14.445     14.298   16.116   17.641
            400   Periodic       0       topk       8775   14.438     14.781   16.521   17.756
           1600     Block2       2      bound       8775  167.525    200.300  232.481  244.230
           1600     Block2       2 merge_rank       8775  157.256    189.592  216.616  226.998
           1600     Block2       2      naive       8775  111.274    133.436  155.957  165.328
           1600     Block4       4      bound       8775  186.495    209.657  252.404  264.936
           1600     Block4       4 merge_rank       8775  170.926    190.193  226.806  236.284
           1600     Block4       4      naive       8775  104.721    116.936  135.916  143.752
           1600     Block8       8      bound       8775  204.498    208.391  279.201  293.476
           1600     Block8       8 merge_rank       8775  193.601    192.582  259.748  272.784
           1600     Block8       8      naive       8775  101.609    104.146  128.232  136.470
           1600 Cumulative       0       topk       8775   64.259     67.779   73.831   78.013
           1600   Periodic       0       topk       8775   51.471     64.148   75.741   79.450
           6400     Block2       2      bound       8775  499.243    388.231  922.213  945.033
           6400     Block2       2 merge_rank       8775  469.924    374.325  870.242  915.419
           6400     Block2       2      naive       8775  329.299    263.855  617.678  642.877
           6400     Block4       4      bound       8775  559.822    515.714  956.757 1005.491
           6400     Block4       4 merge_rank       8775  537.898    498.292  935.703  983.197
           6400     Block4       4      naive       8775  335.397    311.456  576.664  611.506
           6400     Block8       8      bound       8775  655.106    703.917 1082.219 1144.928
           6400     Block8       8 merge_rank       8775  624.953    656.400 1031.035 1110.008
           6400     Block8       8      naive       8775  341.019    369.749  541.483  590.827
           6400 Cumulative       0       topk       8775  223.817    272.941  336.097  346.156
           6400   Periodic       0       topk       8775  145.770    102.149  330.589  343.084

## Bound-Aware query decomposition (µs; cert+select = bound - merge_rank)

 total_counters method    n  merge_rank_median_us  bound_median_us  naive_median_us  cert_select_median_us  bound_minus_naive_median_us  bound_over_naive_median
            400 Block2 8775                43.296           45.031           31.375                  1.691                       14.119                    1.460
            400 Block4 8775                44.830           49.338           27.786                  2.931                       20.972                    1.775
            400 Block8 8775                47.133           48.575           25.601                  2.491                       24.246                    2.025
           1600 Block2 8775               189.592          200.300          133.436                  9.592                       64.223                    1.515
           1600 Block4 8775               190.193          209.657          116.936                 19.259                       92.982                    1.794
           1600 Block8 8775               192.582          208.391          104.146                 13.712                      106.965                    2.045
           6400 Block2 8775               374.325          388.231          263.855                 22.743                      131.685                    1.501
           6400 Block4 8775               498.292          515.714          311.456                  9.153                      209.086                    1.665
           6400 Block8 8775               656.400          703.917          369.749                 39.300                      336.678                    1.903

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
    Block2       2             400             51576             11492            11492                  0
    Block4       4             400             51864             11548            11548                  0
    Block8       8             400             52440             11476            11684                208
Cumulative       0             400             51336             11408            11616                208
  Periodic       0             400             51336             11548            11548                  0
    Block2       2            1600            205176             11604            11764                160
    Block4       4            1600            205464             11504            11504                  0
    Block8       8            1600            206040             11600            11600                  0
Cumulative       0            1600            204936             11632            11632                  0
  Periodic       0            1600            204936             11508            11508                  0
    Block2       2            6400            819576             11500            13276               1776
    Block4       4            6400            819864             11492            12804               1312
    Block8       8            6400            820440             11536            12656               1120
Cumulative       0            6400            819336             11360            12200                840
  Periodic       0            6400            819336             11564            12204                640

## Original instrumented vs independent replay (ns/packet)

scenario  total_counters bench_method  n_seed_alpha  instrumented_ns  independent_per_packet_ns  independent_batch_ns  instrumented_over_batch
   shift            1600       Block2             9           28.453                     27.415                14.784                    1.925
   shift            1600       Block4             9           27.903                     27.410                15.037                    1.856
   shift            1600       Block8             9           27.467                     27.748                15.382                    1.786
   shift            1600   Cumulative             9           29.920                     27.175                12.874                    2.324
   shift            1600     Periodic             9           26.602                     28.380                15.413                    1.726
  static            1600       Block2             9           28.433                     27.436                14.939                    1.903
  static            1600       Block4             9           27.877                     27.369                14.986                    1.860
  static            1600       Block8             9           27.414                     27.846                15.589                    1.759
  static            1600   Cumulative             9           29.519                     26.827                12.781                    2.310
  static            1600     Periodic             9           26.028                     28.476                15.422                    1.688
