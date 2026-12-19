// Diagnostic for RQ3 ("mandatory" truth = flows strictly above the k-th count): why does Bound-Aware (midpoint) ranking beat Naive
// (summed stored counts) on some workloads and lose on others?
//
// For every block-aligned query point (t % Q == 0, t >= W) it compares, for
// the TRUE top-k flows of the exact window, the signed relative error of
//   naive    = sum of stored counts over blocks that track the flow
//   midpoint = (merged lower + merged upper) / 2   (Bound-Aware score)
// and, for the true top-k flows each method MISSES, whether they are injected
// fresh IDs (> alphabet) and their merged interval width relative to f.
// Accuracy-only: no timing. Deterministic (same streams/seeds as the
// experiments). Output: one CSV row per (scenario, alpha, seed, M, B).

#include "exact_sliding_window.hpp"
#include "windowed_space_saving.hpp"
#include "workloads.hpp"

#include <algorithm>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <memory>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

using space_saving::BlockWindowedSpaceSaving;
using space_saving::ExactSlidingWindow;

namespace {
struct Acc {
    double naive_rel_err = 0, mid_rel_err = 0;   // sums over true top-k items
    std::uint64_t items = 0, queries = 0;
    std::uint64_t naive_miss = 0, bound_miss = 0;
    std::uint64_t naive_miss_fresh = 0, bound_miss_fresh = 0;
    double bound_miss_width_rel = 0, naive_miss_width_rel = 0;
    // Intruders: returned flows whose true count is below the k-th count.
    std::uint64_t naive_intr = 0, bound_intr = 0, naive_intr_fresh = 0, bound_intr_fresh = 0;
    // Bound-Aware intruders, normalised by the k-th true count:
    //   upper - naive = sum of min counters of blocks NOT tracking the flow
    //   naive - lower = sum of per-block errors e of blocks tracking it
    // midpoint - naive = ((upper - naive) - (naive - lower)) / 2.
    double bound_intr_untracked_inflation = 0, bound_intr_error_sum = 0;
    double bound_intr_overestimate_rel = 0;   // (midpoint - f) / kth
};
}

