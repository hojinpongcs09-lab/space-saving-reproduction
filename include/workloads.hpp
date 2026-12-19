#pragma once

// Deterministic synthetic packet-ID streams shared by windowed_experiment and
// batch_benchmark. The four legacy scenarios (static/shift/gradual/overlap)
// are moved here verbatim from windowed_experiment.cpp; tests/test_workloads.cpp
// keeps a frozen copy of the legacy loop and checks bit-identical output.
//
// The "challenging" scenarios were pre-registered in
// docs/CHALLENGING_WORKLOADS.md BEFORE any of them was run. Their parameters
// are fixed functions of (W, k, alphabet) and must not be tuned after seeing
// results. Injected flows use fresh IDs strictly greater than `alphabet`, so
// they never collide with the Zipf background and detection metrics can track
// them via `tracked_id_begin`.

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

namespace workloads {

class ZipfSampler {
public:
    ZipfSampler(std::size_t alphabet, double alpha, std::uint32_t offset)
        : probability_(alphabet), alias_(alphabet), offset_(offset) {
        std::vector<long double> weights(alphabet), scaled(alphabet);
        long double sum = 0;
        for (std::size_t i = 0; i < alphabet; ++i) {
            weights[i] = std::pow(static_cast<long double>(i + 1), -alpha);
            sum += weights[i];
        }
        std::vector<std::size_t> small, large;
        for (std::size_t i = 0; i < alphabet; ++i) {
            scaled[i] = weights[i] * alphabet / sum;
            (scaled[i] < 1 ? small : large).push_back(i);
        }
        while (!small.empty() && !large.empty()) {
            const auto lo = small.back(); small.pop_back();
            const auto hi = large.back(); large.pop_back();
            probability_[lo] = static_cast<double>(scaled[lo]);
            alias_[lo] = static_cast<std::uint32_t>(hi);
            scaled[hi] += scaled[lo] - 1;
            (scaled[hi] < 1 ? small : large).push_back(hi);
        }
        for (auto i : large) { probability_[i] = 1; alias_[i] = static_cast<std::uint32_t>(i); }
        for (auto i : small) { probability_[i] = 1; alias_[i] = static_cast<std::uint32_t>(i); }
    }

    std::uint32_t sample(std::mt19937_64& rng) const {
        const auto i = std::uniform_int_distribution<std::size_t>(0, probability_.size() - 1)(rng);
        const auto u = std::generate_canonical<double, 53>(rng);
        const auto rank = u < probability_[i] ? i : alias_[i];
        return offset_ + static_cast<std::uint32_t>(rank + 1);
    }

private:
    std::vector<double> probability_;
    std::vector<std::uint32_t> alias_;
    std::uint32_t offset_;
};

inline const std::vector<std::string>& legacy_scenarios() {
    static const std::vector<std::string> s{"static", "shift", "gradual", "overlap"};
    return s;
}

inline const std::vector<std::string>& challenging_scenarios() {
    static const std::vector<std::string> s{"switching", "burst", "neartie", "repeated", "highcard"};
    return s;
}

inline bool is_legacy(const std::string& s) {
    const auto& v = legacy_scenarios();
    return std::find(v.begin(), v.end(), s) != v.end();
}

inline bool is_challenging(const std::string& s) {
    const auto& v = challenging_scenarios();
    return std::find(v.begin(), v.end(), s) != v.end();
}

// Pre-registered parameters (docs/CHALLENGING_WORKLOADS.md). Lengths are
// fractions of W so that changing W keeps the same relation to the reset
// period (W) and block sizes (W/B). Defaults are the main-grid values; the
// factor sweeps override exactly one or two of them (documented in advance).
struct ChallengingParams {
    // switching: every switching_period_w*W packets a fresh set of hot IDs
    // (default k/2) takes switching_share of traffic. At 0.75W every switch
    // aligns with B=4 and B=8 boundaries, but only alternate switches align
    // with B=2. Every fourth switch coincides with a periodic reset.
    double switching_period_w = 0.75;
    double switching_share = 0.20;
    std::size_t switching_hot_ids = 0;        // 0 -> max(1, k/2)
    // burst: periods of (burst_length_w + burst_jitter_w)*W packets; in each,
    // a burst of burst_length_w*W packets starts at a uniformly random offset
    // in [0, burst_jitter_w*W]; burst_ids fresh IDs share burst_share of the
    // traffic during the burst.
    double burst_length_w = 0.20;
    double burst_jitter_w = 0.40;
    double burst_share = 0.30;
    std::size_t burst_ids = 5;
    // neartie: neartie_ids (default 2k) fresh plateau IDs share neartie_share
    // of traffic uniformly, so the k-th boundary is a many-way near-tie whose
    // gaps are only sampling noise.
    double neartie_share = 0.20;
    std::size_t neartie_ids = 0;              // 0 -> 2k
    // repeated: every repeated_epoch_w*W packets the rank->ID mapping is
    // rotated by a fresh uniformly random non-zero offset.
    double repeated_epoch_w = 1.30;
    // highcard: highcard_unique_share of packets carry a never-repeated
    // fresh ID (mouse/scan traffic) mixed with the Zipf background.
    double highcard_unique_share = 0.50;

