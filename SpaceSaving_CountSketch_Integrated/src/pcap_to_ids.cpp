// Convert a classic pcap stream (e.g. `zcat trace.pcap.gz |`) into dense
// flow-ID streams for windowed_experiment --trace-file (amendment A5,
// docs/REAL_TRACE.md; format in docs/REAL_TRACE_IMPLEMENTATION.md).
//
// Output, per flow key k in {5tuple, src} and segment i = 1..S:
//   <out-dir>/<k>_seg<i>.u32   raw little-endian uint32 IDs, one per kept packet
// plus a per-segment statistics CSV. Reading stops as soon as S segments are
// full, so only the needed prefix of the trace is decompressed.
#include "pcap_flow.hpp"

#include <fstream>
#include <iostream>
#include <memory>
#include <string>

namespace {
struct Options {
    std::string input = "/dev/stdin";
    std::string out_dir;
    std::string stats;
    std::size_t segments = 5;
    std::size_t segment_packets = 2000000;
    std::size_t top = 20;
};

std::size_t positive(const std::string& v) {
    std::size_t end = 0;
    const auto x = std::stoull(v, &end);
    if (end != v.size() || x == 0) throw std::invalid_argument("expected positive integer: " + v);
    return static_cast<std::size_t>(x);
}

Options parse(int argc, char** argv) {
    Options o;
    for (int i = 1; i < argc; ++i) {
        const std::string k = argv[i];
        if (k == "-h" || k == "--help") {
            std::cout << "usage: zcat trace.pcap.gz | pcap_to_ids --out-dir DIR --stats CSV\n"
                         "  [--segments S (5)] [--segment-packets N (2000000)] [--top K (20)]\n"
                         "  [--input PATH (/dev/stdin)]\n"
                         "Writes DIR/{5tuple,src}_seg<i>.u32 (little-endian uint32 IDs).\n";
            std::exit(0);
        }
        if (i + 1 >= argc) throw std::invalid_argument("missing value for " + k);
        const std::string v = argv[++i];
        if (k == "--input") o.input = v;
        else if (k == "--out-dir") o.out_dir = v;
        else if (k == "--stats") o.stats = v;
        else if (k == "--segments") o.segments = positive(v);
        else if (k == "--segment-packets") o.segment_packets = positive(v);
        else if (k == "--top") o.top = positive(v);
        else throw std::invalid_argument("unknown option: " + k);
    }
    if (o.out_dir.empty() || o.stats.empty()) throw std::invalid_argument("--out-dir and --stats are required");
    return o;
}

void write_ids(const std::string& path, const std::vector<std::uint32_t>& ids) {
    std::ofstream f(path, std::ios::binary);
    if (!f) throw std::runtime_error("cannot write " + path);
    std::vector<std::uint8_t> buf(ids.size() * 4);
    for (std::size_t i = 0; i < ids.size(); ++i) {
        const std::uint32_t x = ids[i];
        buf[4 * i] = x & 0xff; buf[4 * i + 1] = (x >> 8) & 0xff;
        buf[4 * i + 2] = (x >> 16) & 0xff; buf[4 * i + 3] = (x >> 24) & 0xff;
    }
    f.write(reinterpret_cast<const char*>(buf.data()), static_cast<std::streamsize>(buf.size()));
    if (!f) throw std::runtime_error("write failed: " + path);
}

void stats_row(std::ostream& out, const std::string& segment, int key, const pcapflow::SegmentStats& s,
               std::size_t top) {
    using namespace pcapflow;
    out << segment << ',' << key_name(key) << ',' << s.packets << ',' << s.distinct[key] << ','
        << top << ',' << s.top_packets[key] << ','
        << (s.packets ? static_cast<double>(s.top_packets[key]) / s.packets : 0.0) << ','
        << s.ipv4 << ',' << s.ipv6;
    for (auto x : s.ports_zero) out << ',' << x;
    std::uint64_t skipped = 0;
    for (auto x : s.skipped) { out << ',' << x; skipped += x; }
    out << ',' << skipped << ',' << (s.packets ? format_ts(s.first_ts_ns) : "") << ','
        << (s.packets ? format_ts(s.last_ts_ns) : "") << ',';
    if (s.packets) out << format_ts(s.last_ts_ns - s.first_ts_ns);
    out << ',' << s.later_fragment_ipv4 << ',' << s.later_fragment_ipv6 << '\n';
}
} // namespace

int main(int argc, char** argv) {
    using namespace pcapflow;
    try {
        const Options o = parse(argc, argv);
        std::ifstream in;
        std::unique_ptr<char[]> buf(new char[1 << 20]);
        in.rdbuf()->pubsetbuf(buf.get(), 1 << 20);
        in.open(o.input, std::ios::binary);
        if (!in) throw std::runtime_error("cannot open input " + o.input);

        PcapReader reader(in);
        Segmenter seg(o.segment_packets, o.segments, o.top);
        PcapRecord rec;
        while (!seg.done() && reader.next(rec)) {
            const auto pr = parse_packet(rec.data.data(), rec.data.size());
            seg.add(pr, rec.ts_ns);
        }
        const bool stopped_early = seg.done();

        std::ofstream st(o.stats);
        if (!st) throw std::runtime_error("cannot write " + o.stats);
        st << "segment,key,packets,distinct_flows,top_k,top_packets,top_share,ipv4,ipv6";
        for (int i = 0; i < kPortsZeroReasons; ++i) st << ',' << ports_zero_name(i);
        for (int i = 0; i < kSkipReasons; ++i) st << ",skipped_" << skip_name(i);
        // later_fragment_* (appended last; existing columns unchanged): packets
        // with a nonzero fragment offset, of any protocol, per IP version.
        st << ",skipped_total,first_ts,last_ts,duration_s,later_fragment_ipv4,later_fragment_ipv6\n";
        st.precision(8);
        st << std::fixed;
        const auto& segs = seg.segments();
        for (std::size_t i = 0; i < segs.size(); ++i) {
            for (int k = 0; k < kKeyKinds; ++k) {
                write_ids(o.out_dir + "/" + key_name(k) + "_seg" + std::to_string(i + 1) + ".u32",
                          segs[i].ids[k]);
                stats_row(st, std::to_string(i + 1), k, segs[i].stats, o.top);
            }
        }
        if (!stopped_early) {   // incomplete last segment: reported, not used (one row per key)
            const SegmentStats& p = seg.partial();
            for (int k = 0; k < kKeyKinds; ++k) stats_row(st, "partial", k, p, o.top);
        }

        const auto& h = reader.header();
        std::cout << "pcap: " << (h.swapped ? "big-endian" : "little-endian") << ", "
                  << (h.nanosecond ? "ns" : "us") << " timestamps, snaplen " << h.snaplen
                  << ", linktype " << h.linktype << "\n"
                  << "records read: " << reader.records() << "\n"
                  << "full segments: " << segs.size() << " of " << o.segments << " x "
                  << o.segment_packets << " kept packets\n"
                  << (stopped_early ? "stopped after the last segment (rest of the trace not read)\n"
                                    : "end of trace reached before all segments were full\n");
        if (segs.empty()) { std::cerr << "ERROR: no complete segment\n"; return 1; }
    } catch (const std::exception& e) {
        std::cerr << "ERROR: " << e.what() << "\n";
        return 1;
    }
    return 0;
}
