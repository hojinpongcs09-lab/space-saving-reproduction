// Hand-built pcap fixtures for include/pcap_flow.hpp and build/pcap_to_ids.
// Every expected ID and statistic below is derived by hand in the comments.
// Usage: test_pcap_flow [path/to/pcap_to_ids]   (end-to-end part needs the binary)
#include "pcap_flow.hpp"

#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

using namespace pcapflow;
using Bytes = std::vector<std::uint8_t>;

namespace {
int failures = 0;
#define CHECK(cond) do { if (!(cond)) { ++failures; \
    std::cerr << "FAIL " << __FILE__ << ":" << __LINE__ << ": " #cond "\n"; } } while (0)

void put16(Bytes& b, std::uint16_t v) { b.push_back(v >> 8); b.push_back(v & 0xff); }
void put32(Bytes& b, std::uint32_t v, bool big) {
    for (int i = 0; i < 4; ++i) b.push_back(big ? (v >> (24 - 8 * i)) & 0xff : (v >> (8 * i)) & 0xff);
}
Bytes cat(Bytes a, const Bytes& b) { a.insert(a.end(), b.begin(), b.end()); return a; }

Bytes eth(std::uint16_t type, const std::vector<std::uint16_t>& tags, const Bytes& payload) {
    Bytes b(12, 0xaa);                       // dst + src MAC
    for (auto t : tags) { put16(b, t); put16(b, 0x0064); }   // TPID + TCI (VLAN 100)
    put16(b, type);
    return cat(b, payload);
}
Bytes ports(std::uint16_t s, std::uint16_t d) { Bytes b; put16(b, s); put16(b, d); b.resize(8, 0); return b; }
Bytes ipv4(std::uint32_t src, std::uint32_t dst, std::uint8_t proto, std::uint16_t frag,
           const Bytes& l4, int ihl = 5, int version = 4) {
    Bytes b{static_cast<std::uint8_t>((version << 4) | ihl), 0};
    put16(b, static_cast<std::uint16_t>(4 * ihl + l4.size()));
    put16(b, 0x1234); put16(b, frag);
    b.push_back(64); b.push_back(proto); put16(b, 0);
    put32(b, src, true); put32(b, dst, true);
    b.resize(4 * ihl, 0x01);                  // IPv4 options (if ihl > 5)
    return cat(b, l4);
}
Bytes ipv6(std::uint8_t last_byte_src, std::uint8_t last_byte_dst, std::uint8_t nh, const Bytes& rest) {
    Bytes b{0x60, 0, 0, 0};
    put16(b, static_cast<std::uint16_t>(rest.size()));
    b.push_back(nh); b.push_back(64);
    Bytes a(16, 0); a[0] = 0x20; a[1] = 0x01; a[2] = 0x0d; a[3] = 0xb8;
    a[15] = last_byte_src; b = cat(b, a);
    a[15] = last_byte_dst; b = cat(b, a);
    return cat(b, rest);
}
Bytes ext(std::uint8_t next, std::size_t len8 = 0) {   // hop-by-hop / dest-opts, (len8+1)*8 bytes
    Bytes b{next, static_cast<std::uint8_t>(len8)}; b.resize((len8 + 1) * 8, 0); return b;
}
Bytes frag6(std::uint8_t next, std::uint16_t offset_units, bool more) {
    Bytes b{next, 0}; put16(b, static_cast<std::uint16_t>((offset_units << 3) | (more ? 1 : 0)));
    put32(b, 0xdeadbeef, true); return b;
}

struct Pkt { Bytes frame; std::uint32_t sec, frac; std::size_t caplen = SIZE_MAX; };

std::string pcap_file(const std::vector<Pkt>& pkts, bool big, bool ns) {
    Bytes b;
    put32(b, ns ? 0xa1b23c4d : 0xa1b2c3d4, big);
    b.push_back(big ? 0 : 2); b.push_back(big ? 2 : 0);    // version 2.4
    b.push_back(big ? 0 : 4); b.push_back(big ? 4 : 0);
    put32(b, 0, big); put32(b, 0, big); put32(b, 96, big); put32(b, 1, big);
    for (const auto& p : pkts) {
        const std::size_t incl = std::min(p.caplen, p.frame.size());
        put32(b, p.sec, big); put32(b, p.frac, big);
        put32(b, static_cast<std::uint32_t>(incl), big); put32(b, static_cast<std::uint32_t>(p.frame.size()), big);
        b.insert(b.end(), p.frame.begin(), p.frame.begin() + static_cast<std::ptrdiff_t>(incl));
    }
    return std::string(b.begin(), b.end());
}

constexpr std::uint32_t A = 0x0a000001, B = 0x0a000002, C = 0x0a000003, D = 0x0a000005, E = 0x0a000006;

// Fixture 1: segments of 3 kept packets, 2 segments, top-2.
std::vector<Pkt> fixture1() {
    return {
        {eth(0x0800, {}, ipv4(A, B, 6, 0, ports(1000, 80))), 1000, 500},              // kept: 5t#1 src#1
        {eth(0x0806, {}, Bytes(28, 0)), 1000, 600},                                  // ARP -> non_ip
        {eth(0x0800, {0x8100}, ipv4(C, A, 17, 0, ports(53, 5353))), 1000, 700},       // kept: 5t#2 src#2
        {eth(0x0800, {0x88a8, 0x8100}, ipv4(A, B, 6, 0, ports(1000, 80))), 1001, 0},  // kept: 5t#1 src#1; seg 1 full
        {eth(0x0800, {0x8100, 0x8100, 0x8100}, ipv4(A, B, 6, 0, ports(1, 2))), 1001, 1},  // vlan_depth
        {Bytes(10, 0), 1001, 2},                                                      // truncated_l2
        {eth(0x86dd, {}, ipv6(1, 2, 0, cat(ext(6), ports(443, 5555)))), 1001, 3},     // kept: 5t#1 src#1 (seg 2)
        {eth(0x0800, {}, ipv4(D, E, 17, 0x2000, ports(7, 9))), 1001, 4},              // first fragment (MF): 5t#2 src#2
        {eth(0x0800, {}, ipv4(D, E, 17, 185, ports(7, 9))), 1002, 250000},            // later fragment: ports 0 -> 5t#3, src#2
        {eth(0x0800, {}, ipv4(A, B, 6, 0, ports(1, 2))), 1003, 0},                    // never read (stopped early)
    };
}

void test_segmenter_fixture1(bool big, bool ns) {
    std::istringstream in(pcap_file(fixture1(), big, ns));
    PcapReader r(in);
    CHECK(r.header().swapped == big);
    CHECK(r.header().nanosecond == ns);
    CHECK(r.header().snaplen == 96);
    Segmenter seg(3, 2, 2);
    PcapRecord rec;
    while (!seg.done() && r.next(rec)) seg.add(parse_packet(rec.data.data(), rec.data.size()), rec.ts_ns);
    CHECK(seg.done());
    CHECK(r.records() == 9);                     // the 10th record is not read
    const auto& s = seg.segments();
    CHECK(s.size() == 2);
    if (s.size() != 2) return;
    CHECK((s[0].ids[kFiveTuple] == std::vector<std::uint32_t>{1, 2, 1}));
    CHECK((s[0].ids[kSource] == std::vector<std::uint32_t>{1, 2, 1}));
    CHECK((s[1].ids[kFiveTuple] == std::vector<std::uint32_t>{1, 2, 3}));
    CHECK((s[1].ids[kSource] == std::vector<std::uint32_t>{1, 2, 2}));
    const auto& a = s[0].stats;
    CHECK(a.packets == 3 && a.ipv4 == 3 && a.ipv6 == 0);
    CHECK(a.skipped[static_cast<int>(Skip::non_ip)] == 1);
    CHECK(a.distinct[kFiveTuple] == 2 && a.distinct[kSource] == 2);
    CHECK(a.top_packets[kFiveTuple] == 3 && a.top_packets[kSource] == 3);   // {2,1}
    const std::uint64_t frac_unit = ns ? 1 : 1000;
    CHECK(a.first_ts_ns == 1000ull * 1000000000ull + 500 * frac_unit);
    CHECK(a.last_ts_ns == 1001ull * 1000000000ull);
    const auto& b = s[1].stats;
    CHECK(b.packets == 3 && b.ipv4 == 2 && b.ipv6 == 1);
    CHECK(b.skipped[static_cast<int>(Skip::vlan_depth)] == 1);
    CHECK(b.skipped[static_cast<int>(Skip::truncated_l2)] == 1);
    CHECK(b.skipped[static_cast<int>(Skip::non_ip)] == 0);
    CHECK(b.ports_zero[static_cast<int>(PortsZero::later_fragment)] == 1);
    CHECK(b.later_fragment_ipv4 == 1 && b.later_fragment_ipv6 == 0);
    CHECK(a.later_fragment_ipv4 == 0 && a.later_fragment_ipv6 == 0);
    CHECK(b.distinct[kFiveTuple] == 3 && b.distinct[kSource] == 2);
    CHECK(b.top_packets[kFiveTuple] == 2);       // {1,1,1}
    CHECK(b.top_packets[kSource] == 3);          // {1,2}
    CHECK(b.first_ts_ns == 1001ull * 1000000000ull + 3 * frac_unit);
    CHECK(b.last_ts_ns == 1002ull * 1000000000ull + 250000 * frac_unit);
}

void test_parse_cases() {
    auto P = [](const Bytes& f, std::size_t cap = SIZE_MAX) {
        return parse_packet(f.data(), std::min(cap, f.size()));
    };
    // IPv4 header cut at 19 bytes -> truncated_l3; exactly 20 -> kept (ports 0).
    CHECK(P(eth(0x0800, {}, ipv4(A, B, 6, 0, ports(1, 2))), 14 + 19).skip == Skip::truncated_l3);
    CHECK(P(eth(0x0800, {}, ipv4(A, B, 6, 0, ports(1, 2))), 14 + 20).ports_zero == PortsZero::l4_truncated);
    // EtherType IPv4 but version nibble 6 -> malformed; IHL 4 -> malformed.
    CHECK(P(eth(0x0800, {}, ipv4(A, B, 6, 0, ports(1, 2), 5, 6))).skip == Skip::malformed_l3);
    CHECK(P(eth(0x0800, {}, ipv4(A, B, 6, 0, ports(1, 2), 4))).skip == Skip::malformed_l3);
    // IPv6 header cut -> truncated_l3; VLAN tag cut -> truncated_l2.
    CHECK(P(eth(0x86dd, {}, ipv6(1, 2, 6, ports(1, 2))), 14 + 39).skip == Skip::truncated_l3);
    CHECK(P(eth(0x0800, {0x8100}, ipv4(A, B, 6, 0, ports(1, 2))), 15).skip == Skip::truncated_l2);
    // 802.3 length field (0x0040) -> non_ip.
    CHECK(P(eth(0x0040, {}, Bytes(46, 0))).skip == Skip::non_ip);
    // TCP with only 2 bytes of its header captured -> kept, ports 0.
    {
        auto r = P(eth(0x0800, {}, ipv4(A, B, 6, 0, ports(1000, 80))), 14 + 20 + 2);
        CHECK(r.skip == Skip::kept && r.ports_zero == PortsZero::l4_truncated);
        CHECK(r.key.sport == 0 && r.key.dport == 0 && r.key.proto == 6);
    }
    // IPv4 with options (IHL 6): ports read after the options.
    {
        auto r = P(eth(0x0800, {}, ipv4(A, B, 17, 0, ports(4000, 53), 6)));
        CHECK(r.skip == Skip::kept && r.ports_zero == PortsZero::none);
        CHECK(r.key.sport == 4000 && r.key.dport == 53);
    }
    // IPv4 fragment offset: lowest and highest of the 13 bits mark a later
    // fragment; DF (0x4000) and MF (0x2000) with offset 0 do not.
    for (std::uint16_t f : {0x0001, 0x1000, 0x1fff})
        CHECK(P(eth(0x0800, {}, ipv4(A, B, 6, f, ports(1, 2)))).ports_zero == PortsZero::later_fragment);
    for (std::uint16_t f : {0x4000, 0x2000, 0x6000})
        CHECK(P(eth(0x0800, {}, ipv4(A, B, 6, f, ports(1, 2)))).key.sport == 1);
    // IPv6 fragment offset: lowest and highest bit; M flag alone is not a later fragment.
    for (std::uint16_t f : {0x0001, 0x1000})
        CHECK(P(eth(0x86dd, {}, ipv6(1, 2, 44, cat(frag6(6, f, false), ports(1, 2))))).ports_zero ==
              PortsZero::later_fragment);
    // AH (51): length field 4 -> (4+2)*4 = 24 bytes, then TCP.
    {
        Bytes ah{6, 4}; ah.resize(24, 0x33);
        auto r = P(eth(0x86dd, {}, ipv6(1, 2, 51, cat(ah, ports(2222, 22)))));
        CHECK(r.key.proto == 6 && r.key.sport == 2222 && r.key.dport == 22);
    }
    // 3 of the 4 port bytes captured -> ports 0; exactly 4 -> ports taken.
    CHECK(P(eth(0x0800, {}, ipv4(A, B, 17, 0, ports(5, 6))), 14 + 20 + 3).ports_zero == PortsZero::l4_truncated);
    CHECK(P(eth(0x0800, {}, ipv4(A, B, 17, 0, ports(5, 6))), 14 + 20 + 4).key.dport == 6);
    CHECK(P(eth(0x86dd, {}, ipv6(1, 2, 44, cat(frag6(6, 0, true), ports(1, 2))))).key.sport == 1);
    // ICMP -> kept, ports 0 (not_tcp_udp).
    CHECK(P(eth(0x0800, {}, ipv4(A, B, 1, 0, ports(8, 0)))).ports_zero == PortsZero::not_tcp_udp);
    // IPv6: dest-opts(1 unit=16 bytes) + fragment(offset 0, more) + UDP -> ports taken, proto 17.
    {
        auto r = P(eth(0x86dd, {}, ipv6(1, 2, 60, cat(cat(ext(44, 1), frag6(17, 0, true)), ports(123, 456)))));
        CHECK(r.skip == Skip::kept && r.key.proto == 17 && r.key.sport == 123 && r.key.dport == 456);
    }
    // IPv6 later fragment -> ports 0, proto from the fragment header.
    {
        auto r = P(eth(0x86dd, {}, ipv6(1, 2, 44, cat(frag6(6, 10, false), ports(1, 2)))));
        CHECK(r.ports_zero == PortsZero::later_fragment && r.key.proto == 6 && r.key.sport == 0);
        CHECK(r.later_fragment);
    }
    // IPv6 later fragment whose next header is destination options: the bytes
    // after the fragment header are payload, not a header. They are shaped like
    // a dest-opts header (next = TCP) followed by ports; parsing must stop at
    // the fragment header, so proto = 60 (not 6) and ports 0.
    {
        auto r = P(eth(0x86dd, {}, ipv6(1, 2, 44, cat(cat(frag6(60, 10, false), ext(6)), ports(1, 2)))));
        CHECK(r.skip == Skip::kept && r.key.proto == 60 && r.key.sport == 0 && r.key.dport == 0);
        CHECK(r.ports_zero == PortsZero::not_tcp_udp && r.later_fragment);
        // Payload shaped like a long extension header past the capture: still not parsed.
        auto r2 = P(eth(0x86dd, {}, ipv6(1, 2, 44, cat(frag6(0, 1, true), ext(17, 200)))), 14 + 40 + 8 + 8);
        CHECK(r2.key.proto == 0 && r2.ports_zero == PortsZero::not_tcp_udp && r2.later_fragment);
    }
    // First fragment (offset 0) is not a later fragment.
    CHECK(!P(eth(0x86dd, {}, ipv6(1, 2, 44, cat(frag6(6, 0, true), ports(1, 2))))).later_fragment);
    // IPv6 extension chain cut by the snap length -> kept, ports 0, proto = header reached.
    {
        auto r = P(eth(0x86dd, {}, ipv6(1, 2, 0, cat(ext(6), ports(1, 2)))), 14 + 40 + 4);
        CHECK(r.skip == Skip::kept && r.ports_zero == PortsZero::not_tcp_udp && r.key.proto == 0);
    }
    // ICMPv6 -> not_tcp_udp; IPv4 and IPv6 keys never collide.
    {
        auto r6 = P(eth(0x86dd, {}, ipv6(1, 2, 58, ports(0, 0))));
        CHECK(r6.ports_zero == PortsZero::not_tcp_udp && r6.key.version == 6);
        auto r4 = P(eth(0x0800, {}, ipv4(0x20010db8, 0, 58, 0, ports(0, 0))));
        CHECK(r4.key.five_tuple() != r6.key.five_tuple() && r4.key.source() != r6.key.source());
    }
}

void test_partial_and_errors() {
    // 4 kept packets, segments of 3: one full segment, a partial one of 1 packet.
    std::vector<Pkt> pk;
    for (std::uint16_t i = 0; i < 4; ++i) pk.push_back({eth(0x0800, {}, ipv4(A, B, 6, 0, ports(i, 80))), 1, i});
    std::istringstream in(pcap_file(pk, false, false));
    PcapReader r(in);
    Segmenter seg(3, 2, 20);
    PcapRecord rec;
    while (!seg.done() && r.next(rec)) seg.add(parse_packet(rec.data.data(), rec.data.size()), rec.ts_ns);
    CHECK(!seg.done() && seg.segments().size() == 1 && seg.partial().packets == 1);
    CHECK(seg.segments()[0].stats.top_packets[kFiveTuple] == 3);   // top-20 of 3 flows

    std::string bad = pcap_file(pk, false, false);
    bad[0] = 0x0a;                                                 // pcapng-like magic
    std::istringstream in2(bad);
    bool threw = false;
    try { PcapReader r2(in2); } catch (const std::runtime_error&) { threw = true; }
    CHECK(threw);
    std::string cut = pcap_file(pk, false, false);
    cut.resize(cut.size() - 3);                                    // truncated last record
    std::istringstream in3(cut);
    PcapReader r3(in3);
    threw = false;
    try { while (r3.next(rec)) {} } catch (const std::runtime_error&) { threw = true; }
    CHECK(threw);
    CHECK(format_ts(1002000250000ull) == "1002.000250000");
}

std::vector<std::uint32_t> read_u32(const std::string& path) {
    std::ifstream f(path, std::ios::binary);
    std::vector<std::uint32_t> v;
    unsigned char b[4];
    while (f.read(reinterpret_cast<char*>(b), 4))
        v.push_back(b[0] | (b[1] << 8) | (b[2] << 16) | (std::uint32_t(b[3]) << 24));
    return v;
}

void test_binary(const std::string& exe) {
    char tmpl[] = "/tmp/test_pcap_flow_XXXXXX";
    const char* dir = mkdtemp(tmpl);
    CHECK(dir != nullptr);
    if (!dir) return;
    const std::string d = dir, pcap = d + "/f1.pcap", stats = d + "/stats.csv";
    { std::ofstream f(pcap, std::ios::binary); f << pcap_file(fixture1(), true, true); }
    const std::string cmd = exe + " --segments 2 --segment-packets 3 --top 2 --out-dir " + d +
                            " --stats " + stats + " < " + pcap + " > " + d + "/log.txt";
    CHECK(std::system(cmd.c_str()) == 0);
    CHECK((read_u32(d + "/5tuple_seg1.u32") == std::vector<std::uint32_t>{1, 2, 1}));
    CHECK((read_u32(d + "/src_seg2.u32") == std::vector<std::uint32_t>{1, 2, 2}));
    CHECK((read_u32(d + "/5tuple_seg2.u32") == std::vector<std::uint32_t>{1, 2, 3}));
    std::ifstream st(stats);
    std::string header, line;
    std::getline(st, header);
    CHECK(header.rfind("segment,key,packets,distinct_flows,top_k,top_packets,top_share,", 0) == 0);
    CHECK(header.size() > 40 &&
          header.compare(header.size() - 40, 40, ",later_fragment_ipv4,later_fragment_ipv6") == 0);
    std::vector<std::string> rows;
    while (std::getline(st, line)) rows.push_back(line);
    CHECK(rows.size() == 4);
    // seg 2, 5-tuple: 3 packets, 3 flows, top-2 = 2 packets; skipped vlan_depth 1, truncated_l2 1;
    // ns timestamps: 1001.000000003 .. 1002.000250000.
    if (rows.size() == 4)
        CHECK(rows[2] == "2,5tuple,3,3,2,2,0.66666667,2,1,0,1,0,1,1,0,0,0,2,"
                         "1001.000000003,1002.000250000,1.000249997,1,0");
    // Three segments requested, only two fill up: the incomplete third segment
    // (the 10th record, 1 kept packet) is reported as a `partial` row per key.
    const std::string stats3 = d + "/stats3.csv";
    const std::string cmd3 = exe + " --segments 3 --segment-packets 3 --top 2 --out-dir " + d +
                             " --stats " + stats3 + " < " + pcap + " > " + d + "/log3.txt";
    CHECK(std::system(cmd3.c_str()) == 0);
    std::ifstream st3(stats3);
    std::vector<std::string> rows3;
    std::getline(st3, line);
    while (std::getline(st3, line)) rows3.push_back(line);
    CHECK(rows3.size() == 6);
    if (rows3.size() == 6) {
        CHECK(rows3[4].rfind("partial,5tuple,1,", 0) == 0);
        CHECK(rows3[5].rfind("partial,src,1,", 0) == 0);
    }
    std::system(("rm -rf " + d).c_str());
}
} // namespace

int main(int argc, char** argv) {
    for (bool big : {false, true})
        for (bool ns : {false, true}) test_segmenter_fixture1(big, ns);
    test_parse_cases();
    test_partial_and_errors();
    if (argc > 1) test_binary(argv[1]);
    else std::cout << "(end-to-end check of pcap_to_ids skipped: no binary given)\n";
    if (failures) { std::cerr << failures << " check(s) failed\n"; return 1; }
    std::cout << "PASS: pcap parsing (VLAN/QinQ, IPv4 options/fragments, IPv6 extension headers/fragments, "
                 "non-IP, truncation), segmentation, dense IDs, statistics"
              << (argc > 1 ? ", pcap_to_ids end-to-end" : "") << "\n";
    return 0;
}
