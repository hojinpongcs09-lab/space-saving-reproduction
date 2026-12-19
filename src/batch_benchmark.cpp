#include "experiment_options.hpp"
// Independent update/query benchmark for the recent Top-k methods.
//
// Differences from windowed_experiment.cpp's instrumented timing:
//  * the stream is generated before any timing (shared workload generator);
//  * every update method replays the SAME stream in its own pass on a freshly
//    constructed structure (no interleaving of methods in one event loop);
//  * "batch" mode reads the clock only at query points (every Q packets), not
//    per packet; "per-packet" mode reproduces the old per-update clock reads
//    in an independent replay so timer overhead can be separated from
//    execution-order effects. Both modes execute the same queries at the same
//    packet positions; each query is timed in both modes, but its time is
//    never added to the update time. During a replay, both modes only append
//    each query record to a pre-reserved in-memory buffer; the buffer is
//    written to the query log (batch mode only) after the replay and all its
//    timing have finished, so no formatting or file I/O happens between
//    timed update segments. The two modes therefore differ only in the
//    per-packet clock reads and the bookkeeping around them;
//  * method order is shuffled per round with a recorded seed;
//  * every query is executed exactly once on the state reached at its packet
//    position (no repeated queries on one state), and timed individually;
//  * results feed a checksum sink so the compiler cannot drop the work.
// Naive and Bound-Aware share one block update path, so they are one update
// method ("Block-Windowed", B=2/4/8) with three query operations.
// No exact oracle is maintained here; accuracy comes from windowed_experiment.

#include "periodic_reset_space_saving.hpp"
#include "space_saving.hpp"
#include "windowed_space_saving.hpp"
#include "workloads.hpp"

#include <sched.h>
#include <sys/resource.h>

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <functional>
#include <iomanip>
#include <iostream>
#include <memory>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

using Clock = std::chrono::steady_clock;
using space_saving::BlockWindowedSpaceSaving;
using space_saving::PeriodicResetSpaceSaving;
using space_saving::SpaceSaving;

namespace {

template <class T>
inline void do_not_optimize(T const& value) {
    asm volatile("" : : "r,m"(value) : "memory");
}
inline void clobber() { asm volatile("" : : : "memory"); }

std::uint64_t g_sink = 0;   // printed at the end; keeps results observable

std::uint64_t ns_between(Clock::time_point a, Clock::time_point b) {
    return static_cast<std::uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(b - a).count());
}

long maxrss_kb() {
    rusage u{};
    getrusage(RUSAGE_SELF, &u);
    return u.ru_maxrss;
}

struct Options {
    std::size_t events = 2000000;
    std::size_t alphabet = 10000;
    std::size_t window = 100000;
    std::size_t topk = 20;
    std::size_t query_interval = 50000;
    std::vector<std::size_t> counters{1600};
    std::vector<double> alphas{1.0, 1.5, 2.0};
    std::string scenarios = "static,shift,switching,burst,highcard";
    std::vector<std::string> methods{"Cumulative", "Periodic", "Block2", "Block4", "Block8"};
    std::size_t repeats = 3;          // seeds per scenario/alpha
    std::size_t rounds = 5;           // timing repetitions per stream
    std::uint64_t seed = 2026;
    std::uint64_t order_seed = 777;
    std::string timer = "both";       // batch | per-packet | both
    bool warmup = true;
    std::string output_dir = "outputs/benchmark";
};

std::vector<std::string> split(const std::string& v) {
    std::vector<std::string> out;
    std::stringstream ss(v);
    std::string t;
    if (v.empty() || v.back() == ',') throw std::invalid_argument("incomplete list");
    while (std::getline(ss, t, ',')) {
        if (t.empty() || std::find(out.begin(), out.end(), t) != out.end())
            throw std::invalid_argument("empty or duplicate list item");
        out.push_back(t);
    }
    return out;
}

using experiment::positive;

