// Randomized property tests against the exact sliding-window oracle.
// Covers: frequency bounds for every in-window ID, untracked-ID upper bound,
// block expiration, query readiness/alignment, naive scores vs bounds,
// membership/order certification soundness, and periodic-reset coverage.
// Uses the shared workload generator so the new scenarios are exercised too.
// Checks stay active under -DNDEBUG.

#include "exact_sliding_window.hpp"
#include "periodic_reset_space_saving.hpp"
#include "windowed_space_saving.hpp"
#include "workloads.hpp"

#include <cstdint>
#include <iostream>
#include <random>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

using space_saving::BlockWindowedSpaceSaving;
using space_saving::ExactSlidingWindow;
using space_saving::PeriodicResetSpaceSaving;

namespace {
int failures = 0;
long long checks = 0;
#define CHECK(cond) do { ++checks; if (!(cond)) { ++failures; if (failures < 30) \
    std::cerr << "CHECK failed: " #cond " at line " << __LINE__ << " (" << context << ")\n"; } } while (0)

std::string context;

void check_window(const BlockWindowedSpaceSaving& w, const ExactSlidingWindow& exact, std::size_t k) {
    const auto bounds = w.merged_bounds();
    const auto top = w.query_top_k(k);
    std::unordered_map<std::uint32_t, space_saving::WindowCountBounds> by_id;
    for (const auto& b : bounds) {
        CHECK(by_id.emplace(b.element, b).second);           // no duplicate candidates
        CHECK(b.lower_bound <= b.upper_bound);
        // Expiration: a candidate must have been seen inside the current window.
        CHECK(exact.count(b.element) >= 1);
    }
    CHECK(top.candidate_count == bounds.size());
    for (const auto& kv : exact.counts()) {
        const auto it = by_id.find(kv.first);
        if (it == by_id.end()) CHECK(kv.second <= top.unseen_upper_bound);
        else {
            CHECK(it->second.lower_bound <= kv.second);
            CHECK(kv.second <= it->second.upper_bound);
        }
    }
    // Naive score = sum of stored counts in blocks that track the ID, which
    // can never exceed the bound-aware upper bound for that ID.
    for (const auto& c : w.query_top_k_naive(bounds.size() ? bounds.size() : 1)) {
        const auto it = by_id.find(c.element);
        CHECK(it != by_id.end());
        if (it != by_id.end()) CHECK(c.score <= it->second.upper_bound);
    }
    CHECK(w.query_top_k_naive(k).size() == std::min(k, bounds.size()));
    // Returned top-k is the k best by midpoint.
    CHECK(top.elements.size() == std::min(k, bounds.size()));
    for (std::size_t i = 0; i < top.elements.size(); ++i) CHECK(top.elements[i].element == bounds[i].element);

    const auto truth = exact.query_top_k(k);
    if (top.membership_certified) {
        std::unordered_set<std::uint32_t> got, want;
        for (const auto& x : top.elements) got.insert(x.element);
        for (const auto& x : truth) want.insert(x.element);
        CHECK(got == want);
        // Strict certification implies the true top-k set is unique.
        const auto all = exact.query_top_k(k + 1);
        if (all.size() > k) CHECK(all[k - 1].count > all[k].count);
    }
    if (top.order_certified)
        for (std::size_t i = 1; i < top.elements.size(); ++i)
            CHECK(exact.count(top.elements[i - 1].element) > exact.count(top.elements[i].element));
}

void check_periodic(const PeriodicResetSpaceSaving& p, const ExactSlidingWindow& exact,
                    std::size_t window, std::uint64_t t, std::size_t k) {
    CHECK(p.processed() == t);
    const std::uint64_t expected_span = t % window == 0 ? window : t % window;
    CHECK(p.active_span() == expected_span);
    CHECK(p.complete_window() == (t % window == 0));
    CHECK(p.validate());
    if (t % window == 0) {
        // At aligned points the summary covers exactly the exact window, so
        // Space-Saving's per-item interval must contain the exact count.
        for (const auto& x : p.query_top_k(k).elements) {
            CHECK(x.lower_bound() <= exact.count(x.element));
            CHECK(exact.count(x.element) <= x.estimated_count);
        }
    }
}

void run_case(const std::string& scenario, std::size_t window, std::size_t blocks,
              std::size_t budget, std::size_t k, std::size_t alphabet, double alpha,
              std::uint64_t seed) {
    const std::size_t events = window * 5 + window / blocks * 3; // ends mid-window
    const auto stream = workloads::generate(scenario, events, alphabet, window, k, alpha, seed);
    BlockWindowedSpaceSaving w(window, blocks, budget);
    PeriodicResetSpaceSaving p(window, budget);
    ExactSlidingWindow exact(window);
    const std::size_t block = window / blocks;
    std::uint64_t t = 0;
    std::size_t queries = 0;
    for (auto id : stream.data) {
        w.update(id); p.update(id); exact.update(id); ++t;
        const bool should_be_ready = t >= window && t % block == 0;
        CHECK(w.ready() == should_be_ready);
        if (t % (block / 2 + 1) == 0 || should_be_ready) CHECK(w.validate());
        if (should_be_ready) { check_window(w, exact, k); ++queries; }
        else if (t % 997 == 0 && !w.ready()) {
            bool threw = false;
            try { (void)w.query_top_k(k); } catch (const std::logic_error&) { threw = true; }
            CHECK(threw);                                     // misaligned query refused
        }
        if (t % block == 0 || t % window == 0) check_periodic(p, exact, window, t, k);
    }
    CHECK(queries == (events - window) / block + 1);
}
} // namespace

int main() {
    std::mt19937_64 rng(20261207);
    const std::vector<std::string> scenarios{"static", "shift", "gradual", "overlap", "switching",
                                             "burst", "neartie", "repeated", "highcard"};
    const std::vector<std::size_t> block_choices{1, 2, 3, 4, 8};
    std::size_t cases = 0;
    for (const auto& sc : scenarios) {
        for (int trial = 0; trial < 6; ++trial) {
            const std::size_t blocks = block_choices[rng() % block_choices.size()];
            const std::size_t block = 50 + rng() % 200;
            const std::size_t window = block * blocks;
            const std::size_t k = 3 + rng() % 6;
            // From severely under-provisioned to roomy, divisible by B.
            const std::size_t per_block = std::max<std::size_t>(1, (k / 2) + rng() % (3 * k));
            const std::size_t budget = per_block * blocks;
            const std::size_t alphabet = 2 * (20 + rng() % 200);
            const double alpha = std::vector<double>{0.6, 1.0, 1.5, 2.0}[rng() % 4];
            const std::uint64_t seed = rng();
            context = sc + " W=" + std::to_string(window) + " B=" + std::to_string(blocks) +
                      " M=" + std::to_string(budget) + " k=" + std::to_string(k) +
                      " A=" + std::to_string(alphabet) + " alpha=" + std::to_string(alpha);
            if (budget < k) continue;
            run_case(sc, window, blocks, budget, k, alphabet, alpha, seed);
            ++cases;
        }
    }
    if (failures) { std::cerr << failures << " of " << checks << " checks failed\n"; return 1; }
    std::cout << "windowed property tests passed (" << cases << " cases, " << checks << " checks)\n";
    return 0;
}