    std::string describe(const std::string& scenario) const {
        std::string out;
        auto add = [&](const char* k, double v) {
            if (!out.empty()) out += ';';
            std::string num = std::to_string(v);
            num.erase(num.find_last_not_of('0') + 1);
            if (!num.empty() && num.back() == '.') num.pop_back();
            out += std::string(k) + "=" + num;
        };
        // Keys are parsed by scripts/analyze_accuracy.py (no commas: CSV field).
        if (scenario == "switching") {
            add("period_w", switching_period_w);
            add("share", switching_share);
            add("hot_ids", static_cast<double>(switching_hot_ids));   // 0 = k/2
        } else if (scenario == "burst") {
            add("length_w", burst_length_w);
            add("jitter_w", burst_jitter_w);
            add("share", burst_share);
            add("ids", static_cast<double>(burst_ids));
        } else if (scenario == "neartie") {
            add("share", neartie_share);
            add("ids", static_cast<double>(neartie_ids));             // 0 = 2k
        } else if (scenario == "repeated") {
            add("epoch_w", repeated_epoch_w);
        } else if (scenario == "highcard") {
            add("unique_share", highcard_unique_share);
        }
        return out;   // legacy scenarios: empty
    }
};

// [start, end) packet positions of one injected episode. first_id/ids is the
// fresh ID range; for `repeated`, first_id holds the rotation offset, ids = 0.
struct Episode {
    std::uint64_t start = 0;
    std::uint64_t end = 0;
    std::uint32_t first_id = 0;
    std::uint32_t ids = 0;
};

struct Stream {
    std::vector<std::uint32_t> data;
    std::uint64_t seed = 0;              // seed actually used for the mt19937_64
    std::uint64_t shift_at = 0;          // legacy only: events/2 + window/2
    // IDs >= tracked_id_begin are "new" flows for detection-delay metrics;
    // UINT32_MAX disables detection metrics for the scenario.
    std::uint32_t tracked_id_begin = std::numeric_limits<std::uint32_t>::max();
    std::uint32_t max_id = 0;            // largest ID that can appear
    std::vector<Episode> episodes;
};

// Per-scenario stream seed. Legacy derivation is unchanged from
// windowed_experiment.cpp @ cabdc85 (static: base; others: base ^ golden).
// Challenging: base ^ (0xd1b54a32d192ed03 * (index + 1)), as pre-registered.
inline std::uint64_t scenario_seed(const std::string& scenario, std::uint64_t base) {
    if (scenario == "static") return base;
    if (is_legacy(scenario)) return base ^ 0x9e3779b97f4a7c15ULL;
    const auto& v = challenging_scenarios();
    const auto it = std::find(v.begin(), v.end(), scenario);
    if (it == v.end()) throw std::invalid_argument("unknown scenario: " + scenario);
    const auto index = static_cast<std::uint64_t>(it - v.begin());
    return base ^ (0xd1b54a32d192ed03ULL * (index + 1));
}

// Length (packets) of a fraction of W, rounded to nearest, at least 1.
inline std::size_t frac_len(double fraction, std::size_t window) {
    if (!(fraction > 0) || !std::isfinite(fraction))
        throw std::invalid_argument("workload length fraction must be positive");
    const auto len = std::llround(fraction * static_cast<double>(window));
    return static_cast<std::size_t>(std::max<long long>(1, len));
}

// Verbatim move of the legacy loop (windowed_experiment.cpp @ cabdc85).
inline Stream generate_legacy(const std::string& scenario, std::size_t events,
                              std::size_t alphabet, std::size_t window, std::size_t topk,
                              double alpha, std::uint64_t seed) {
    Stream s;
    s.seed = seed;
    const std::size_t half = alphabet / 2;
    const std::uint64_t shift_at = events / 2 + window / 2;
    s.shift_at = shift_at;
    s.tracked_id_begin = static_cast<std::uint32_t>(half + 1);
    s.max_id = static_cast<std::uint32_t>(alphabet);
    ZipfSampler static_sampler(alphabet, alpha, 0);
    ZipfSampler old_sampler(half, alpha, 0);
    ZipfSampler new_sampler(half, alpha, static_cast<std::uint32_t>(half));

    std::mt19937_64 rng(seed);
    std::vector<std::uint32_t>& data = s.data;
    data.resize(events);
    for (std::size_t i = 0; i < events; ++i) {
        if(scenario=="static") data[i]=static_sampler.sample(rng);
        else {
            bool after=i+1>shift_at;
            if(scenario=="gradual" && after) {
                const double p=std::min(1.0,double(i+1-shift_at)/window);
                after=std::generate_canonical<double,53>(rng)<p;
            }
            data[i]=after?new_sampler.sample(rng):old_sampler.sample(rng);
            // Keep half of the old top-k ranks unchanged after the shift.
            if(scenario=="overlap" && after && data[i]<=half+topk/2)
                data[i]-=static_cast<std::uint32_t>(half);
        }
    }
    return s;
}

inline Stream generate_challenging(const std::string& scenario, std::size_t events,
                                   std::size_t alphabet, std::size_t window, std::size_t topk,
                                   double alpha, std::uint64_t seed, const ChallengingParams& p) {
    if (!is_challenging(scenario)) throw std::invalid_argument("unknown scenario: " + scenario);
    if (events == 0 || window == 0 || alphabet == 0 || topk == 0)
        throw std::invalid_argument("events, window, alphabet and topk must be positive");
    if (static_cast<std::uint64_t>(alphabet) + events + 1 >= std::numeric_limits<std::uint32_t>::max())
        throw std::invalid_argument("alphabet + events exceeds the 32-bit ID space");
    Stream s;
    s.seed = seed;
    s.data.resize(events);
    s.tracked_id_begin = static_cast<std::uint32_t>(alphabet + 1);
    std::mt19937_64 rng(seed);
    auto unit = [](std::mt19937_64& r) { return std::generate_canonical<double, 53>(r); };
    const ZipfSampler background(alphabet, alpha, 0);
    std::uint32_t next_fresh = static_cast<std::uint32_t>(alphabet + 1);

    if (scenario == "switching") {
        const std::size_t period = frac_len(p.switching_period_w, window);
        const std::size_t hot = p.switching_hot_ids ? p.switching_hot_ids : std::max<std::size_t>(1, topk / 2);
        std::uint32_t hot_begin = 0;
        for (std::size_t i = 0; i < events; ++i) {
            if (i % period == 0) {
                hot_begin = next_fresh;
                next_fresh += static_cast<std::uint32_t>(hot);
                s.episodes.push_back({i, std::min<std::uint64_t>(events, i + period), hot_begin,
                                      static_cast<std::uint32_t>(hot)});
            }
            if (unit(rng) < p.switching_share)
                s.data[i] = hot_begin + static_cast<std::uint32_t>(
                    std::uniform_int_distribution<std::size_t>(0, hot - 1)(rng));
            else
                s.data[i] = background.sample(rng);
        }
    } else if (scenario == "burst") {
        const std::size_t length = frac_len(p.burst_length_w, window);
        const std::size_t jitter = frac_len(p.burst_jitter_w, window);
        const std::size_t period = length + jitter;
        if (p.burst_ids == 0) throw std::invalid_argument("burst_ids must be positive");
        std::size_t burst_start = 0;
        std::uint32_t burst_begin = 0;
        for (std::size_t i = 0; i < events; ++i) {
            if (i % period == 0) {
                burst_start = i + std::uniform_int_distribution<std::size_t>(0, jitter)(rng);
                burst_begin = next_fresh;
                next_fresh += static_cast<std::uint32_t>(p.burst_ids);
                if (burst_start < events)
                    s.episodes.push_back({burst_start, std::min<std::uint64_t>(events, burst_start + length),
                                          burst_begin, static_cast<std::uint32_t>(p.burst_ids)});
            }
            const bool in_burst = i >= burst_start && i < burst_start + length;
            if (in_burst && unit(rng) < p.burst_share)
                s.data[i] = burst_begin + static_cast<std::uint32_t>(
                    std::uniform_int_distribution<std::size_t>(0, p.burst_ids - 1)(rng));
            else
                s.data[i] = background.sample(rng);
        }
    } else if (scenario == "neartie") {
        const std::size_t plateau = p.neartie_ids ? p.neartie_ids : 2 * topk;
        const std::uint32_t plateau_begin = next_fresh;
        next_fresh += static_cast<std::uint32_t>(plateau);
        for (std::size_t i = 0; i < events; ++i) {
            if (unit(rng) < p.neartie_share)
                s.data[i] = plateau_begin + static_cast<std::uint32_t>(
                    std::uniform_int_distribution<std::size_t>(0, plateau - 1)(rng));
            else
                s.data[i] = background.sample(rng);
        }
        // Plateau IDs are present from the start; no "new flow" to detect.
        s.tracked_id_begin = std::numeric_limits<std::uint32_t>::max();
    } else if (scenario == "repeated") {
        if (alphabet < 2) throw std::invalid_argument("repeated requires alphabet >= 2");
        const std::size_t epoch = frac_len(p.repeated_epoch_w, window);
        std::size_t rotation = 0;
        for (std::size_t i = 0; i < events; ++i) {
            if (i % epoch == 0) {
                if (i != 0) rotation = std::uniform_int_distribution<std::size_t>(1, alphabet - 1)(rng);
                s.episodes.push_back({i, std::min<std::uint64_t>(events, i + epoch),
                                      static_cast<std::uint32_t>(rotation), 0});
            }
            const std::size_t rank = background.sample(rng) - 1;   // 0-based
            s.data[i] = static_cast<std::uint32_t>((rank + rotation) % alphabet + 1);
        }
        s.tracked_id_begin = std::numeric_limits<std::uint32_t>::max();
    } else { // highcard
        for (std::size_t i = 0; i < events; ++i) {
            if (unit(rng) < p.highcard_unique_share) s.data[i] = next_fresh++;
            else s.data[i] = background.sample(rng);
        }
        // Unique IDs have frequency 1 and never become heavy.
        s.tracked_id_begin = std::numeric_limits<std::uint32_t>::max();
    }
    s.max_id = std::max<std::uint32_t>(static_cast<std::uint32_t>(alphabet), next_fresh - 1);
    return s;
}

inline Stream generate(const std::string& scenario, std::size_t events,
                       std::size_t alphabet, std::size_t window, std::size_t topk,
                       double alpha, std::uint64_t base_seed,
                       const ChallengingParams& params = {}) {
    const auto seed = scenario_seed(scenario, base_seed);
    if (is_legacy(scenario))
        return generate_legacy(scenario, events, alphabet, window, topk, alpha, seed);
    return generate_challenging(scenario, events, alphabet, window, topk, alpha, seed, params);
}

// Base seed per (alpha index, repeat); unchanged from windowed_experiment.
inline std::uint64_t base_seed(std::uint64_t seed, std::size_t alpha_index, std::size_t repeat) {
    return seed + alpha_index * 1000003ULL + repeat * 1009ULL;
}

// Parse "all" (legacy four, historical meaning), "challenging", "everything",
// a single name, or a comma-separated list.
inline std::vector<std::string> parse_scenarios(const std::string& spec) {
    std::vector<std::string> out;
    auto add = [&](const std::vector<std::string>& v) { out.insert(out.end(), v.begin(), v.end()); };
    std::size_t start = 0;
    while (start <= spec.size()) {
        const auto comma = spec.find(',', start);
        const auto token = spec.substr(start, comma == std::string::npos ? std::string::npos : comma - start);
        if (token == "all") add(legacy_scenarios());
        else if (token == "challenging") add(challenging_scenarios());
        else if (token == "everything") { add(legacy_scenarios()); add(challenging_scenarios()); }
        else if (is_legacy(token) || is_challenging(token)) out.push_back(token);
        else throw std::invalid_argument("unknown scenario: " + token);
        if (comma == std::string::npos) break;
        start = comma + 1;
    }
    std::vector<std::string> unique;
    for (const auto& s : out)
        if (std::find(unique.begin(), unique.end(), s) == unique.end()) unique.push_back(s);
    return unique;
}

} // namespace workloads