Options parse(int argc, char** argv) {
    Options o;
    for (int i = 1; i < argc; ++i) {
        const std::string key = argv[i];
        if (key == "--help" || key == "-h") {
            std::cout << R"(Batch-timed update/query benchmark
  --events N --alphabet A --window W --topk K --query-interval Q
  --counters LIST        total counter budgets M (default 1600)
  --alphas LIST          Zipf alphas (default 1,1.5,2)
  --scenarios LIST       workload names (default static,shift,switching,burst,highcard)
  --methods LIST         Cumulative,Periodic,Block2,Block4,Block8 (default all)
  --repeats R            seeds per scenario/alpha (default 3)
  --rounds R             timing rounds per stream (default 5)
  --seed S               base seed (default 2026; same derivation as windowed_experiment)
  --order-seed S         method-order shuffle seed (default 777)
  --timer MODE           batch | per-packet | both (default both)
  --no-warmup            skip the discarded warm-up replay
  --output-dir DIR       writes update_raw.csv, query_raw.csv, run_parameters.txt
)";
            std::exit(0);
        }
        if (key == "--no-warmup") { o.warmup = false; continue; }
        if (i + 1 >= argc) throw std::invalid_argument("missing value for " + key);
        const std::string v = argv[++i];
        if (key == "--events") o.events = positive(v);
        else if (key == "--alphabet") o.alphabet = positive(v);
        else if (key == "--window") o.window = positive(v);
        else if (key == "--topk") o.topk = positive(v);
        else if (key == "--query-interval") o.query_interval = positive(v);
        else if (key == "--counters") { o.counters.clear(); for (auto& t : split(v)) o.counters.push_back(positive(t)); }
        else if (key == "--alphas") o.alphas = experiment::alphas(v);
        else if (key == "--scenarios") o.scenarios = v;
        else if (key == "--methods") o.methods = split(v);
        else if (key == "--repeats") o.repeats = positive(v);
        else if (key == "--rounds") o.rounds = positive(v);
        else if (key == "--seed") o.seed = experiment::unsigned_integer(v);
        else if (key == "--order-seed") o.order_seed = experiment::unsigned_integer(v);
        else if (key == "--timer") o.timer = v;
        else if (key == "--output-dir") o.output_dir = v;
        else throw std::invalid_argument("unknown option: " + key);
    }
    if (o.timer != "batch" && o.timer != "per-packet" && o.timer != "both")
        throw std::invalid_argument("--timer must be batch, per-packet or both");
    for (const auto& m : o.methods)
        if (m != "Cumulative" && m != "Periodic" && m != "Block2" && m != "Block4" && m != "Block8")
            throw std::invalid_argument("unknown method: " + m);
    if (o.events / o.query_interval * o.query_interval < o.window || o.alphabet >= UINT32_MAX || o.topk > o.alphabet || o.alphabet < 2 || o.alphabet % 2) throw std::invalid_argument("bad sizes");
    for (auto m : o.counters) {
        if (m < o.topk) throw std::invalid_argument("counters must be >= topk");
        for (std::size_t b : {2, 4, 8})
            if (o.window % b || m % b || o.query_interval % (o.window / b))
                throw std::invalid_argument("W, M and Q must be compatible with B=2/4/8");
    }
    workloads::parse_scenarios(o.scenarios);
    return o;
}

std::size_t blocks_of(const std::string& m) {
    if (m == "Block2") return 2;
    if (m == "Block4") return 4;
    if (m == "Block8") return 8;
    return 0;
}

struct Context {
    std::string scenario;
    double alpha = 0;
    std::size_t repeat = 0;
    std::uint64_t seed = 0;
    std::size_t counters = 0;
    std::size_t round = 0;     // 0 = warm-up (discard)
};

struct Writers {
    std::ofstream update, query;
};

// One timed query operation, buffered during a replay and written afterwards.
struct QueryRecord {
    std::size_t query_index, packet_index;
    const char* op;
    std::size_t op_position;
    std::uint64_t ns;
    std::size_t result_size, candidates;
    int certified;
};

void write_ctx(std::ostream& out, const Context& c, const std::string& method, std::size_t blocks) {
    out << c.scenario << ',' << c.alpha << ',' << c.repeat << ',' << c.seed << ',' << c.counters << ','
        << method << ',' << blocks << ',' << c.round << ',';
}

