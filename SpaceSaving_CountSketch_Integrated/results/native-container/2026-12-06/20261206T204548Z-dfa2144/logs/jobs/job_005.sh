set -o pipefail
/work/src/build/windowed_experiment --trace-file /work/trace/5tuple_seg1.u32 --trace-label 'key=5tuple;segment=1' --window 100000 --topk 20 --query-interval 50000 --counters 6400 --validate --output /results/trace/runs/5tuple_seg1_M6400.csv --query-log /results/trace/runs/5tuple_seg1_M6400.queries.csv > /results/trace/job_logs/5tuple_seg1_M6400.log 2>&1
