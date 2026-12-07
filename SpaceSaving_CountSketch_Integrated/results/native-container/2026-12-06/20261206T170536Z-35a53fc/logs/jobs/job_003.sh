set -o pipefail
/work/src/build/windowed_experiment --events 2000000 --alphabet 10000 --window 100000 --topk 20 --query-interval 50000 --repeats 3 --alphas 1,1.5,2 --counters 6400 --scenarios all --validate --output /results/sensitivity/window_M6400.csv --query-log /results/sensitivity/queries_M6400.csv > /results/sensitivity/window_M6400.log 2>&1