// Query points identical to windowed_experiment: packet t with t >= W and
// t % Q == 0. Returned as 1-based packet counts.
std::vector<std::size_t> query_points(const Options& o) {
    std::vector<std::size_t> q;
    for (std::size_t t = o.query_interval; t <= o.events; t += o.query_interval)
        if (t >= o.window) q.push_back(t);
    return q;
}

std::uint64_t checksum_ss(const space_saving::TopKResult& r) {
    std::uint64_t h = r.guaranteed_topk_strict;
    for (const auto& x : r.elements) h = h * 1000003ULL + x.element * 31ULL + x.estimated_count;
    return h;
}

// One replay of the whole stream by one update method.
//  timer == "batch": clock read at each segment boundary; queries executed
//                    and timed at each query point.
//  timer == "per-packet": clock read around every update (old style); the
//                    same queries run at the same points (still timed
//                    internally, but excluded from the update time), so the
//                    two modes differ only in the per-packet clock reads and
//                    the bookkeeping around them, and end with the same
//                    checksum.
// In both modes run_queries only appends to a pre-reserved buffer (no I/O);
// run_stream writes the buffer of a batch replay after replay() returns.
template <class Structure, class MakeFn, class QueryFn>
void replay(const Context& c, const std::string& method, std::size_t blocks,
            const std::vector<std::uint32_t>& data, const std::vector<std::size_t>& qpoints,
            const std::string& timer, std::size_t order_position,
            MakeFn&& make, QueryFn&& run_queries, Writers& w) {
    const long rss_before = maxrss_kb();
    const int cpu_start = sched_getcpu();
    const auto c0 = Clock::now();
    std::unique_ptr<Structure> s = make();
    const auto c1 = Clock::now();
    do_not_optimize(s.get());

    std::uint64_t update_ns = 0;
    std::uint64_t checksum = 0;
    std::size_t segments = 0;
    std::size_t next = 0;
    std::size_t qi = 0;
    const std::uint32_t* p = data.data();
    if (timer == "batch") {
        while (next < data.size()) {
            const std::size_t end = qi < qpoints.size() ? qpoints[qi] : data.size();
            clobber();
            const auto t0 = Clock::now();
            for (std::size_t i = next; i < end; ++i) s->update(p[i]);
            clobber();
            const auto t1 = Clock::now();
            update_ns += ns_between(t0, t1);
            ++segments;
            next = end;
            if (qi < qpoints.size() && end == qpoints[qi]) {
                checksum ^= run_queries(*s, qi, qpoints[qi]) + qi;
                ++qi;
            }
        }
    } else {
        for (std::size_t i = 0; i < data.size(); ++i) {
            const auto t0 = Clock::now();
            s->update(p[i]);
            const auto t1 = Clock::now();
            update_ns += ns_between(t0, t1);
            if (qi < qpoints.size() && i + 1 == qpoints[qi]) {
                checksum ^= run_queries(*s, qi, qpoints[qi]) + qi;
                ++qi;
            }
        }
        segments = data.size();
    }
    do_not_optimize(s.get());
    checksum = checksum * 31 + s->processed();
    g_sink += checksum;
    const int cpu_end = sched_getcpu();
    const long rss_after = maxrss_kb();

    write_ctx(w.update, c, method, blocks);
    const double ns_pp = static_cast<double>(update_ns) / static_cast<double>(data.size());
    w.update << timer << ',' << order_position << ',' << data.size() << ',' << update_ns << ','
             << ns_pp << ',' << (ns_pp > 0 ? 1000.0 / ns_pp : 0.0) << ',' << ns_between(c0, c1) << ','
             << segments << ',' << s->allocated_bytes() << ',' << rss_before << ',' << rss_after << ','
             << cpu_start << ',' << cpu_end << ',' << checksum << '\n';
}

