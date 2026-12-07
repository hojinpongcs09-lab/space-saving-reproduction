set -o pipefail
/work/src/build/windowed_experiment --events 200000 --alphabet 1000 --window 20000 --topk 10 --query-interval 10000 --repeats 1 --alphas 1,2 --counters 80 --scenarios all --validate --output /results/sensitivity/window_M80.csv --query-log /results/sensitivity/queries_M80.csv > /results/sensitivity/window_M80.log 2>&1