int main(int argc, char** argv) {
    const std::string out_path = argc > 1 ? argv[1] : "merge_error_diagnostic.csv";
    const std::size_t N = 2000000, A = 10000, W = 100000, K = 20, Q = 50000;
    const std::vector<double> alphas{1.0, 1.5, 2.0};
    const std::vector<std::string> scenarios{"static", "shift", "switching", "burst", "neartie",
                                             "repeated", "highcard"};
    const std::vector<std::size_t> budgets{400, 1600};
    const std::vector<std::size_t> blocks{2, 4, 8};
    std::ofstream out(out_path);
    out << "scenario,alpha,repeat,total_counters,blocks,queries,topk_items,naive_mean_rel_err,"
           "midpoint_mean_rel_err,naive_misses,bound_misses,naive_misses_fresh,bound_misses_fresh,"
           "naive_miss_mean_width_over_f,bound_miss_mean_width_over_f,naive_intruders,bound_intruders,"
           "naive_intruders_fresh,bound_intruders_fresh,bound_intruder_untracked_inflation_over_kth,"
           "bound_intruder_error_sum_over_kth,"
           "bound_intruder_mean_overestimate_over_kth\n";
    for (const auto& sc : scenarios)
    for (std::size_t ai = 0; ai < alphas.size(); ++ai)
    for (std::size_t rep = 0; rep < 3; ++rep) {
        const auto stream = workloads::generate(sc, N, A, W, K, alphas[ai],
                                                workloads::base_seed(2026, ai, rep));
        for (auto M : budgets) {
            std::vector<std::unique_ptr<BlockWindowedSpaceSaving>> ws;
            for (auto B : blocks) ws.push_back(std::make_unique<BlockWindowedSpaceSaving>(W, B, M));
            std::vector<Acc> acc(blocks.size());
            ExactSlidingWindow exact(W);
            for (std::size_t i = 0; i < N; ++i) {
                const auto id = stream.data[i];
                exact.update(id);
                for (auto& w : ws) w->update(id);
                const std::size_t t = i + 1;
                if (t < W || t % Q) continue;
                // True top-k with ties at the k-th count (tie-aware truth).
                std::vector<std::pair<std::uint64_t, std::uint32_t>> all;
                all.reserve(exact.counts().size());
                for (const auto& kv : exact.counts()) all.push_back({kv.second, kv.first});
                std::nth_element(all.begin(), all.begin() + (K - 1), all.end(),
                                 [](auto& a, auto& b) { return a.first > b.first; });
                const auto kth = all[K - 1].first;
                std::unordered_map<std::uint32_t, std::uint64_t> truth; // strictly above kth
                for (const auto& p : all) if (p.first > kth) truth[p.second] = p.first;
                for (std::size_t b = 0; b < blocks.size(); ++b) {
                    auto& w = *ws[b];
                    auto& a = acc[b];
                    ++a.queries;
                    std::unordered_map<std::uint32_t, std::uint64_t> naive;
                    for (const auto& c : w.query_top_k_naive(M)) naive[c.element] = c.score;
                    std::unordered_map<std::uint32_t, std::pair<std::uint64_t, std::uint64_t>> bnd;
                    for (const auto& c : w.merged_bounds()) bnd[c.element] = {c.lower_bound, c.upper_bound};
                    const auto top_naive = w.query_top_k_naive(K);
                    const auto top_bound = w.query_top_k(K);
                    std::unordered_set<std::uint32_t> got_n, got_b;
                    for (const auto& c : top_naive) got_n.insert(c.element);
                    for (const auto& c : top_bound.elements) got_b.insert(c.element);
                    for (const auto& [id_, f] : truth) {
                        const double fd = static_cast<double>(f);
                        const auto ni = naive.find(id_);
                        const double nv = ni == naive.end() ? 0.0 : static_cast<double>(ni->second);
                        const auto bi = bnd.find(id_);
                        const double lo = bi == bnd.end() ? 0.0 : static_cast<double>(bi->second.first);
                        const double hi = bi == bnd.end() ? static_cast<double>(top_bound.unseen_upper_bound)
                                                          : static_cast<double>(bi->second.second);
                        a.naive_rel_err += (nv - fd) / fd;
                        a.mid_rel_err += ((lo + hi) / 2 - fd) / fd;
                        ++a.items;
                        const bool fresh = id_ > A;
                        if (!got_n.count(id_)) { ++a.naive_miss; a.naive_miss_fresh += fresh; a.naive_miss_width_rel += (hi - lo) / fd; }
                        if (!got_b.count(id_)) { ++a.bound_miss; a.bound_miss_fresh += fresh; a.bound_miss_width_rel += (hi - lo) / fd; }
                    }
                    for (const auto& c : top_naive)
                        if (exact.count(c.element) < kth) { ++a.naive_intr; a.naive_intr_fresh += c.element > A; }
                    for (const auto& c : top_bound.elements) {
                        const auto f = exact.count(c.element);
                        if (f >= kth) continue;
                        ++a.bound_intr; a.bound_intr_fresh += c.element > A;
                        const auto ni = naive.find(c.element);
                        const double nv = ni == naive.end() ? 0.0 : static_cast<double>(ni->second);
                        a.bound_intr_untracked_inflation += (static_cast<double>(c.upper_bound) - nv) / static_cast<double>(kth);
                        a.bound_intr_error_sum += (nv - static_cast<double>(c.lower_bound)) / static_cast<double>(kth);
                        a.bound_intr_overestimate_rel += (static_cast<double>(c.estimate()) - static_cast<double>(f)) / static_cast<double>(kth);
                    }
                }
            }
            for (std::size_t b = 0; b < blocks.size(); ++b) {
                const auto& a = acc[b];
                const double n = a.items ? static_cast<double>(a.items) : 1.0;
                out << sc << ',' << alphas[ai] << ',' << rep << ',' << M << ',' << blocks[b] << ','
                    << a.queries << ',' << a.items << ',' << a.naive_rel_err / n << ','
                    << a.mid_rel_err / n << ',' << a.naive_miss << ',' << a.bound_miss << ','
                    << a.naive_miss_fresh << ',' << a.bound_miss_fresh << ','
                    << (a.naive_miss ? a.naive_miss_width_rel / a.naive_miss : 0.0) << ','
                    << (a.bound_miss ? a.bound_miss_width_rel / a.bound_miss : 0.0) << ','
                    << a.naive_intr << ',' << a.bound_intr << ',' << a.naive_intr_fresh << ','
                    << a.bound_intr_fresh << ','
                    << (a.bound_intr ? a.bound_intr_untracked_inflation / a.bound_intr : 0.0) << ','
                    << (a.bound_intr ? a.bound_intr_error_sum / a.bound_intr : 0.0) << ','
                    << (a.bound_intr ? a.bound_intr_overestimate_rel / a.bound_intr : 0.0) << '\n';
            }
        }
        std::cerr << "done " << sc << " alpha=" << alphas[ai] << " rep=" << rep << "\n";
    }
    return 0;
}
