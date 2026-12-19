#include "topk_metrics.hpp"
#include <limits>
#include "exact_sliding_window.hpp"
#include "space_saving.hpp"
#include "periodic_reset_space_saving.hpp"
#include "windowed_space_saving.hpp"
#include "workloads.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <memory>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

using Clock = std::chrono::steady_clock;
using space_saving::BlockWindowedSpaceSaving;
using space_saving::ExactSlidingWindow;
using space_saving::SpaceSaving;
using space_saving::PeriodicResetSpaceSaving;

namespace {
struct Options {
    std::size_t events = 2000000;
    std::size_t alphabet = 10000;
    std::size_t window = 100000;
    std::size_t counters = 1600;
    std::size_t topk = 20;
    std::size_t query_interval = 50000;
    std::size_t repeats = 3;
    std::uint64_t seed = 2026;
    std::vector<double> alphas{1.0, 1.5, 2.0};
    std::vector<std::size_t> blocks{2, 4, 8};
    std::string scenarios = "all";
    std::string output = "results/windowed/windowed_comparison.csv";
    std::string query_log;                 // optional per-query CSV
    std::string episode_log;               // optional injected-episode CSV
    bool validate = false;
    // External ID stream (real-trace experiment, A5): raw little-endian
    // uint32 IDs >= 1, as written by build/pcap_to_ids.
    std::string trace_file;
    std::string trace_label;
    bool events_set = false;
    workloads::ChallengingParams params;   // challenging scenarios only
    std::vector<std::string> scenario_list;
};

double fraction(const std::string& value) {
    std::size_t end = 0;
    const double v = std::stod(value, &end);
    if (end != value.size() || !std::isfinite(v) || v <= 0)
        throw std::invalid_argument("expected positive number: " + value);
    return v;
}

std::size_t positive(const std::string& value) {
    std::size_t end = 0;
    const auto parsed = std::stoull(value, &end);
    if (end != value.size() || parsed == 0)
        throw std::invalid_argument("expected positive integer: " + value);
    return static_cast<std::size_t>(parsed);
}

void check_blocks(const Options& o);

Options parse(int argc, char** argv) {
    Options o;
    for (int i = 1; i < argc; ++i) {
        const std::string key = argv[i];
        if (key == "--help" || key == "-h") {
            std::cout << R"(Block-windowed Space-Saving experiment
  --events N             stream length (default 2,000,000)
  --alphabet A           flow ID count (default 10,000; dynamic uses two halves)
  --window W             packet-count window (default 100,000)
  --counters M           total Space-Saving counter budget (default 1,600)
  --topk K               query size (default 20)
  --query-interval Q     common query interval (default 50,000)
  --repeats R            seeds per scenario/alpha (default 3)
  --seed S               base random seed (default 2026)
  --alphas CSV           Zipf alpha values (default 1,1.5,2)
  --scenarios LIST       all (= legacy four, historical meaning) |
                         challenging (= the five new ones) | everything |
                         comma list of static,shift,gradual,overlap,
                         switching,burst,neartie,repeated,highcard
  --output PATH          output CSV
  --query-log PATH       optional per-query, per-method CSV
  --episode-log PATH     optional CSV of injected hot-flow episodes
  --validate             validate data structures and every frequency bound
  --blocks LIST          block counts B of the block-based methods (default
                         2,4,8); query alignment is required only for these

External ID stream (real-trace experiment, docs/REAL_TRACE.md, A5):
  --trace-file PATH      raw little-endian uint32 IDs (>= 1), e.g. from
                         build/pcap_to_ids; replaces the generated workloads.
                         One run: scenario=trace, alpha=0, repeat=0, seed=0,
                         alphabet = largest ID; --events N uses the first N IDs
                         (default: the whole file). --alphas/--repeats/
                         --scenarios/--seed are ignored.
  --trace-label TEXT     written to the workload_params column (no commas),
                         e.g. key=5tuple;segment=1

Challenging-workload overrides (defaults pre-registered in
docs/CHALLENGING_WORKLOADS.md; lengths are fractions of W):
  --switch-period-w F (0.75)  --switch-share F (0.2)
  --burst-length-w F (0.2)    --burst-jitter-w F (0.4)  --burst-share F (0.3)
  --neartie-share F (0.2)     --repeated-epoch-w F (1.3)
  --highcard-share F (0.5)

Scenarios:
  static: one Zipf distribution over the full alphabet.
  shift:  at shift_at = events/2 + window/2, the active flow-ID half changes.
  gradual: linearly mix old/new halves over one window after shift_at.
  overlap: abrupt shift, retaining the first floor(k/2) ranks' original IDs.
  switching/burst/neartie/repeated/highcard: see docs/CHALLENGING_WORKLOADS.md.

Methods:
  Cumulative-SpaceSaving: one summary over the entire history.
  Periodic-Reset-SpaceSaving: one summary reset every W packets; its
    coverage is only (t mod W) packets at intermediate query points.
    At multiples of W, query happens BEFORE the next interval is reset.
  Naive-Block-Merge: sum only stored per-block counts; missing entries add zero.
  Bound-Aware-Block-Merge: merge conservative per-block lower/upper bounds;
    rank candidates by interval midpoint and certify Top-k membership only
    under strict separation from all excluded candidates and unseen IDs.
  Exact Sliding Window is the evaluation oracle, not an approximate method.

Queries occur at common packet positions divisible by query_interval, after
at least one full window. query_interval must align with every block size.
)";
            std::exit(0);
        }
        if (key == "--validate") { o.validate = true; continue; }
        if (i + 1 >= argc) throw std::invalid_argument("missing value for " + key);
        const std::string value = argv[++i];
        if (key == "--events") { o.events = positive(value); o.events_set = true; }
        else if (key == "--trace-file") o.trace_file = value;
        else if (key == "--trace-label") o.trace_label = value;
        else if (key == "--alphabet") o.alphabet = positive(value);
        else if (key == "--window") o.window = positive(value);
        else if (key == "--counters") o.counters = positive(value);
        else if (key == "--topk") o.topk = positive(value);
        else if (key == "--query-interval") o.query_interval = positive(value);
        else if (key == "--repeats") o.repeats = positive(value);
        else if (key == "--seed") o.seed = std::stoull(value);
        else if (key == "--output") o.output = value;
        else if (key == "--scenarios") o.scenarios = value;
        else if (key == "--query-log") o.query_log = value;
        else if (key == "--episode-log") o.episode_log = value;
        else if (key == "--switch-period-w") o.params.switching_period_w = fraction(value);
        else if (key == "--switch-share") o.params.switching_share = fraction(value);
        else if (key == "--burst-length-w") o.params.burst_length_w = fraction(value);
        else if (key == "--burst-jitter-w") o.params.burst_jitter_w = fraction(value);
        else if (key == "--burst-share") o.params.burst_share = fraction(value);
        else if (key == "--neartie-share") o.params.neartie_share = fraction(value);
        else if (key == "--repeated-epoch-w") o.params.repeated_epoch_w = fraction(value);
        else if (key == "--highcard-share") o.params.highcard_unique_share = fraction(value);
        else if (key == "--blocks") {
            o.blocks.clear();
            std::stringstream ss(value);
            std::string token;
            while (std::getline(ss, token, ',')) {
                const auto b = positive(token);
                if (std::find(o.blocks.begin(), o.blocks.end(), b) != o.blocks.end())
                    throw std::invalid_argument("duplicate block count: " + token);
                o.blocks.push_back(b);
            }
            if (o.blocks.empty()) throw std::invalid_argument("--blocks needs at least one value");
        }
        else if (key == "--alphas") {
            o.alphas.clear();
            std::stringstream ss(value);
            std::string token;
            while (std::getline(ss, token, ',')) {
                std::size_t end = 0;
                const double alpha = std::stod(token, &end);
                if (end != token.size() || !std::isfinite(alpha) || alpha < 0)
                    throw std::invalid_argument("invalid Zipf alpha: " + token);
                o.alphas.push_back(alpha);
            }
        } else {
            throw std::invalid_argument("unknown option: " + key);
        }
    }

