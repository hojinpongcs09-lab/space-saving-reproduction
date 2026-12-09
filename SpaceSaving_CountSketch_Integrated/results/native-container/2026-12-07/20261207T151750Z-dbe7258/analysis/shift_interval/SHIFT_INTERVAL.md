# Shift-interval sweep (amendment A3)

M=400: reference repeated rows=72 new epoch1.3 rows=72 non-timing columns IDENTICAL
M=1600: reference repeated rows=72 new epoch1.3 rows=72 non-timing columns IDENTICAL
bound_violations total=0

## Recall (%), mean/SD over seed-alpha runs

 epoch_w  total_counters    method_label  n_runs  all_mean  all_sd  aligned_mean  nonaligned_mean  nonaligned_sd
    0.25             400 Bound-Aware B=2       9     99.60    0.63         99.67            99.53           0.75
    0.25             400 Bound-Aware B=4       9     99.91    0.14         99.89            99.94           0.12
    0.25             400 Bound-Aware B=8       9     99.70    0.47         99.67            99.74           0.46
    0.25             400      Cumulative       9     26.24    0.39         27.25            25.18           0.35
    0.25             400       Naive B=2       9     98.15    2.77         98.17            98.13           2.75
    0.25             400       Naive B=4       9     99.49    0.82         99.50            99.47           0.95
    0.25             400       Naive B=8       9     98.96    1.62         98.81            99.12           1.47
    0.25             400  Periodic-Reset       9     74.80    1.26         98.25            50.12           0.23
    0.25            1600 Bound-Aware B=2       9     99.96    0.09         99.94            99.97           0.09
    0.25            1600 Bound-Aware B=4       9     99.91    0.14         99.89            99.94           0.12
    0.25            1600 Bound-Aware B=8       9     99.91    0.14         99.89            99.94           0.12
    0.25            1600      Cumulative       9     22.31    3.30         23.42            21.14           3.29
    0.25            1600       Naive B=2       9     99.84    0.25         99.86            99.82           0.29
    0.25            1600       Naive B=4       9     99.91    0.13         99.92            99.91           0.19
    0.25            1600       Naive B=8       9     99.80    0.30         99.78            99.82           0.29
    0.25            1600  Periodic-Reset       9     75.64    0.06         99.89            50.12           0.23
    0.50             400 Bound-Aware B=2       9     99.96    0.09         99.94            99.97           0.09
    0.50             400 Bound-Aware B=4       9     99.84    0.28         99.83            99.85           0.30
    0.50             400 Bound-Aware B=8       9     96.45    5.34         96.53            96.37           5.47
    0.50             400      Cumulative       9     20.16    0.98         21.08            19.18           1.00
    0.50             400       Naive B=2       9     99.76    0.37         99.75            99.77           0.36
    0.50             400       Naive B=4       9     99.36    0.99         99.53            99.18           1.26
    0.50             400       Naive B=8       9     94.60    8.18         94.67            94.53           8.31
    0.50             400  Periodic-Reset       9     74.99    0.90         98.61            50.12           0.33
    0.50            1600 Bound-Aware B=2       9     99.97    0.09        100.00            99.94           0.18
    0.50            1600 Bound-Aware B=4       9     99.99    0.04        100.00            99.97           0.09
    0.50            1600 Bound-Aware B=8       9     99.96    0.09         99.94            99.97           0.09
    0.50            1600      Cumulative       9     18.63    1.14         19.78            17.43           1.18
    0.50            1600       Naive B=2       9     99.96    0.09         99.97            99.94           0.12
    0.50            1600       Naive B=4       9     99.91    0.17         99.92            99.91           0.26
    0.50            1600       Naive B=8       9     99.89    0.20         99.89            99.88           0.19
    0.50            1600  Periodic-Reset       9     75.67    0.11         99.94            50.12           0.33
    0.75             400 Bound-Aware B=2       9     98.70    1.55         98.58            98.83           1.41
    0.75             400 Bound-Aware B=4       9     96.10    4.57         96.00            96.20           4.60
    0.75             400 Bound-Aware B=8       9     93.22    7.64         93.19            93.25           7.77
    0.75             400      Cumulative       9     22.31    0.64         23.22            21.35           0.55
    0.75             400       Naive B=2       9     98.30    2.25         98.31            98.30           2.18
    0.75             400       Naive B=4       9     97.92    3.03         98.11            97.72           3.36
    0.75             400       Naive B=8       9     93.66    9.29         93.69            93.63           9.48
    0.75             400  Periodic-Reset       9     82.81    1.28         98.28            66.52           0.47
    0.75            1600 Bound-Aware B=2       9     99.81    0.34         99.78            99.85           0.30
    0.75            1600 Bound-Aware B=4       9     99.67    0.50         99.64            99.71           0.45
    0.75            1600 Bound-Aware B=8       9     99.05    1.28         98.94            99.15           1.32
    0.75            1600      Cumulative       9     20.87    0.47         21.86            19.82           0.62
    0.75            1600       Naive B=2       9     99.64    0.58         99.69            99.59           0.63
    0.75            1600       Naive B=4       9     99.86    0.23         99.89            99.82           0.26
    0.75            1600       Naive B=8       9     99.86    0.20         99.83            99.88           0.19
    0.75            1600  Periodic-Reset       9     83.70    0.43         99.69            66.87           0.69
    1.00             400 Bound-Aware B=2       9     99.86    0.22         99.89            99.82           0.26
    1.00             400 Bound-Aware B=4       9     98.40    2.39         97.11            99.77           0.31
    1.00             400 Bound-Aware B=8       9     94.40    7.81         92.81            96.08           5.83
    1.00             400      Cumulative       9     22.89    0.82         20.11            25.82           0.74
    1.00             400       Naive B=2       9     99.81    0.29        100.00            99.62           0.60
    1.00             400       Naive B=4       9     97.65    3.55         96.06            99.33           1.03
    1.00             400       Naive B=8       9     92.56    9.69         90.92            94.30           8.56
    1.00             400  Periodic-Reset       9     75.68    0.11        100.00            50.09           0.23
    1.00            1600 Bound-Aware B=2       9     99.93    0.11        100.00            99.85           0.23
    1.00            1600 Bound-Aware B=4       9     99.93    0.11        100.00            99.85           0.23
    1.00            1600 Bound-Aware B=8       9     99.83    0.26         99.81            99.85           0.23
    1.00            1600      Cumulative       9     21.61    0.44         18.83            24.53           0.37
    1.00            1600       Naive B=2       9     99.87    0.26        100.00            99.74           0.53
    1.00            1600       Naive B=4       9     99.87    0.23        100.00            99.74           0.47
    1.00            1600       Naive B=8       9     99.83    0.31         99.86            99.80           0.34
    1.00            1600  Periodic-Reset       9     75.68    0.11        100.00            50.09           0.23
    1.30             400 Bound-Aware B=2       9     99.26    0.87         99.36            99.15           0.97
    1.30             400 Bound-Aware B=4       9     96.17    5.15         95.97            96.37           4.84
    1.30             400 Bound-Aware B=8       9     92.76    8.32         92.89            92.63           8.50
    1.30             400      Cumulative       9     26.14    0.31         27.17            25.06           0.59
    1.30             400       Naive B=2       9     98.99    1.35         99.00            98.98           1.36
    1.30             400       Naive B=4       9     96.14    5.42         96.36            95.91           5.76
    1.30             400       Naive B=8       9     92.07    9.92         91.97            92.16           9.55
    1.30             400  Periodic-Reset       9     90.23    0.88         99.31            80.67           0.84
    1.30            1600 Bound-Aware B=2       9     99.90    0.15         99.89            99.91           0.19
    1.30            1600 Bound-Aware B=4       9     99.80    0.27         99.81            99.80           0.22
    1.30            1600 Bound-Aware B=8       9     99.47    0.72         99.50            99.44           0.68
    1.30            1600      Cumulative       9     25.10    0.70         26.19            23.95           0.59
    1.30            1600       Naive B=2       9     99.87    0.20         99.83            99.91           0.13
    1.30            1600       Naive B=4       9     99.76    0.34         99.72            99.80           0.32
    1.30            1600       Naive B=8       9     99.59    0.57         99.47            99.71           0.40
    1.30            1600  Periodic-Reset       9     90.80    0.17         99.94            81.17           0.30
    2.00             400 Bound-Aware B=2       9     99.94    0.07         99.92            99.97           0.09
    2.00             400 Bound-Aware B=4       9     97.91    3.08         97.28            98.57           2.12
    2.00             400 Bound-Aware B=8       9     93.92    8.06         93.39            94.47           7.32
    2.00             400      Cumulative       9     29.30    0.39         27.28            31.43           0.42
    2.00             400       Naive B=2       9     99.91    0.13         99.97            99.85           0.19
    2.00             400       Naive B=4       9     96.81    4.78         95.94            97.72           3.39
    2.00             400       Naive B=8       9     91.81    9.80         91.03            92.63           9.29
    2.00             400  Periodic-Reset       9     87.93    0.26        100.00            75.23           0.53
    2.00            1600 Bound-Aware B=2       9    100.00    0.00        100.00           100.00           0.00
    2.00            1600 Bound-Aware B=4       9     99.99    0.04        100.00            99.97           0.09
    2.00            1600 Bound-Aware B=8       9     99.89    0.22         99.81            99.97           0.09
    2.00            1600      Cumulative       9     28.22    0.90         26.39            30.15           1.21
    2.00            1600       Naive B=2       9    100.00    0.00        100.00           100.00           0.00
    2.00            1600       Naive B=4       9     99.97    0.06        100.00            99.94           0.12
    2.00            1600       Naive B=8       9     99.93    0.09         99.92            99.94           0.12
    2.00            1600  Periodic-Reset       9     87.93    0.26        100.00            75.23           0.53

