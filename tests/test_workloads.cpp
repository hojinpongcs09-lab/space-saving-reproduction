// Regression and property tests for include/workloads.hpp.
// Checks stay active under -DNDEBUG (CHECK, not assert).

#include "workloads.hpp"

#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <random>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

namespace {
int failures = 0;
#define CHECK(cond) do { if (!(cond)) { ++failures; \
    std::cerr << "CHECK failed: " #cond " at line " << __LINE__ << "\n"; } } while (0)

// ---- Frozen copy of the legacy generator: windowed_experiment.cpp @ cabdc85.
// Do NOT edit; it is the reference the refactored generator must match.
class FrozenZipf {
public:
    FrozenZipf(std::size_t alphabet, double alpha, std::uint32_t offset)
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

std::vector<std::uint32_t> frozen_legacy(const std::string& scenario, std::size_t events,
                                         std::size_t alphabet, std::size_t window,
                                         std::size_t topk, double alpha, std::uint64_t seed) {
    const std::size_t half = alphabet / 2;
    const std::uint64_t shift_at = events / 2 + window / 2;
    FrozenZipf static_sampler(alphabet, alpha, 0);
    FrozenZipf old_sampler(half, alpha, 0);
    FrozenZipf new_sampler(half, alpha, static_cast<std::uint32_t>(half));
    std::mt19937_64 rng(seed);
    std::vector<std::uint32_t> data(events);
    for (std::size_t i = 0; i < events; ++i) {
        if(scenario=="static") data[i]=static_sampler.sample(rng);
        else {
            bool after=i+1>shift_at;
            if(scenario=="gradual" && after) {
                const double p=std::min(1.0,double(i+1-shift_at)/window);
                after=std::generate_canonical<double,53>(rng)<p;
            }
            data[i]=after?new_sampler.sample(rng):old_sampler.sample(rng);
            if(scenario=="overlap" && after && data[i]<=half+topk/2)
                data[i]-=static_cast<std::uint32_t>(half);
        }
    }
    return data;
}
// ---- end frozen copy

void test_legacy_bit_identical() {
    // Includes the default experiment shape (N=2M, A=10K, W=100K, k=20) and a
    // small odd shape; seeds follow the historical derivation.
    struct Shape { std::size_t n, a, w, k; };
    for (const Shape sh : {Shape{2000000, 10000, 100000, 20}, Shape{30000, 100, 5000, 7}}) {
        const std::vector<double> alphas{1.0, 1.5, 2.0};
        for (std::size_t ai = 0; ai < alphas.size(); ++ai) {
            for (std::size_t repeat = 0; repeat < 3; ++repeat) {
                const auto base = workloads::base_seed(2026, ai, repeat);
                CHECK(base == 2026 + ai * 1000003ULL + repeat * 1009ULL);
                for (const auto& sc : workloads::legacy_scenarios()) {
                    const std::uint64_t legacy_seed =
                        sc == "static" ? base : (base ^ 0x9e3779b97f4a7c15ULL);
                    const auto s = workloads::generate(sc, sh.n, sh.a, sh.w, sh.k, alphas[ai], base);
                    CHECK(s.seed == legacy_seed);
                    CHECK(s.shift_at == sh.n / 2 + sh.w / 2);
                    CHECK(s.tracked_id_begin == sh.a / 2 + 1);
                    CHECK(s.episodes.empty());
                    const bool same = s.data == frozen_legacy(sc, sh.n, sh.a, sh.w, sh.k, alphas[ai], legacy_seed);
                    CHECK(same);
                    if (!same) std::cerr << "  legacy mismatch: " << sc << " alpha=" << alphas[ai]
                                         << " repeat=" << repeat << " n=" << sh.n << "\n";
                }
                if (sh.n > 100000 && repeat > 0) break;   // keep runtime modest
            }
        }
    }
}

void test_legacy_semantics() {
    const std::size_t n = 200000, a = 1000, w = 20000, k = 10, half = a / 2;
    const auto shift_at = n / 2 + w / 2;
    for (const auto& sc : workloads::legacy_scenarios()) {
        const auto s = workloads::generate(sc, n, a, w, k, 1.0, 77);
        CHECK(s.data.size() == n);
        for (std::size_t i = 0; i < n; ++i) {
            const auto id = s.data[i];
            CHECK(id >= 1 && id <= a);
            if (sc == "static") continue;
            if (i + 1 <= shift_at) CHECK(id <= half);                         // before: old half
            else if (sc == "shift") CHECK(id > half);                         // after: new half
            else if (sc == "overlap") CHECK(id > half + k / 2 || id <= k / 2); // ranks 1..k/2 kept
            if (sc == "gradual" && i + 1 > shift_at + w) CHECK(id > half);    // fully mixed after W
            if (failures > 20) return;
        }
    }
}

void test_determinism_and_seeds() {
    for (const auto& sc : workloads::challenging_scenarios()) {
        const auto a = workloads::generate(sc, 120000, 1000, 20000, 10, 1.0, 5);
        const auto b = workloads::generate(sc, 120000, 1000, 20000, 10, 1.0, 5);
        const auto c = workloads::generate(sc, 120000, 1000, 20000, 10, 1.0, 6);
        CHECK(a.data == b.data);
        CHECK(a.data != c.data);
        CHECK(a.data.size() == 120000);
        // Each scenario gets its own stream seed, distinct from legacy ones.
        CHECK(a.seed != 5 && a.seed != (5 ^ 0x9e3779b97f4a7c15ULL));
        for (const auto& other : workloads::challenging_scenarios())
            if (other != sc) CHECK(workloads::scenario_seed(other, 5) != a.seed);
    }
}

double share_of(const std::vector<std::uint32_t>& d, std::size_t from, std::size_t to,
                std::uint32_t lo, std::uint32_t hi) {
    std::size_t c = 0;
    for (std::size_t i = from; i < to; ++i) c += (d[i] >= lo && d[i] < hi);
    return double(c) / double(to - from);
}

void test_switching() {
    const std::size_t n = 400000, a = 1000, w = 40000, k = 10;
    const auto s = workloads::generate("switching", n, a, w, k, 1.0, 11);
    const std::size_t period = 30000; // 0.75 W
    CHECK(s.tracked_id_begin == a + 1);
    CHECK(s.episodes.size() == (n + period - 1) / period);
    for (std::size_t e = 0; e < s.episodes.size(); ++e) {
        const auto& ep = s.episodes[e];
        CHECK(ep.start == e * period);
        CHECK(ep.ids == k / 2);
        CHECK(ep.first_id == a + 1 + e * (k / 2));
        if (ep.end - ep.start == period) {
            const double sh = share_of(s.data, ep.start, ep.end, ep.first_id, ep.first_id + ep.ids);
            CHECK(std::fabs(sh - 0.20) < 0.015);
        }
        // Hot IDs of an episode never appear outside it.
        for (std::size_t i = 0; i < n; i += 97)
            if (i < ep.start || i >= ep.end)
                CHECK(!(s.data[i] >= ep.first_id && s.data[i] < ep.first_id + ep.ids));
    }
    CHECK(s.max_id == a + s.episodes.size() * (k / 2));
}

void test_burst() {
    const std::size_t n = 600000, a = 1000, w = 50000, k = 10;
    const auto s = workloads::generate("burst", n, a, w, k, 1.5, 12);
    const std::size_t length = 10000, jitter = 20000, period = 30000;
    CHECK(!s.episodes.empty());
    for (std::size_t e = 0; e < s.episodes.size(); ++e) {
        const auto& ep = s.episodes[e];
        const auto period_start = (ep.start / period) * period;
        CHECK(ep.start - period_start <= jitter);
        CHECK(ep.end - ep.start == std::min<std::uint64_t>(length, n - ep.start));
        CHECK(ep.ids == 5);
        if (ep.end - ep.start == length) {
            const double sh = share_of(s.data, ep.start, ep.end, ep.first_id, ep.first_id + ep.ids);
            CHECK(std::fabs(sh - 0.30) < 0.03);
        }
        // Outside the burst its IDs are absent.
        const auto lo = ep.first_id, hi = ep.first_id + ep.ids;
        CHECK(share_of(s.data, period_start, ep.start, lo, hi) == 0.0 || ep.start == period_start);
    }
    // Override: longer bursts lengthen the period accordingly.
    workloads::ChallengingParams p; p.burst_length_w = 0.5;
    const auto l = workloads::generate("burst", n, a, w, k, 1.5, 12, p);
    for (const auto& ep : l.episodes) CHECK(ep.end - ep.start == std::min<std::uint64_t>(25000, n - ep.start));
}

void test_neartie() {
    const std::size_t n = 500000, a = 1000, w = 50000, k = 10;
    const auto s = workloads::generate("neartie", n, a, w, k, 2.0, 13);
    const auto lo = static_cast<std::uint32_t>(a + 1), hi = static_cast<std::uint32_t>(a + 1 + 2 * k);
    CHECK(std::fabs(share_of(s.data, 0, n, lo, hi) - 0.20) < 0.005);
    std::unordered_map<std::uint32_t, std::size_t> c;
    for (auto id : s.data) if (id >= lo && id < hi) ++c[id];
    CHECK(c.size() == 2 * k);
    for (const auto& kv : c) CHECK(std::fabs(double(kv.second) / n - 0.20 / (2 * k)) < 0.002);
    CHECK(s.tracked_id_begin == UINT32_MAX);
    CHECK(s.max_id == hi - 1);
}

void test_repeated() {
    const std::size_t n = 300000, a = 1000, w = 20000, k = 10;
    const auto s = workloads::generate("repeated", n, a, w, k, 2.0, 14);
    const std::size_t epoch = 26000;
    CHECK(s.episodes.size() == (n + epoch - 1) / epoch);
    CHECK(s.episodes[0].first_id == 0);                  // first epoch unrotated
    for (std::size_t e = 0; e < s.episodes.size(); ++e) {
        const auto& ep = s.episodes[e];
        CHECK(ep.start == e * epoch);
        if (e) CHECK(ep.first_id >= 1 && ep.first_id <= a - 1);
        // With alpha=2 the most frequent ID in an epoch is rank 1 shifted.
        std::unordered_map<std::uint32_t, std::size_t> c;
        for (std::size_t i = ep.start; i < ep.end; ++i) ++c[s.data[i]];
        std::uint32_t best = 0; std::size_t best_c = 0;
        for (const auto& kv : c) if (kv.second > best_c) { best = kv.first; best_c = kv.second; }
        CHECK(best == (0 + ep.first_id) % a + 1);
    }
    for (auto id : s.data) CHECK(id >= 1 && id <= a);
}

void test_highcard() {
    const std::size_t n = 200000, a = 1000, w = 20000, k = 10;
    const auto s = workloads::generate("highcard", n, a, w, k, 1.0, 15);
    std::unordered_set<std::uint32_t> fresh;
    std::size_t fresh_count = 0;
    for (auto id : s.data) if (id > a) { ++fresh_count; CHECK(fresh.insert(id).second); }
    CHECK(std::fabs(double(fresh_count) / n - 0.5) < 0.01);
    CHECK(s.max_id == a + fresh_count);
}

void test_parse() {
    using V = std::vector<std::string>;
    CHECK(workloads::parse_scenarios("all") == (V{"static", "shift", "gradual", "overlap"}));
    CHECK(workloads::parse_scenarios("challenging") == workloads::challenging_scenarios());
    CHECK(workloads::parse_scenarios("burst,static,burst") == (V{"burst", "static"}));
    CHECK(workloads::parse_scenarios("everything").size() == 9);
    bool threw = false;
    try { workloads::parse_scenarios("nope"); } catch (const std::invalid_argument&) { threw = true; }
    CHECK(threw);
}
} // namespace

int main() {
    test_legacy_bit_identical();
    test_legacy_semantics();
    test_determinism_and_seeds();
    test_switching();
    test_burst();
    test_neartie();
    test_repeated();
    test_highcard();
    test_parse();
    if (failures) { std::cerr << failures << " workload check(s) failed\n"; return 1; }
    std::cout << "workload tests passed\n";
    return 0;
}