    if (!o.trace_file.empty()) {
        // Trace mode: events/alphabet come from the file (checked in main).
        if (o.trace_label.find_first_of(",\n\r\"") != std::string::npos)
            throw std::invalid_argument("--trace-label must not contain commas, quotes or newlines");
        o.scenario_list = {"trace"};
        check_blocks(o);
        return o;
    }
    if (!o.trace_label.empty()) throw std::invalid_argument("--trace-label requires --trace-file");
    o.scenario_list = workloads::parse_scenarios(o.scenarios);
    for (double share : {o.params.switching_share, o.params.burst_share,
                         o.params.neartie_share, o.params.highcard_unique_share})
        if (share >= 1.0) throw std::invalid_argument("traffic shares must be < 1");
    if (o.alphabet < 2 || o.alphabet % 2 != 0 || o.alphabet >= UINT32_MAX)
        throw std::invalid_argument("alphabet must be even, >=2, and < UINT32_MAX");
    if (o.topk == 0 || o.topk > o.alphabet || o.counters < o.topk)
        throw std::invalid_argument("require 1 <= topk <= alphabet and counters >= topk");
    if (o.window == 0 || o.query_interval == 0 || o.events < o.window)
        throw std::invalid_argument("require events >= window > 0 and query interval > 0");
    if (o.alphas.empty()) throw std::invalid_argument("at least one alpha is required");
    check_blocks(o);
    return o;
}

