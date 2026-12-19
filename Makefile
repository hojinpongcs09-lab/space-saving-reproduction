CXX ?= g++
CXXFLAGS ?= -O3 -std=c++17 -Wall -Wextra -Wpedantic -Iinclude
PYTHON ?= python3

.PHONY: all test smoke reproduce plot compare-fixed compare-ss-budgets \
        windowed-smoke windowed-experiment windowed-plot clean

all: build/figure6_comparison build/test_space_saving build/test_count_sketch \
     build/windowed_experiment build/test_windowed_space_saving

build:
	mkdir -p build

build/figure6_comparison: src/figure6_comparison.cpp src/space_saving.cpp src/count_sketch.cpp include/space_saving.hpp include/count_sketch.hpp | build
	$(CXX) $(CXXFLAGS) src/figure6_comparison.cpp src/space_saving.cpp src/count_sketch.cpp -o $@

build/test_space_saving: tests/test_space_saving.cpp src/space_saving.cpp include/space_saving.hpp | build
	$(CXX) $(CXXFLAGS) tests/test_space_saving.cpp src/space_saving.cpp -o $@

build/test_count_sketch: tests/test_count_sketch.cpp src/count_sketch.cpp include/count_sketch.hpp | build
	$(CXX) $(CXXFLAGS) tests/test_count_sketch.cpp src/count_sketch.cpp -o $@

build/windowed_experiment: src/windowed_experiment.cpp src/windowed_space_saving.cpp src/space_saving.cpp include/windowed_space_saving.hpp include/periodic_reset_space_saving.hpp include/exact_sliding_window.hpp include/space_saving.hpp | build
	$(CXX) $(CXXFLAGS) src/windowed_experiment.cpp src/windowed_space_saving.cpp src/space_saving.cpp -o $@

build/test_windowed_space_saving: tests/test_windowed_space_saving.cpp src/windowed_space_saving.cpp src/space_saving.cpp include/windowed_space_saving.hpp include/exact_sliding_window.hpp include/space_saving.hpp | build
	$(CXX) $(CXXFLAGS) tests/test_windowed_space_saving.cpp src/windowed_space_saving.cpp src/space_saving.cpp -o $@

test: build/test_space_saving build/test_count_sketch build/test_windowed_space_saving
	./build/test_space_saving
	./build/test_count_sketch
	./build/test_windowed_space_saving

smoke: all
	mkdir -p results/smoke
	./build/figure6_comparison --events 100000 --alphabet 500 --topk 20 --cs-width 512 --cs-depth 5 --validate --output results/smoke/measurements.csv
	$(PYTHON) scripts/plot_figure6_comparison.py --csv results/smoke/measurements.csv --outdir results/smoke

reproduce: build/figure6_comparison
	mkdir -p results
	./build/figure6_comparison --events 10000000 --alphabet 10000 --topk 100 --ss-budget theory --cs-width 8192 --cs-depth 7 --repeats 3 --output results/figure6_comparison.csv
	$(PYTHON) scripts/plot_figure6_comparison.py --csv results/figure6_comparison.csv --outdir results/comparison

plot:
	$(PYTHON) scripts/plot_figure6_comparison.py --csv results/figure6_comparison.csv --outdir results/comparison

compare-fixed: build/figure6_comparison
	mkdir -p results/fixed
	./build/figure6_comparison --events 1000000 --alphabet 10000 --topk 100 --ss-budget fixed --counters 1000 --cs-width 8192 --cs-depth 7 --output results/fixed/measurements.csv
	$(PYTHON) scripts/plot_figure6_comparison.py --csv results/fixed/measurements.csv --outdir results/fixed

compare-ss-budgets: build/figure6_comparison
	mkdir -p results
	./build/figure6_comparison --ss-budget-comparison --ss-budget theory --counters 1000 --events 10000000 --alphabet 10000 --topk 100 --repeats 3 --stream-order iid --validate --output results/space_saving_budget_comparison.csv
	$(PYTHON) scripts/plot_ss_budget_comparison.py --csv results/space_saving_budget_comparison.csv --outdir results/space_saving_budget_comparison --fixed-counters 1000