## Same-run difference vs Periodic-Reset (pp)

               metric  epoch_w  total_counters    method_label  n_pairs  diff_mean_pp  diff_sd_pp  diff_min_pp  diff_max_pp  wins  ties  losses
           tie_recall     0.25             400 Bound-Aware B=2        9         24.80        0.69        24.36        26.03     9     0       0
           tie_recall     0.25            1600 Bound-Aware B=2        9         24.32        0.09        24.10        24.36     9     0       0
           tie_recall     0.50             400 Bound-Aware B=2        9         24.97        0.88        24.36        26.54     9     0       0
           tie_recall     0.50            1600 Bound-Aware B=2        9         24.30        0.18        23.85        24.49     9     0       0
           tie_recall     0.75             400 Bound-Aware B=2        9         15.90        0.46        15.00        16.28     9     0       0
           tie_recall     0.75            1600 Bound-Aware B=2        9         16.11        0.37        15.26        16.54     9     0       0
           tie_recall     1.00             400 Bound-Aware B=2        9         24.17        0.24        23.72        24.36     9     0       0
           tie_recall     1.00            1600 Bound-Aware B=2        9         24.25        0.16        23.85        24.36     9     0       0
           tie_recall     1.30             400 Bound-Aware B=2        9          9.03        0.33         8.46         9.36     9     0       0
           tie_recall     1.30            1600 Bound-Aware B=2        9          9.10        0.13         8.97         9.36     9     0       0
           tie_recall     2.00             400 Bound-Aware B=2        9         12.01        0.24        11.54        12.44     9     0       0
           tie_recall     2.00            1600 Bound-Aware B=2        9         12.07        0.26        11.67        12.56     9     0       0
           tie_recall     0.25             400 Bound-Aware B=8        9         24.90        0.83        24.36        26.28     9     0       0
           tie_recall     0.25            1600 Bound-Aware B=8        9         24.27        0.14        23.97        24.36     9     0       0
           tie_recall     0.50             400 Bound-Aware B=8        9         21.47        4.48        13.72        24.49     9     0       0
           tie_recall     0.50            1600 Bound-Aware B=8        9         24.29        0.18        23.85        24.49     9     0       0
           tie_recall     0.75             400 Bound-Aware B=8        9         10.41        6.44         1.41        15.64     9     0       0
           tie_recall     0.75            1600 Bound-Aware B=8        9         15.34        1.31        12.82        16.41     9     0       0
           tie_recall     1.00             400 Bound-Aware B=8        9         18.72        7.82         7.05        24.36     9     0       0
           tie_recall     1.00            1600 Bound-Aware B=8        9         24.15        0.31        23.46        24.36     9     0       0
           tie_recall     1.30             400 Bound-Aware B=8        9          2.54        7.47        -8.21         8.85     6     0       3
           tie_recall     1.30            1600 Bound-Aware B=8        9          8.68        0.62         7.18         9.10     9     0       0
           tie_recall     2.00             400 Bound-Aware B=8        9          5.98        8.02        -6.03        12.05     6     0       3
           tie_recall     2.00            1600 Bound-Aware B=8        9         11.95        0.24        11.41        12.31     9     0       0
           tie_recall     0.25             400      Cumulative        9        -48.56        1.60       -49.87       -46.41     0     0       9
           tie_recall     0.25            1600      Cumulative        9        -53.33        3.30       -57.44       -49.36     0     0       9
           tie_recall     0.50             400      Cumulative        9        -54.83        1.82       -56.54       -51.41     0     0       9
           tie_recall     0.50            1600      Cumulative        9        -57.04        1.12       -58.46       -55.13     0     0       9
           tie_recall     0.75             400      Cumulative        9        -60.50        1.83       -62.31       -57.44     0     0       9
           tie_recall     0.75            1600      Cumulative        9        -62.83        0.61       -63.46       -61.67     0     0       9
           tie_recall     1.00             400      Cumulative        9        -52.79        0.81       -53.97       -51.54     0     0       9
           tie_recall     1.00            1600      Cumulative        9        -54.07        0.40       -54.49       -53.46     0     0       9
           tie_recall     1.30             400      Cumulative        9        -64.09        1.03       -65.26       -62.69     0     0       9
           tie_recall     1.30            1600      Cumulative        9        -65.70        0.61       -66.54       -64.62     0     0       9
           tie_recall     2.00             400      Cumulative        9        -58.63        0.45       -59.10       -57.69     0     0       9
           tie_recall     2.00            1600      Cumulative        9        -59.72        0.84       -60.90       -58.59     0     0       9
           tie_recall     0.25             400       Naive B=2        9         23.35        1.52        20.64        24.36     9     0       0
           tie_recall     0.25            1600       Naive B=2        9         24.20        0.24        23.85        24.36     9     0       0
           tie_recall     0.50             400       Naive B=2        9         24.77        0.56        24.36        25.90     9     0       0
           tie_recall     0.50            1600       Naive B=2        9         24.29        0.13        23.97        24.36     9     0       0
           tie_recall     0.75             400       Naive B=2        9         15.50        1.06        13.46        16.28     9     0       0
           tie_recall     0.75            1600       Naive B=2        9         15.94        0.60        15.00        16.67     9     0       0
           tie_recall     1.00             400       Naive B=2        9         24.13        0.34        23.33        24.36     9     0       0
           tie_recall     1.00            1600       Naive B=2        9         24.19        0.33        23.33        24.36     9     0       0
           tie_recall     1.30             400       Naive B=2        9          8.76        0.51         7.82         9.23     9     0       0
           tie_recall     1.30            1600       Naive B=2        9          9.07        0.15         8.85         9.36     9     0       0
           tie_recall     2.00             400       Naive B=2        9         11.98        0.19        11.54        12.18     9     0       0
           tie_recall     2.00            1600       Naive B=2        9         12.07        0.26        11.67        12.56     9     0       0
           tie_recall     0.25             400       Naive B=8        9         24.16        0.54        22.82        24.62     9     0       0
           tie_recall     0.25            1600       Naive B=8        9         24.16        0.31        23.59        24.36     9     0       0
           tie_recall     0.50             400       Naive B=8        9         19.62        7.31         7.44        24.49     9     0       0
           tie_recall     0.50            1600       Naive B=8        9         24.22        0.28        23.72        24.36     9     0       0
           tie_recall     0.75             400       Naive B=8        9         10.85        8.11        -1.41        16.67     8     0       1
           tie_recall     0.75            1600       Naive B=8        9         16.15        0.45        15.38        16.79     9     0       0
           tie_recall     1.00             400       Naive B=8        9         16.88        9.69         3.08        24.36     9     0       0
           tie_recall     1.00            1600       Naive B=8        9         24.15        0.33        23.46        24.36     9     0       0
           tie_recall     1.30             400       Naive B=8        9          1.84        9.07       -12.05         8.97     6     0       3
           tie_recall     1.30            1600       Naive B=8        9          8.79        0.46         7.95         9.23     9     0       0
           tie_recall     2.00             400       Naive B=8        9          3.87        9.75       -10.13        11.92     6     0       3
           tie_recall     2.00            1600       Naive B=8        9         11.99        0.21        11.54        12.31     9     0       0
