set -o pipefail
/work/src/build/windowed_experiment --trace-file /work/trace/src_seg4.u32 --trace-label 'key=src;segment=4' --window 100000 --topk 20 --query-interval 50000 --counters 6400 --validate --output /results/trace/runs/src_seg4_M6400.csv --query-log /results/trace/runs/src_seg4_M6400.queries.csv > /results/trace/job_logs/src_seg4_M6400.log 2>&1
