set -o pipefail
/work/src/build/windowed_experiment --trace-file /work/trace/src_seg5.u32 --trace-label 'key=src;segment=5' --window 100000 --topk 20 --query-interval 50000 --counters 10000 --validate --output /results/trace/runs/src_seg5_M10000.csv --query-log /results/trace/runs/src_seg5_M10000.queries.csv > /results/trace/job_logs/src_seg5_M10000.log 2>&1
