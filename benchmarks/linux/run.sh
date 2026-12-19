#!/bin/sh
set -eu
# Run inside the benchmark image; /source is read-only, /results is persistent.
mkdir -p /bench/project
cp -R /source/. /bench/project/
cd /bench/project
mkdir -p /results
{
 date -u
 uname -a
 cat /etc/os-release
 lscpu
 g++ --version
 make --version
 python3 --version
 dpkg-query -W
 cat /proc/meminfo
 cat /proc/loadavg
 cat /proc/self/status | sed -n '/Cpus_allowed_list/p'
} > /results/environment.txt 2>&1
# Build serially; measure only after all compilation and tests finish.
make clean > /results/build-test.log 2>&1
make -j1 all test >> /results/build-test.log 2>&1
# Correctness run is separate from timing runs.
taskset -c 0 ./build/windowed_experiment --events 200000 --alphabet 100 --window 20000 --counters 80 --topk 10 --query-interval 10000 --repeats 1 --alphas 1,1.5 --validate --output /results/validation.csv > /results/validation.log 2>&1
# Unmeasured full-size warmup for a single scenario/alpha; file retained for audit.
taskset -c 0 ./build/windowed_experiment --scenarios static --alphas 1 --repeats 1 --output /results/warmup.csv > /results/warmup.log 2>&1
for round in 1 2 3; do
 date -u > /results/round_${round}_conditions.txt
 cat /proc/loadavg >> /results/round_${round}_conditions.txt
 echo "Starting measurement round $round"
 taskset -c 0 ./build/windowed_experiment --repeats 3 --output /results/round_${round}.csv > /results/round_${round}.log 2>&1
 python3 scripts/check_periodic_csv.py /results/round_${round}.csv
 date -u >> /results/round_${round}_conditions.txt
 echo "Completed measurement round $round"
done
