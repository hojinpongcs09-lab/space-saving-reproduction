set -o pipefail
/work/src/build/windowed_experiment --events 2000000 --alphabet 10000 --window 100000 --topk 20 --repeats 3 --alphas 1,1.5,2 --scenarios everything --validate --counters 1600 --blocks 8 --query-interval 12500 --output /results/phase/B8_M1600.csv --query-log /results/phase/B8_M1600.queries.csv > /results/phase/B8_M1600.log 2>&1