void run_stream(const Options& o, const Context& base, const std::vector<std::uint32_t>& data,
                const std::vector<std::size_t>& qpoints, std::mt19937_64& order_rng, Writers& w) {
    const std::size_t M = base.counters;
    std::vector<std::string> order = o.methods;
    std::shuffle(order.begin(), order.end(), order_rng);
    std::vector<std::string> timers;
    if (o.timer == "both") {
        timers = {"batch", "per-packet"};
        if (base.round % 2 == 0) std::swap(timers[0], timers[1]);   // alternate mode order
    } else timers = {o.timer};

    std::size_t position = 0;
    for (const auto& method : order) {
        for (const auto& timer : timers) {
            ++position;
            const std::size_t B = blocks_of(method);
            // Reserved before the replay: appending never allocates while timing.
            std::vector<QueryRecord> records;
            records.reserve(qpoints.size() * (B ? 3 : 1));
            auto qlog = [&](std::size_t qi, std::size_t t, const char* op, std::size_t op_pos,
                            std::uint64_t ns, std::size_t result, std::size_t candidates, int cert) {
                records.push_back({qi, t, op, op_pos, ns, result, candidates, cert});
            };
            if (method == "Cumulative") {
                replay<SpaceSaving>(base, method, 0, data, qpoints, timer, position,
                    [&] { return std::make_unique<SpaceSaving>(M); },
                    [&](SpaceSaving& s, std::size_t qi, std::size_t t) -> std::uint64_t {
                        const auto a = Clock::now();
                        const auto r = s.query_top_k(o.topk);
                        const auto b = Clock::now();
                        do_not_optimize(r.elements.data());
                        // -1 = not applicable: guaranteed_topk_strict is about the
                        // cumulative stream, not the most recent W events.
                        qlog(qi, t, "topk", 1, ns_between(a, b), r.elements.size(), s.monitored_count(), -1);
                        return checksum_ss(r);
                    }, w);
            } else if (method == "Periodic") {
                replay<PeriodicResetSpaceSaving>(base, method, 0, data, qpoints, timer, position,
                    [&] { return std::make_unique<PeriodicResetSpaceSaving>(o.window, M); },
                    [&](PeriodicResetSpaceSaving& s, std::size_t qi, std::size_t t) -> std::uint64_t {
                        const auto a = Clock::now();
                        const auto r = s.query_top_k(o.topk);
                        const auto b = Clock::now();
                        do_not_optimize(r.elements.data());
                        qlog(qi, t, "topk", 1, ns_between(a, b), r.elements.size(), s.monitored_count(), -1);
                        return checksum_ss(r);
                    }, w);
            } else {
                replay<BlockWindowedSpaceSaving>(base, method, B, data, qpoints, timer, position,
                    [&] { return std::make_unique<BlockWindowedSpaceSaving>(o.window, B, M); },
                    [&](BlockWindowedSpaceSaving& s, std::size_t qi, std::size_t t) -> std::uint64_t {
                        if (!s.ready()) throw std::logic_error("benchmark query at unsupported position");
                        // Three operations on the same state, order rotated per
                        // query point (Latin rotation) to spread warm-cache bias:
                        //  naive      = query_top_k_naive
                        //  bound      = query_top_k (merge + rank + select + certify)
                        //  merge_rank = merged_bounds (merge + rank only)
                        std::uint64_t h = 0;
                        for (std::size_t j = 0; j < 3; ++j) {
                            const std::size_t op = (qi + j) % 3;
                            const auto a = Clock::now();
                            if (op == 0) {
                                const auto r = s.query_top_k_naive(o.topk);
                                const auto b = Clock::now();
                                do_not_optimize(r.data());
                                for (const auto& x : r) h = h * 1000003ULL + x.element + x.score;
                                qlog(qi, t, "naive", j + 1, ns_between(a, b), r.size(), 0, -1);
                            } else if (op == 1) {
                                const auto r = s.query_top_k(o.topk);
                                const auto b = Clock::now();
                                do_not_optimize(r.elements.data());
                                for (const auto& x : r.elements) h = h * 1000003ULL + x.element + x.lower_bound + x.upper_bound;
                                qlog(qi, t, "bound", j + 1, ns_between(a, b), r.elements.size(),
                                     r.candidate_count, r.membership_certified ? 1 : 0);
                            } else {
                                const auto r = s.merged_bounds();
                                const auto b = Clock::now();
                                do_not_optimize(r.data());
                                h = h * 1000003ULL + r.size();
                                qlog(qi, t, "merge_rank", j + 1, ns_between(a, b), r.size(), r.size(), -1);
                            }
                        }
                        return h;
                    }, w);
            }
            if (timer != "batch") continue;   // per-packet replays query but do not log
            for (const auto& r : records) {
                write_ctx(w.query, base, method, B);
                w.query << r.query_index << ',' << r.packet_index << ','
                        << (r.packet_index % o.window == 0 ? 1 : 0) << ',' << r.op << ','
                        << r.op_position << ',' << r.ns << ',' << r.result_size << ','
                        << r.candidates << ',' << r.certified << '\n';
            }
        }
    }
}

} // namespace