nonaligned_tie_recall     0.25             400 Bound-Aware B=2        9         49.42        0.97        47.63        50.00     9     0       0
nonaligned_tie_recall     0.25            1600 Bound-Aware B=2        9         49.85        0.30        49.21        50.00     9     0       0
nonaligned_tie_recall     0.50             400 Bound-Aware B=2        9         49.85        0.40        48.95        50.26     9     0       0
nonaligned_tie_recall     0.50            1600 Bound-Aware B=2        9         49.82        0.47        48.68        50.26     9     0       0
nonaligned_tie_recall     0.75             400 Bound-Aware B=2        9         32.31        1.41        29.74        33.68     9     0       0
nonaligned_tie_recall     0.75            1600 Bound-Aware B=2        9         32.98        0.85        31.32        34.21     9     0       0
nonaligned_tie_recall     1.00             400 Bound-Aware B=2        9         49.74        0.35        48.95        50.00     9     0       0
nonaligned_tie_recall     1.00            1600 Bound-Aware B=2        9         49.77        0.33        48.95        50.00     9     0       0
nonaligned_tie_recall     1.30             400 Bound-Aware B=2        9         18.48        0.43        17.89        19.21     9     0       0
nonaligned_tie_recall     1.30            1600 Bound-Aware B=2        9         18.74        0.26        18.42        19.21     9     0       0
nonaligned_tie_recall     2.00             400 Bound-Aware B=2        9         24.74        0.51        23.95        25.79     9     0       0
nonaligned_tie_recall     2.00            1600 Bound-Aware B=2        9         24.77        0.53        23.95        25.79     9     0       0
nonaligned_tie_recall     0.25             400 Bound-Aware B=8        9         49.62        0.66        48.16        50.00     9     0       0
nonaligned_tie_recall     0.25            1600 Bound-Aware B=8        9         49.82        0.35        49.21        50.00     9     0       0
nonaligned_tie_recall     0.50             400 Bound-Aware B=8        9         46.26        5.68        37.11        50.00     9     0       0
nonaligned_tie_recall     0.50            1600 Bound-Aware B=8        9         49.85        0.40        48.95        50.26     9     0       0
nonaligned_tie_recall     0.75             400 Bound-Aware B=8        9         26.73        7.76        15.00        32.89     9     0       0
nonaligned_tie_recall     0.75            1600 Bound-Aware B=8        9         32.28        1.87        28.42        34.21     9     0       0
nonaligned_tie_recall     1.00             400 Bound-Aware B=8        9         45.99        5.84        37.11        50.00     9     0       0
nonaligned_tie_recall     1.00            1600 Bound-Aware B=8        9         49.77        0.33        48.95        50.00     9     0       0
nonaligned_tie_recall     1.30             400 Bound-Aware B=8        9         11.96        7.76         0.53        18.16     9     0       0
nonaligned_tie_recall     1.30            1600 Bound-Aware B=8        9         18.27        0.58        17.11        18.95     9     0       0
nonaligned_tie_recall     2.00             400 Bound-Aware B=8        9         19.24        7.23         8.16        24.74     9     0       0
nonaligned_tie_recall     2.00            1600 Bound-Aware B=8        9         24.74        0.47        23.95        25.53     9     0       0
nonaligned_tie_recall     0.25             400      Cumulative        9        -24.94        0.29       -25.53       -24.47     0     0       9
nonaligned_tie_recall     0.25            1600      Cumulative        9        -28.98        3.15       -32.89       -24.74     0     0       9
nonaligned_tie_recall     0.50             400      Cumulative        9        -30.94        0.99       -32.11       -28.68     0     0       9
nonaligned_tie_recall     0.50            1600      Cumulative        9        -32.69        1.07       -34.21       -30.79     0     0       9
nonaligned_tie_recall     0.75             400      Cumulative        9        -45.18        0.82       -46.05       -43.42     0     0       9
nonaligned_tie_recall     0.75            1600      Cumulative        9        -47.05        0.74       -48.42       -45.79     0     0       9
nonaligned_tie_recall     1.00             400      Cumulative        9        -24.27        0.75       -25.26       -22.89     0     0       9
nonaligned_tie_recall     1.00            1600      Cumulative        9        -25.56        0.31       -26.05       -25.26     0     0       9
nonaligned_tie_recall     1.30             400      Cumulative        9        -55.61        1.33       -57.11       -53.42     0     0       9
nonaligned_tie_recall     1.30            1600      Cumulative        9        -57.22        0.58       -57.89       -56.32     0     0       9
nonaligned_tie_recall     2.00             400      Cumulative        9        -43.80        0.59       -44.21       -42.37     0     0       9
nonaligned_tie_recall     2.00            1600      Cumulative        9        -45.09        1.16       -47.11       -43.95     0     0       9
nonaligned_tie_recall     0.25             400       Naive B=2        9         48.01        2.92        43.95        50.00     9     0       0
nonaligned_tie_recall     0.25            1600       Naive B=2        9         49.71        0.52        48.68        50.00     9     0       0
nonaligned_tie_recall     0.50             400       Naive B=2        9         49.65        0.59        48.42        50.00     9     0       0
nonaligned_tie_recall     0.50            1600       Naive B=2        9         49.82        0.37        48.95        50.00     9     0       0
nonaligned_tie_recall     0.75             400       Naive B=2        9         31.78        2.19        27.89        33.42     9     0       0
nonaligned_tie_recall     0.75            1600       Naive B=2        9         32.72        1.18        30.79        34.21     9     0       0
nonaligned_tie_recall     1.00             400       Naive B=2        9         49.53        0.71        47.89        50.00     9     0       0
nonaligned_tie_recall     1.00            1600       Naive B=2        9         49.65        0.67        47.89        50.00     9     0       0
nonaligned_tie_recall     1.30             400       Naive B=2        9         18.30        0.67        17.11        19.21     9     0       0
nonaligned_tie_recall     1.30            1600       Naive B=2        9         18.74        0.26        18.42        19.21     9     0       0
nonaligned_tie_recall     2.00             400       Naive B=2        9         24.62        0.44        23.68        25.26     9     0       0
nonaligned_tie_recall     2.00            1600       Naive B=2        9         24.77        0.53        23.95        25.79     9     0       0
nonaligned_tie_recall     0.25             400       Naive B=8        9         49.01        1.58        46.05        50.00     9     0       0
nonaligned_tie_recall     0.25            1600       Naive B=8        9         49.71        0.45        48.95        50.00     9     0       0
nonaligned_tie_recall     0.50             400       Naive B=8        9         44.42        8.49        30.26        50.00     9     0       0
nonaligned_tie_recall     0.50            1600       Naive B=8        9         49.77        0.48        48.68        50.00     9     0       0
nonaligned_tie_recall     0.75             400       Naive B=8        9         27.11        9.50        12.37        33.95     9     0       0
nonaligned_tie_recall     0.75            1600       Naive B=8        9         33.01        0.85        31.32        34.21     9     0       0
nonaligned_tie_recall     1.00             400       Naive B=8        9         44.21        8.56        32.11        50.00     9     0       0
nonaligned_tie_recall     1.00            1600       Naive B=8        9         49.71        0.43        48.68        50.00     9     0       0
nonaligned_tie_recall     1.30             400       Naive B=8        9         11.49        8.78        -2.89        18.68     8     0       1
nonaligned_tie_recall     1.30            1600       Naive B=8        9         18.54        0.30        18.16        18.95     9     0       0
nonaligned_tie_recall     2.00             400       Naive B=8        9         17.40        9.19         3.16        24.47     9     0       0
nonaligned_tie_recall     2.00            1600       Naive B=8        9         24.71        0.50        23.95        25.79     9     0       0