windowed-smoke: build/windowed_experiment
	mkdir -p results/windowed
	./build/windowed_experiment --events 200000 --alphabet 100 --window 20000 --counters 80 --topk 10 --query-interval 10000 --repeats 1 --alphas 1,1.5 --validate --output results/windowed/smoke.csv

windowed-experiment: build/windowed_experiment
	mkdir -p results/windowed
	./build/windowed_experiment --validate --output results/windowed/windowed_comparison.csv

windowed-plot:
	$(PYTHON) scripts/plot_windowed_results.py --csv results/windowed/windowed_comparison.csv --outdir results/windowed/plots

clean:
	rm -rf build

# Expanded reproducibility / sensitivity experiments. Old results are retained.
.PHONY: sensitivity-ss sensitivity-window sensitivity-plot sensitivity test-ties
build/test_topk_metrics: tests/test_topk_metrics.cpp include/topk_metrics.hpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

test-ties: build/test_topk_metrics
	./build/test_topk_metrics

test: test-ties test-periodic

build/test_periodic_reset_space_saving: tests/test_periodic_reset_space_saving.cpp src/space_saving.cpp include/periodic_reset_space_saving.hpp include/space_saving.hpp | build
	$(CXX) $(CXXFLAGS) tests/test_periodic_reset_space_saving.cpp src/space_saving.cpp -o $@

.PHONY: test-periodic
test-periodic: build/test_periodic_reset_space_saving
	./build/test_periodic_reset_space_saving


build/figure6_comparison build/windowed_experiment: include/topk_metrics.hpp

sensitivity-ss: build/figure6_comparison
	mkdir -p results/sensitivity
	./build/figure6_comparison --ss-budget-sweep --events 10000000 --alphabet 10000 --topk 100 --repeats 3 --stream-order iid --validate --output results/sensitivity/ss_sweep.csv

sensitivity-window: build/windowed_experiment
	mkdir -p results/sensitivity
	set -e; for m in 400 800 1600 3200 6400 10000; do \
	  ./build/windowed_experiment --counters $$m --scenarios all --validate --output results/sensitivity/window_M$$m.csv; \
	done

sensitivity-plot:
	$(PYTHON) scripts/plot_sensitivity.py --dir results/sensitivity

sensitivity:
	$(MAKE) sensitivity-ss
	$(MAKE) sensitivity-window
	$(MAKE) sensitivity-plot

# Run the periodic baseline and other windowed methods under identical query
# times, then validate that the periodic summary covers the full W only at
# multiples of W. Output goes to a new CSV, preserving historical results.
.PHONY: periodic-comparison
periodic-comparison: build/windowed_experiment
	mkdir -p results/periodic
	./build/windowed_experiment --validate --output results/periodic/windowed_with_periodic.csv
	$(PYTHON) scripts/check_periodic_csv.py results/periodic/windowed_with_periodic.csv
	$(PYTHON) scripts/plot_windowed_results.py --csv results/periodic/windowed_with_periodic.csv --outdir results/periodic/plots

# Hand-checkable window examples; checks stay active even with -DNDEBUG.
.PHONY: windowed-walkthrough test-windowed-walkthrough
build/windowed_walkthrough: tests/windowed_walkthrough.cpp src/windowed_space_saving.cpp src/space_saving.cpp include/windowed_space_saving.hpp include/exact_sliding_window.hpp include/space_saving.hpp | build
	$(CXX) $(CXXFLAGS) tests/windowed_walkthrough.cpp src/windowed_space_saving.cpp src/space_saving.cpp -o $@

test: test-windowed-walkthrough

test-windowed-walkthrough: build/windowed_walkthrough
	./build/windowed_walkthrough

windowed-walkthrough: build/windowed_walkthrough
	mkdir -p results/validation
	./build/windowed_walkthrough --write-results

# ---------------------------------------------------------------------------
# Shared workload generator, property tests and batch-timed benchmark
# (research/bare-metal-container-experiments). Existing targets are unchanged.
.PHONY: test-workloads test-properties batch-benchmark-smoke
build/windowed_experiment: include/workloads.hpp