void check_blocks(const Options& o) {
    for (auto b : o.blocks) {
        if (o.window % b || o.counters % b)
            throw std::invalid_argument("window and counter budget must be divisible by each B");
        const auto block_size = o.window / b;
        if (o.query_interval % block_size)
            throw std::invalid_argument("query interval must be divisible by every block size");
        if (o.counters / b == 0)
            throw std::invalid_argument("each block must receive at least one counter");
    }
}

struct MethodMetrics {
    double update_ms = 0;
    double query_ms = 0;
    double precision_sum = 0;
    double tie_precision_sum=0,tie_recall_sum=0,valid_sum=0;
    double recall_sum = 0;
    double certification_sum = 0;
    double order_certification_sum = 0;
    double bound_width_sum = 0;
    std::uint64_t bound_width_item_count = 0;
    std::uint64_t query_count = 0;
    std::uint64_t candidate_sum = 0;
    std::uint64_t aligned_query_count = 0;
    std::uint64_t full_window_query_count = 0;
    double window_coverage_sum = 0;
    double aligned_precision_sum = 0, aligned_recall_sum = 0;
    double aligned_tie_precision_sum = 0, aligned_tie_recall_sum = 0;
    double aligned_valid_sum = 0;
    std::uint64_t bound_violations = 0;
    std::size_t memory_bytes = 0;
    std::unordered_map<std::uint32_t, std::uint64_t> true_entry_time;
    std::unordered_map<std::uint32_t, std::uint64_t> detected_time;
};

std::unordered_set<std::uint32_t> to_set(const std::vector<space_saving::ExactCount>& top) {
    std::unordered_set<std::uint32_t> out;
    for (const auto& x : top) out.insert(x.element);
    return out;
}

template <class Candidate>
std::pair<double, double> score(const std::vector<Candidate>& returned,
                                const std::unordered_set<std::uint32_t>& truth) {
    std::size_t overlap = 0;
    for (const auto& x : returned) if (truth.count(x.element)) ++overlap;
    const double precision = returned.empty() ? 0.0 : static_cast<double>(overlap) / returned.size();
    const double recall = truth.empty() ? 0.0 : static_cast<double>(overlap) / truth.size();
    return {precision, recall};
}

std::vector<std::uint32_t> ids_of(const std::vector<space_saving::CountEstimate>& items) {
    std::vector<std::uint32_t> ids;
    ids.reserve(items.size());
    for (const auto& x : items) ids.push_back(x.element);
    return ids;
}
std::vector<std::uint32_t> ids_of(const std::vector<space_saving::NaiveWindowCandidate>& items) {
    std::vector<std::uint32_t> ids;
    ids.reserve(items.size());
    for (const auto& x : items) ids.push_back(x.element);
    return ids;
}
std::vector<std::uint32_t> ids_of(const std::vector<space_saving::WindowCountBounds>& items) {
    std::vector<std::uint32_t> ids;
    ids.reserve(items.size());
    for (const auto& x : items) ids.push_back(x.element);
    return ids;
}

void update_detection(MethodMetrics& metrics,
                      const std::vector<std::uint32_t>& returned,
                      const std::unordered_set<std::uint32_t>& true_top,
                      std::uint64_t packet_index,
                      std::uint32_t new_id_begin) {
    for (auto id : true_top) {
        if (id >= new_id_begin) metrics.true_entry_time.emplace(id, packet_index);
    }
    for (auto id : returned) {
        const auto it = metrics.true_entry_time.find(id);
        if (it != metrics.true_entry_time.end() && packet_index >= it->second && true_top.count(id))
            metrics.detected_time.emplace(id, packet_index);
    }
}

void validate_bounds(const BlockWindowedSpaceSaving& windowed,
                     const ExactSlidingWindow& exact,
                     const space_saving::WindowTopKResult& topk_result,
                     MethodMetrics& metrics) {
    const auto all_bounds = windowed.merged_bounds();
    std::unordered_map<std::uint32_t, space_saving::WindowCountBounds> by_id;
    by_id.reserve(all_bounds.size() * 2 + 1);
    for (const auto& b : all_bounds) by_id.emplace(b.element, b);

    // Every ID with positive window frequency is in exact.counts(); this
    // covers fresh IDs > alphabet used by the challenging workloads.
    for (const auto& kv : exact.counts()) {
        const auto id = kv.first;
        const auto truth = kv.second;
        const auto it = by_id.find(id);
        if (it == by_id.end()) {
            if (truth > topk_result.unseen_upper_bound) ++metrics.bound_violations;
        } else if (truth < it->second.lower_bound || truth > it->second.upper_bound) {
            ++metrics.bound_violations;
        }
    }
    // An ID absent from exact.counts() has true window frequency 0. It still
    // violates its interval if it is a merged candidate with lower bound > 0
    // (an earlier loop over 1..alphabet checked this only for IDs <= alphabet).
    for (const auto& b : all_bounds)
        if (b.lower_bound > 0 && exact.count(b.element) == 0) ++metrics.bound_violations;
}

