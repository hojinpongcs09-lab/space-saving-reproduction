set -o pipefail
/work/src/build/windowed_experiment --events 2000000 --alphabet 10000 --window 100000 --topk 20 --repeats 3 --alphas 1,1.5,2 --scenarios everything --validate --counters 400 --blocks 2 --query-interval 50000 --output /results/phase/B2_M400.csv --query-log /results/phase/B2_M400.queries.csv > /results/phase/B2_M400.log 2>&1