int main(int argc, char** argv) {
    try {
        const Options o = parse(argc, argv);
        const auto scenarios = workloads::parse_scenarios(o.scenarios);
        const auto qpoints = query_points(o);
        Writers w;
        w.update.open(o.output_dir + "/update_raw.csv");
        w.query.open(o.output_dir + "/query_raw.csv");
        if (!w.update || !w.query) throw std::runtime_error("cannot open outputs in " + o.output_dir);
        const char* ctx = "scenario,alpha,repeat,seed,total_counters,method,blocks,round,";
        w.update << ctx << "timer_mode,order_position,packets,update_ns_total,ns_per_packet,mpps,"
                    "construct_ns,timed_segments,persistent_bytes,maxrss_kb_before,maxrss_kb_after,"
                    "cpu_start,cpu_end,checksum\n";
        w.query << ctx << "query_index,packet_index,aligned,op,op_position,ns,result_size,candidates,"
                   "membership_certified\n";
        w.update << std::setprecision(10);
        {
            std::ofstream params(o.output_dir + "/run_parameters.txt");
            params.exceptions(std::ios::badbit | std::ios::failbit);
            params << "events=" << o.events << "\nalphabet=" << o.alphabet << "\nwindow=" << o.window
                   << "\ntopk=" << o.topk << "\nquery_interval=" << o.query_interval
                   << "\nquery_points=" << qpoints.size() << "\nscenarios=" << o.scenarios
                   << "\nrepeats=" << o.repeats << "\nrounds=" << o.rounds << "\nseed=" << o.seed
                   << "\norder_seed=" << o.order_seed << "\ntimer=" << o.timer
                   << "\nwarmup=" << o.warmup << "\ncounters=";
            for (auto m : o.counters) params << m << ' ';
            params << "\nalphas=";
            for (auto a : o.alphas) params << a << ' ';
            params << "\nmethods=";
            for (const auto& m : o.methods) params << m << ' ';
            params << "\n";
        }

        std::mt19937_64 order_rng(o.order_seed);
        bool warmed = !o.warmup;
        for (const auto& scenario : scenarios) {
            for (std::size_t ai = 0; ai < o.alphas.size(); ++ai) {
                for (std::size_t repeat = 0; repeat < o.repeats; ++repeat) {
                    const auto base = workloads::base_seed(o.seed, ai, repeat);
                    // Generated once, outside all timing; identical across
                    // rounds, methods, timer modes and counter budgets.
                    const auto stream = workloads::generate(scenario, o.events, o.alphabet, o.window,
                                                            o.topk, o.alphas[ai], base);
                    for (const auto M : o.counters) {
                        Context c{scenario, o.alphas[ai], repeat, stream.seed, M, 0};
                        if (!warmed) {             // discarded, but recorded as round 0
                            run_stream(o, c, stream.data, qpoints, order_rng, w);
                            warmed = true;
                        }
                        for (std::size_t r = 1; r <= o.rounds; ++r) {
                            c.round = r;
                            run_stream(o, c, stream.data, qpoints, order_rng, w);
                        }
                        w.update.flush();
                        w.query.flush();
                        std::cout << "done scenario=" << scenario << " alpha=" << o.alphas[ai]
                                  << " repeat=" << repeat << " M=" << M << std::endl;
                    }
                }
            }
        }
        w.update.close();
        w.query.close();
        if (!w.update || !w.query) throw std::runtime_error("failed writing benchmark output");
        std::cout << "sink=" << g_sink << "\n";
    } catch (const std::exception& e) {
        std::cerr << "ERROR: " << e.what() << "\n";
        return 1;
    }
    return 0;
}