struct RunRow {
    std::string scenario;
    double alpha = 0;
    std::size_t repeat = 0;
    std::uint64_t seed = 0;
    std::string method;
    std::size_t blocks = 0;
    std::size_t per_block_counters = 0;
    std::size_t events = 0, alphabet = 0, window = 0, counters = 0, topk = 0;
    std::size_t query_interval = 0;
    std::uint64_t shift_at = 0;
    std::uint64_t query_count = 0;
    double update_ms = 0, query_ms = 0, precision = 0, recall = 0;
    double tie_precision=0,tie_recall=0,valid_rate=0;
    double observed_window_fraction=0,full_window_query_rate=0;
    std::uint64_t aligned_query_count=0;
    double aligned_precision=0, aligned_recall=0, aligned_tie_precision=0;
    double aligned_tie_recall=0, aligned_topk_set_valid_rate=0;
    double certification_rate = 0, order_certification_rate = 0, avg_bound_width = 0;
    double detection_coverage = 0, avg_detection_delay = 0;
    std::uint64_t missed_entries = 0, bound_violations = 0;
    double avg_candidates = 0;
    std::size_t memory_bytes = 0;
    std::string workload_params;
};

RunRow finalize(const MethodMetrics& m, const Options& o, const std::string& scenario,
                double alpha, std::size_t repeat, std::uint64_t seed,
                const std::string& method, std::size_t blocks,
                std::uint64_t shift_at, const std::string& params_text) {
    RunRow row;
    row.scenario = scenario; row.alpha = alpha; row.repeat = repeat; row.seed = seed;
    row.method = method; row.blocks = blocks;
    row.per_block_counters = blocks ? o.counters / blocks : o.counters;
    row.events = o.events; row.alphabet = o.alphabet; row.window = o.window;
    row.counters = o.counters; row.topk = o.topk; row.query_interval = o.query_interval;
    row.shift_at = shift_at; row.query_count = m.query_count;
    row.aligned_query_count = m.aligned_query_count;
    row.update_ms = m.update_ms; row.query_ms = m.query_ms;
    if (m.query_count) {
        row.precision = m.precision_sum / m.query_count;
        row.recall = m.recall_sum / m.query_count;
        row.tie_precision=m.tie_precision_sum/m.query_count;
        row.tie_recall=m.tie_recall_sum/m.query_count;
        row.valid_rate=m.valid_sum/m.query_count;
        row.certification_rate = m.certification_sum / m.query_count;
        row.order_certification_rate = m.order_certification_sum / m.query_count;
        row.avg_bound_width = m.bound_width_item_count ? m.bound_width_sum / m.bound_width_item_count : 0.0;
        row.avg_candidates = static_cast<double>(m.candidate_sum) / m.query_count;
        row.observed_window_fraction = m.window_coverage_sum / m.query_count;
        row.full_window_query_rate = static_cast<double>(m.full_window_query_count) / m.query_count;
    }
    if (m.aligned_query_count) {
        row.aligned_precision = m.aligned_precision_sum / m.aligned_query_count;
        row.aligned_recall = m.aligned_recall_sum / m.aligned_query_count;
        row.aligned_tie_precision = m.aligned_tie_precision_sum / m.aligned_query_count;
        row.aligned_tie_recall = m.aligned_tie_recall_sum / m.aligned_query_count;
        row.aligned_topk_set_valid_rate = m.aligned_valid_sum / m.aligned_query_count;
    } else {
        row.aligned_precision = row.aligned_recall = row.aligned_tie_precision =
            row.aligned_tie_recall = row.aligned_topk_set_valid_rate = std::numeric_limits<double>::quiet_NaN();
    }
    if(method!="Bound-Aware-Block-Merge") {
        row.certification_rate=row.order_certification_rate=row.avg_bound_width=std::numeric_limits<double>::quiet_NaN();
    }
    row.memory_bytes = m.memory_bytes;
    row.bound_violations = m.bound_violations;
    row.workload_params = params_text;

    if (scenario != "static" && !m.true_entry_time.empty()) {
        std::uint64_t delay_sum = 0;
        for (const auto& kv : m.true_entry_time) {
            const auto detected = m.detected_time.find(kv.first);
            if (detected == m.detected_time.end()) continue;
            delay_sum += detected->second - kv.second;
        }
        row.detection_coverage = static_cast<double>(m.detected_time.size()) / m.true_entry_time.size();
        row.avg_detection_delay = m.detected_time.empty() ? std::numeric_limits<double>::quiet_NaN() :
            static_cast<double>(delay_sum) / m.detected_time.size();
        row.missed_entries = m.true_entry_time.size() - m.detected_time.size();
    }
    if(scenario=="static" || m.true_entry_time.empty()) row.detection_coverage=row.avg_detection_delay=std::numeric_limits<double>::quiet_NaN();
    return row;
}

