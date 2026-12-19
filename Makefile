CXX ?= g++
CXXFLAGS ?= -O3 -std=c++17 -Wall -Wextra -Wpedantic
CPPFLAGS += -Iinclude
PYTHON ?= python3
export MPLBACKEND ?= Agg
.DELETE_ON_ERROR:

PROGRAMS := figure6_comparison windowed_experiment batch_benchmark merge_error_diagnostic pcap_to_ids
TESTS := test_space_saving test_count_sketch test_windowed_space_saving test_topk_metrics \
         test_periodic_reset_space_saving test_workloads test_windowed_properties test_pcap_flow \
         windowed_walkthrough write_workload_stream
BINS := $(addprefix build/,$(PROGRAMS) $(TESTS))
SS := build/space_saving.o
WINDOW := $(SS) build/windowed_space_saving.o

.PHONY: all test clean smoke figure6-smoke windowed-smoke batch-benchmark-smoke \
        reproduce sensitivity sensitivity-ss windowed windowed-experiment periodic-comparison \
        challenging highcard windowed-walkthrough verify-results plots regression test-analysis

all: $(BINS)

build:
	mkdir -p $@

vpath %.cpp src tests
build/%.o: %.cpp | build
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -MMD -MP -c $< -o $@
-include $(wildcard build/*.d)

$(BINS): build/%: build/%.o
	$(CXX) $(CXXFLAGS) $(LDFLAGS) $^ $(LDLIBS) -o $@

build/figure6_comparison: $(SS) build/count_sketch.o
build/test_count_sketch: build/count_sketch.o
build/test_space_saving build/test_periodic_reset_space_saving: $(SS)
build/windowed_experiment build/batch_benchmark build/merge_error_diagnostic \
build/test_windowed_space_saving build/test_windowed_properties build/windowed_walkthrough: $(WINDOW)

test: all
	@set -e; for t in $(filter test_%,$(TESTS)); do \
	  if [ "$$t" = test_pcap_flow ]; then ./build/$$t ./build/pcap_to_ids; else ./build/$$t; fi; \
	done
	./build/windowed_walkthrough
	bash tests/test_blocks_option.sh ./build/windowed_experiment
	bash tests/test_trace_input.sh ./build/windowed_experiment ./build/write_workload_stream
	bash tests/test_certification_columns.sh ./build/windowed_experiment ./build/batch_benchmark
	bash tests/test_batch_timer_modes.sh ./build/batch_benchmark
	bash tests/test_invalid_options.sh

test-analysis:
	$(PYTHON) tests/test_analysis.py

windowed-walkthrough: build/windowed_walkthrough
	mkdir -p outputs/validation
	./$< --write-results

smoke: figure6-smoke windowed-smoke batch-benchmark-smoke

figure6-smoke: build/figure6_comparison
	mkdir -p outputs/smoke
	./$< --events 100000 --alphabet 500 --topk 20 --cs-width 512 --cs-depth 5 --validate --output outputs/smoke/figure6.csv
	$(PYTHON) scripts/plot_report.py smoke

windowed-smoke: build/windowed_experiment
	mkdir -p outputs/smoke
	./$< --events 200000 --alphabet 100 --window 20000 --counters 80 --topk 10 --query-interval 10000 --repeats 1 --alphas 1,1.5 --scenarios everything --validate --output outputs/smoke/window.csv
	$(PYTHON) scripts/check_periodic_csv.py outputs/smoke/window.csv --repeats 1

batch-benchmark-smoke: build/batch_benchmark
	mkdir -p outputs/smoke/benchmark
	./$< --events 200000 --alphabet 1000 --window 20000 --query-interval 10000 \
	  --counters 80 --topk 10 --alphas 1 --repeats 1 --rounds 2 --scenarios static,burst \
	  --output-dir outputs/smoke/benchmark
	$(PYTHON) scripts/analyze_benchmark.py --check-grid outputs/smoke/benchmark

ZIPF := --events 10000000 --alphabet 10000 --topk 100 --repeats 3 --stream-order iid --seed 2026
reproduce: build/figure6_comparison
	mkdir -p outputs/figure6
	./$< $(ZIPF) --ss-budget theory --cs-width 8192 --cs-depth 7 --output outputs/figure6/figure6_comparison.csv
	$(PYTHON) scripts/plot_report.py figure6

sensitivity-ss: sensitivity
sensitivity: build/figure6_comparison
	mkdir -p outputs/sensitivity
	./$< $(ZIPF) --ss-budget-sweep --validate --output outputs/sensitivity/ss_sweep.csv
	$(PYTHON) scripts/plot_report.py sensitivity

windowed: periodic-comparison challenging highcard
windowed-experiment: periodic-comparison
periodic-comparison: SCENARIOS = all
challenging: SCENARIOS = challenging
highcard: SCENARIOS = highcard
periodic-comparison challenging: M = 1600
highcard: M = 400
periodic-comparison challenging highcard: build/windowed_experiment
	mkdir -p outputs/windowed
	./$< --validate --counters $(M) --scenarios $(SCENARIOS) --output outputs/windowed/$@.csv --query-log outputs/windowed/$@.queries.csv
	$(PYTHON) scripts/check_periodic_csv.py outputs/windowed/$@.csv

verify-results:
	$(PYTHON) scripts/official.py

.PHONY: analysis
analysis:
	$(PYTHON) scripts/reanalyze.py

plots: verify-results
	$(PYTHON) scripts/plot_report.py official

regression: verify-results reproduce sensitivity windowed
	$(PYTHON) scripts/regression.py

clean:
	rm -rf build