build/test_workloads: tests/test_workloads.cpp include/workloads.hpp | build
	$(CXX) $(CXXFLAGS) $< -o $@

build/test_windowed_properties: tests/test_windowed_properties.cpp src/windowed_space_saving.cpp src/space_saving.cpp include/workloads.hpp include/windowed_space_saving.hpp include/periodic_reset_space_saving.hpp include/exact_sliding_window.hpp include/space_saving.hpp | build
	$(CXX) $(CXXFLAGS) tests/test_windowed_properties.cpp src/windowed_space_saving.cpp src/space_saving.cpp -o $@

build/batch_benchmark: src/batch_benchmark.cpp src/windowed_space_saving.cpp src/space_saving.cpp include/workloads.hpp include/windowed_space_saving.hpp include/periodic_reset_space_saving.hpp include/space_saving.hpp | build
	$(CXX) $(CXXFLAGS) src/batch_benchmark.cpp src/windowed_space_saving.cpp src/space_saving.cpp -o $@

all: build/batch_benchmark build/test_workloads build/test_windowed_properties

test: test-workloads test-properties

test-workloads: build/test_workloads
	./build/test_workloads

test-properties: build/test_windowed_properties
	./build/test_windowed_properties

batch-benchmark-smoke: build/batch_benchmark
	mkdir -p results/benchmark-smoke
	./build/batch_benchmark --events 200000 --alphabet 1000 --window 20000 --query-interval 10000 \
	  --counters 80 --topk 10 --alphas 1 --repeats 1 --rounds 2 --scenarios static,burst \
	  --output-dir results/benchmark-smoke

# Accuracy-only diagnostic for the Bound-Aware vs Naive question (RQ3).
.PHONY: merge-error-diagnostic
build/merge_error_diagnostic: src/merge_error_diagnostic.cpp src/windowed_space_saving.cpp src/space_saving.cpp include/workloads.hpp include/windowed_space_saving.hpp include/exact_sliding_window.hpp include/space_saving.hpp | build
	$(CXX) $(CXXFLAGS) src/merge_error_diagnostic.cpp src/windowed_space_saving.cpp src/space_saving.cpp -o $@
all: build/merge_error_diagnostic

# Real-trace experiment (amendment A5, docs/REAL_TRACE.md): pcap -> flow-ID streams.
.PHONY: test-pcap
build/pcap_to_ids: src/pcap_to_ids.cpp include/pcap_flow.hpp | build
	$(CXX) $(CXXFLAGS) src/pcap_to_ids.cpp -o $@

build/test_pcap_flow: tests/test_pcap_flow.cpp include/pcap_flow.hpp | build
	$(CXX) $(CXXFLAGS) tests/test_pcap_flow.cpp -o $@

all: build/pcap_to_ids build/test_pcap_flow

test: test-pcap

test-pcap: build/test_pcap_flow build/pcap_to_ids
	./build/test_pcap_flow ./build/pcap_to_ids

# --blocks option of windowed_experiment (amendment A6).
.PHONY: test-blocks-option
test: test-blocks-option
test-blocks-option: build/windowed_experiment
	bash tests/test_blocks_option.sh ./build/windowed_experiment

# --trace-file input of windowed_experiment (amendment A5).
.PHONY: test-trace-input
build/write_workload_stream: tests/write_workload_stream.cpp include/workloads.hpp | build
	$(CXX) $(CXXFLAGS) $< -o $@
all: build/write_workload_stream
test: test-trace-input
test-trace-input: build/windowed_experiment build/write_workload_stream
	bash tests/test_trace_input.sh ./build/windowed_experiment ./build/write_workload_stream

# Per-query certification columns are "not applicable" except for Bound-Aware.
.PHONY: test-certification-columns
test: test-certification-columns
test-certification-columns: build/windowed_experiment build/batch_benchmark
	bash tests/test_certification_columns.sh ./build/windowed_experiment ./build/batch_benchmark

# batch_benchmark timer modes run the same queries (checksums match).
.PHONY: test-batch-timer-modes
test: test-batch-timer-modes
test-batch-timer-modes: build/batch_benchmark
	bash tests/test_batch_timer_modes.sh ./build/batch_benchmark