void write_row(std::ofstream& out, const RunRow& r) {
    out << r.scenario << ',' << r.alpha << ',' << r.repeat << ',' << r.seed << ',' << r.method << ','
        << r.blocks << ',' << r.per_block_counters << ',' << r.events << ',' << r.alphabet << ','
        << r.window << ',' << r.counters << ',' << r.topk << ',' << r.query_interval << ','
        << r.shift_at << ',' << r.query_count << ',' << r.update_ms << ',' << r.query_ms << ','
        << r.update_ms + r.query_ms << ',' << r.precision << ',' << r.recall << ','
        << r.certification_rate << ',' << r.order_certification_rate << ',' << r.avg_bound_width << ','
        << r.detection_coverage << ',' << r.avg_detection_delay << ',' << r.missed_entries << ','
        << r.bound_violations << ',' << r.avg_candidates << ',' << r.memory_bytes << ',' <<r.tie_precision<<','<<r.tie_recall<<','<<r.valid_rate<<','
        << r.observed_window_fraction << ',' << r.full_window_query_rate << ',' << r.aligned_query_count << ','
        << r.aligned_precision << ',' << r.aligned_recall << ',' << r.aligned_tie_precision << ','
        << r.aligned_tie_recall << ',' << r.aligned_topk_set_valid_rate << ','
        << r.workload_params << '\n';
}

struct Logs {
    std::ofstream query;
    std::ofstream episode;
};

