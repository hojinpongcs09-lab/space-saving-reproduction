set -o pipefail
/work/baseline/baseline/SpaceSaving_CountSketch_Integrated/build/windowed_experiment --events 200000 --alphabet 1000 --window 20000 --topk 10 --query-interval 10000 --repeats 1 --alphas 1,2 --counters 160 --scenarios all --validate --output /results/regression/full_old_M160.csv > /results/regression/full_old_M160.log 2>&1