// Runs every method over one stream and writes one CSV row per method.
void run_stream(const Options& o, const std::string& scenario, double alpha, std::size_t repeat,
                const workloads::Stream& stream, const std::string& params_text,
                std::ofstream& csv, Logs& logs) {
    const std::vector<std::uint32_t>& data = stream.data;
    const std::uint64_t seed = stream.seed;
    const std::uint64_t shift_at = workloads::is_legacy(scenario) ? stream.shift_at : 0;
    if (logs.episode.is_open())
        for (const auto& e : stream.episodes)
            logs.episode << scenario << ',' << alpha << ',' << repeat << ',' << seed << ','
                         << o.window << ',' << o.counters << ',' << params_text << ','
                         << e.start << ',' << e.end << ',' << e.first_id << ',' << e.ids << '\n';

    SpaceSaving cumulative(o.counters);
    PeriodicResetSpaceSaving periodic(o.window, o.counters);
    ExactSlidingWindow exact(o.window);
    const std::vector<std::size_t>& block_counts = o.blocks;   // --blocks (default 2,4,8)
    std::vector<std::unique_ptr<BlockWindowedSpaceSaving>> windowed;
    windowed.reserve(block_counts.size());
    for (auto b : block_counts)
        windowed.push_back(std::make_unique<BlockWindowedSpaceSaving>(o.window, b, o.counters));

    MethodMetrics cumulative_metrics;
    cumulative_metrics.memory_bytes = cumulative.allocated_bytes();
    MethodMetrics periodic_metrics;
    periodic_metrics.memory_bytes = periodic.allocated_bytes();
    std::vector<MethodMetrics> naive_metrics(block_counts.size()), bound_metrics(block_counts.size());
    for (std::size_t i = 0; i < block_counts.size(); ++i) {
        naive_metrics[i].memory_bytes = windowed[i]->allocated_bytes();
        bound_metrics[i].memory_bytes = windowed[i]->allocated_bytes();
    }

    const std::uint32_t new_id_begin = stream.tracked_id_begin;
    auto log_query = [&](const std::string& method, std::size_t blocks, std::uint64_t packet,
                         std::uint64_t span, const space_saving::TieMetrics& tie, double certified) {
        if (!logs.query.is_open()) return;
        logs.query << scenario << ',' << alpha << ',' << repeat << ',' << seed << ',' << o.window << ','
                   << o.counters << ',' << params_text << ',' << method << ',' << blocks << ','
                   << packet << ',' << (packet % o.window == 0 ? 1 : 0) << ',' << span << ','
                   << tie.precision << ',' << tie.recall << ',' << (tie.valid ? 1 : 0) << ',';
        if (std::isnan(certified)) logs.query << "nan"; else logs.query << certified;
        logs.query << '\n';
    };
    for (std::size_t i = 0; i < data.size(); ++i) {
        const std::uint32_t id = data[i];
        auto t0 = Clock::now();
        cumulative.update(id);
        auto t1 = Clock::now();
        cumulative_metrics.update_ms += std::chrono::duration<double, std::milli>(t1 - t0).count();
        t0 = Clock::now();
        periodic.update(id); // Reset before the first packet of the next W interval.
        t1 = Clock::now();
        periodic_metrics.update_ms += std::chrono::duration<double, std::milli>(t1 - t0).count();

        for (std::size_t b = 0; b < windowed.size(); ++b) {
            t0 = Clock::now();
            windowed[b]->update(id);
            t1 = Clock::now();
            const double elapsed = std::chrono::duration<double, std::milli>(t1 - t0).count();
            naive_metrics[b].update_ms += elapsed;
            bound_metrics[b].update_ms += elapsed;
        }
        exact.update(id);

        const std::uint64_t packet_index = i + 1;
        if (packet_index < o.window || packet_index % o.query_interval != 0) continue;

        const auto truth_top = exact.query_top_k(o.topk);
        const auto truth_set = to_set(truth_top);
        const auto kth=truth_top.empty()?0:truth_top.back().count;
        std::size_t mandatory=0;
        for(auto& x:truth_top) mandatory+=x.count>kth;
        // Common oracle and query positions for all methods. Periodic Reset is
        // intentionally partial-window at non-multiples of W, not mislabeled
        // as an exact sliding-window method.
        auto add_accuracy=[&](MethodMetrics& m,const auto& items,std::uint64_t observed_span){
            const auto basic = score(items,truth_set);
            const auto tie=space_saving::tie_metrics(items,truth_top.size(),kth,mandatory,[&](auto id){return exact.count(id);});
            m.precision_sum+=basic.first; m.recall_sum+=basic.second;
            m.tie_precision_sum+=tie.precision; m.tie_recall_sum+=tie.recall; m.valid_sum+=tie.valid;
            m.window_coverage_sum+=static_cast<double>(observed_span)/o.window;
            if (observed_span == o.window) ++m.full_window_query_count;
            if (packet_index % o.window == 0) {
                ++m.aligned_query_count;
                m.aligned_precision_sum+=basic.first; m.aligned_recall_sum+=basic.second;
                m.aligned_tie_precision_sum+=tie.precision; m.aligned_tie_recall_sum+=tie.recall;
                m.aligned_valid_sum+=tie.valid;
            }
            return tie;
        };

        // Cumulative Space-Saving baseline.
        t0 = Clock::now();
        const auto cumulative_top = cumulative.query_top_k(o.topk);
        t1 = Clock::now();
        cumulative_metrics.query_ms += std::chrono::duration<double, std::milli>(t1 - t0).count();
        const auto cumulative_ids = ids_of(cumulative_top.elements);
        log_query("Cumulative-SpaceSaving", 0, packet_index, o.window,
                  add_accuracy(cumulative_metrics, cumulative_top.elements, o.window),
                  // Not applicable: guaranteed_topk_strict certifies the Top-k of
                  // the cumulative stream, not of the most recent W events.
                  std::numeric_limits<double>::quiet_NaN());
        for (const auto& x : cumulative_top.elements) {
            cumulative_metrics.bound_width_sum += static_cast<double>(x.error);
            ++cumulative_metrics.bound_width_item_count;
        }
        cumulative_metrics.candidate_sum += cumulative.monitored_count();
        ++cumulative_metrics.query_count;
        if (scenario != "static")
            update_detection(cumulative_metrics, cumulative_ids, truth_set, packet_index, new_id_begin);

        // Tumbling (periodic-reset) baseline. No reset occurs until the first
        // packet of the NEXT interval, so aligned queries include all W events.
        t0 = Clock::now();
        const auto periodic_top = periodic.query_top_k(o.topk);
        t1 = Clock::now();
        periodic_metrics.query_ms += std::chrono::duration<double, std::milli>(t1-t0).count();
        const auto periodic_ids = ids_of(periodic_top.elements);
        log_query("Periodic-Reset-SpaceSaving", 0, packet_index, periodic.active_span(),
                  add_accuracy(periodic_metrics, periodic_top.elements, periodic.active_span()),
                  std::numeric_limits<double>::quiet_NaN());
        periodic_metrics.candidate_sum += periodic.monitored_count();
        ++periodic_metrics.query_count;
        if (scenario != "static")
            update_detection(periodic_metrics, periodic_ids, truth_set, packet_index, new_id_begin);
        if (o.validate && !periodic.validate())
            throw std::runtime_error("periodic-reset invariant failed");

        for (std::size_t b = 0; b < windowed.size(); ++b) {
            if (!windowed[b]->ready())
                throw std::runtime_error("query point is not aligned for B=" + std::to_string(block_counts[b]));

            // Naive count-only merge.
            t0 = Clock::now();
            const auto naive_top = windowed[b]->query_top_k_naive(o.topk);
            t1 = Clock::now();
            naive_metrics[b].query_ms += std::chrono::duration<double, std::milli>(t1 - t0).count();
            const auto naive_ids = ids_of(naive_top);
            log_query("Naive-Block-Merge", block_counts[b], packet_index, o.window,
                      add_accuracy(naive_metrics[b], naive_top, o.window),
                      std::numeric_limits<double>::quiet_NaN());
            ++naive_metrics[b].query_count;
            if (scenario != "static")
                update_detection(naive_metrics[b], naive_ids, truth_set, packet_index, new_id_begin);

            // Bound-aware merge and certification.
            t0 = Clock::now();
            const auto bounded_top = windowed[b]->query_top_k(o.topk);
            t1 = Clock::now();
            bound_metrics[b].query_ms += std::chrono::duration<double, std::milli>(t1 - t0).count();
            const auto bounded_ids = ids_of(bounded_top.elements);
            log_query("Bound-Aware-Block-Merge", block_counts[b], packet_index, o.window,
                      add_accuracy(bound_metrics[b], bounded_top.elements, o.window),
                      bounded_top.membership_certified ? 1.0 : 0.0);
            bound_metrics[b].certification_sum += bounded_top.membership_certified ? 1.0 : 0.0;
            bound_metrics[b].order_certification_sum += bounded_top.order_certified ? 1.0 : 0.0;
            for (const auto& x : bounded_top.elements) {
                bound_metrics[b].bound_width_sum += static_cast<double>(x.width());
                ++bound_metrics[b].bound_width_item_count;
            }
            bound_metrics[b].candidate_sum += bounded_top.candidate_count;
            naive_metrics[b].candidate_sum += bounded_top.candidate_count;
            ++bound_metrics[b].query_count;
            if (scenario != "static")
                update_detection(bound_metrics[b], bounded_ids, truth_set, packet_index, new_id_begin);

            if (o.validate) {
                if (!windowed[b]->validate() || (b==0 && !exact.validate()))
                    throw std::runtime_error("window/exact data structure invariant failed");
                validate_bounds(*windowed[b], exact, bounded_top, bound_metrics[b]);
                if(bound_metrics[b].bound_violations) throw std::runtime_error("frequency bound violated");
                if (bounded_top.membership_certified) {
                    std::unordered_set<std::uint32_t> got(bounded_ids.begin(), bounded_ids.end());
                    if (got != truth_set)
                        throw std::runtime_error("Top-k certification produced an incorrect set");
                }
                if (bounded_top.order_certified) {
                    for (std::size_t i = 1; i < bounded_top.elements.size(); ++i) {
                        if (exact.count(bounded_top.elements[i - 1].element) <
                            exact.count(bounded_top.elements[i].element))
                            throw std::runtime_error("Top-k order certification is incorrect");
                    }
                }
            }
        }
    }

    for (std::size_t b = 0; b < block_counts.size(); ++b) {
        naive_metrics[b].memory_bytes = windowed[b]->allocated_bytes();
        bound_metrics[b].memory_bytes = windowed[b]->allocated_bytes();
    }

    write_row(csv, finalize(cumulative_metrics, o, scenario, alpha, repeat, seed,
                           "Cumulative-SpaceSaving", 0, shift_at, params_text));
    periodic_metrics.memory_bytes = periodic.allocated_bytes();
    write_row(csv, finalize(periodic_metrics, o, scenario, alpha, repeat, seed,
                           "Periodic-Reset-SpaceSaving", 0, shift_at, params_text));
    for (std::size_t b = 0; b < block_counts.size(); ++b) {
        write_row(csv, finalize(naive_metrics[b], o, scenario, alpha, repeat, seed,
                               "Naive-Block-Merge", block_counts[b], shift_at, params_text));
        write_row(csv, finalize(bound_metrics[b], o, scenario, alpha, repeat, seed,
                               "Bound-Aware-Block-Merge", block_counts[b], shift_at, params_text));
    }

    // Console summary: second listed B (B=4 for the default list), else the first.
    const std::size_t shown = block_counts.size() > 1 ? 1 : 0;
    const MethodMetrics& bm = bound_metrics[shown];
    std::cout << "scenario=" << scenario << " alpha=" << alpha << " repeat=" << repeat
              << " seed=" << seed << " queries=" << cumulative_metrics.query_count
              << " | cumulative P/R="
              << (cumulative_metrics.query_count ? cumulative_metrics.precision_sum / cumulative_metrics.query_count : 0)
              << "/" << (cumulative_metrics.query_count ? cumulative_metrics.recall_sum / cumulative_metrics.query_count : 0)
              << " | bound-aware B=" << block_counts[shown] << " P/R="
              << (bm.query_count ? bm.precision_sum / bm.query_count : 0)
              << "/" << (bm.query_count ? bm.recall_sum / bm.query_count : 0)
              << " cert="
              << (bm.query_count ? bm.certification_sum / bm.query_count : 0)
              << " violations=" << bm.bound_violations << "\n";
}

void run_one(const Options& o, const std::string& scenario, double alpha,
             std::size_t repeat, std::uint64_t base, std::ofstream& csv, Logs& logs) {
    // Stream generation is shared with batch_benchmark (include/workloads.hpp).
    // Legacy scenarios are bit-identical to the pre-refactor loop
    // (tests/test_workloads.cpp); seed = base for static, base^golden else.
    const auto stream = workloads::generate(scenario, o.events, o.alphabet, o.window,
                                            o.topk, alpha, base, o.params);
    run_stream(o, scenario, alpha, repeat, stream, o.params.describe(scenario), csv, logs);
}

// Reads raw little-endian uint32 IDs; all must be in [1, UINT32_MAX).
workloads::Stream read_trace(const std::string& path, std::size_t limit, bool use_limit) {
    std::ifstream f(path, std::ios::binary | std::ios::ate);
    if (!f) throw std::runtime_error("cannot open trace file: " + path);
    const auto bytes = static_cast<std::uint64_t>(f.tellg());
    if (bytes % 4) throw std::runtime_error("trace file size is not a multiple of 4: " + path);
    std::uint64_t n = bytes / 4;
    if (use_limit) {
        if (limit > n) throw std::runtime_error("--events exceeds the trace length (" + std::to_string(n) + ")");
        n = limit;
    }
    std::vector<unsigned char> raw(n * 4);
    f.seekg(0);
    f.read(reinterpret_cast<char*>(raw.data()), static_cast<std::streamsize>(raw.size()));
    if (!f) throw std::runtime_error("cannot read trace file: " + path);
    workloads::Stream s;
    s.data.resize(n);
    for (std::size_t i = 0; i < n; ++i) {
        const std::uint32_t id = std::uint32_t(raw[4 * i]) | (std::uint32_t(raw[4 * i + 1]) << 8) |
                                 (std::uint32_t(raw[4 * i + 2]) << 16) | (std::uint32_t(raw[4 * i + 3]) << 24);
        if (id == 0 || id == std::numeric_limits<std::uint32_t>::max())
            throw std::runtime_error("trace IDs must be in [1, 2^32-1): " + path);
        s.data[i] = id;
        s.max_id = std::max(s.max_id, id);
    }
    // seed 0, shift_at 0, no tracked IDs (detection metrics are NaN), no episodes.
    return s;
}

} // namespace

int main(int argc, char** argv) {
    try {
        Options o = parse(argc, argv);
        workloads::Stream trace;
        if (!o.trace_file.empty()) {
            trace = read_trace(o.trace_file, o.events, o.events_set);
            o.events = trace.data.size();
            o.alphabet = trace.max_id;
            if (o.events < o.window) throw std::invalid_argument("trace is shorter than one window");
            if (o.topk == 0 || o.counters < o.topk)
                throw std::invalid_argument("require topk >= 1 and counters >= topk");
        }
        std::ofstream csv(o.output);
        if (!csv) throw std::runtime_error("cannot open output CSV: " + o.output);
        csv << "scenario,alpha,repeat,seed,method,blocks,per_block_counters,events,alphabet,window,"
               "total_counters,topk,query_interval,shift_at,query_count,update_ms,query_ms,runtime_ms,"
               "precision,recall,certification_rate,order_certification_rate,avg_bound_width_per_returned_item,"
               "detection_coverage,avg_detection_delay_packets,missed_entries,bound_violations,"
               "avg_candidates,memory_bytes,tie_precision,tie_recall,topk_set_valid_rate,"
               "observed_window_fraction,full_window_query_rate,aligned_query_count,"
               "aligned_precision,aligned_recall,aligned_tie_precision,aligned_tie_recall,"
               "aligned_topk_set_valid_rate,workload_params\n";
        csv << std::fixed << std::setprecision(8);
        Logs logs;
        if (!o.query_log.empty()) {
            logs.query.open(o.query_log);
            if (!logs.query) throw std::runtime_error("cannot open query log: " + o.query_log);
            logs.query << "scenario,alpha,repeat,seed,window,total_counters,workload_params,method,blocks,"
                          "packet_index,aligned,observed_span,tie_precision,tie_recall,topk_set_valid,"
                          "membership_certified\n";
            logs.query << std::fixed << std::setprecision(6);
        }
        if (!o.episode_log.empty()) {
            logs.episode.open(o.episode_log);
            if (!logs.episode) throw std::runtime_error("cannot open episode log: " + o.episode_log);
            logs.episode << "scenario,alpha,repeat,seed,window,total_counters,workload_params,"
                            "start,end,first_id,ids\n";
        }

        if (!o.trace_file.empty()) {
            run_stream(o, "trace", 0.0, 0, trace, o.trace_label, csv, logs);
            std::cout << "Saved " << o.output << "\n";
            return 0;
        }
        for (std::size_t ai = 0; ai < o.alphas.size(); ++ai) {
            for (std::size_t repeat = 0; repeat < o.repeats; ++repeat) {
                const std::uint64_t base = workloads::base_seed(o.seed, ai, repeat);
                // Legacy order static, shift, gradual, overlap is preserved.
                for (const auto& scenario : o.scenario_list)
                    run_one(o, scenario, o.alphas[ai], repeat, base, csv, logs);
                csv.flush();
                if (logs.query.is_open()) logs.query.flush();
            }
        }
        std::cout << "Saved " << o.output << "\n";
    } catch (const std::exception& e) {
        std::cerr << "ERROR: " << e.what() << "\n";
        return 1;
    }
    return 0;
}
