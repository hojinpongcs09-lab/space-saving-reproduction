#pragma once
// pcap -> dense flow-ID streams for the real-trace experiment (amendment A5,
// docs/REAL_TRACE.md). No external dependencies (no libpcap, no zlib): the
// classic pcap format is read from a std::istream, typically `zcat` output.
//
// Implementation choices that A5 leaves open are documented in
// docs/REAL_TRACE_IMPLEMENTATION.md and summarised at each function.

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <istream>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <vector>

namespace pcapflow {

// ---- pcap container ---------------------------------------------------------

struct PcapHeader {
    bool swapped = false;      // file byte order differs from little-endian host reading
    bool nanosecond = false;   // timestamp fraction in ns (magic a1b23c4d) instead of µs
    std::uint32_t snaplen = 0;
    std::uint32_t linktype = 0;
};

struct PcapRecord {
    std::uint64_t ts_ns = 0;   // timestamp in ns since the epoch
    std::uint32_t orig_len = 0;
    std::vector<std::uint8_t> data;   // captured bytes (incl_len)
};

inline std::uint32_t rd32le(const std::uint8_t* p) {
    return std::uint32_t(p[0]) | (std::uint32_t(p[1]) << 8) | (std::uint32_t(p[2]) << 16) |
           (std::uint32_t(p[3]) << 24);
}
inline std::uint32_t rd32be(const std::uint8_t* p) {
    return (std::uint32_t(p[0]) << 24) | (std::uint32_t(p[1]) << 16) | (std::uint32_t(p[2]) << 8) |
           std::uint32_t(p[3]);
}
inline std::uint16_t rd16be(const std::uint8_t* p) {
    return static_cast<std::uint16_t>((p[0] << 8) | p[1]);
}

class PcapReader {
public:
    explicit PcapReader(std::istream& in) : in_(in) {
        std::uint8_t h[24];
        if (!read_exact(h, sizeof h)) throw std::runtime_error("pcap: missing global header");
        const std::uint32_t le = rd32le(h);
        if (le == 0xa1b2c3d4u) { hdr_.swapped = false; hdr_.nanosecond = false; }
        else if (le == 0xa1b23c4du) { hdr_.swapped = false; hdr_.nanosecond = true; }
        else if (le == 0xd4c3b2a1u) { hdr_.swapped = true; hdr_.nanosecond = false; }
        else if (le == 0x4d3cb2a1u) { hdr_.swapped = true; hdr_.nanosecond = true; }
        else throw std::runtime_error("pcap: unknown magic (pcapng is not supported)");
        hdr_.snaplen = u32(h + 16);
        hdr_.linktype = u32(h + 20) & 0x0fffffffu;   // upper bits: FCS info
        if (hdr_.linktype != 1)
            throw std::runtime_error("pcap: only Ethernet (linktype 1) is supported, got " +
                                     std::to_string(hdr_.linktype));
    }
    const PcapHeader& header() const { return hdr_; }

    // false at a clean end of file; throws on a truncated record.
    bool next(PcapRecord& r) {
        std::uint8_t h[16];
        in_.read(reinterpret_cast<char*>(h), sizeof h);
        const auto got = in_.gcount();
        if (got == 0) return false;
        if (got != static_cast<std::streamsize>(sizeof h))
            throw std::runtime_error("pcap: truncated record header");
        const std::uint64_t sec = u32(h), frac = u32(h + 4);
        const std::uint32_t incl = u32(h + 8);
        r.orig_len = u32(h + 12);
        if (incl > (1u << 18)) throw std::runtime_error("pcap: implausible record length");
        r.ts_ns = sec * 1000000000ull + (hdr_.nanosecond ? frac : frac * 1000ull);
        r.data.resize(incl);
        if (incl && !read_exact(r.data.data(), incl)) throw std::runtime_error("pcap: truncated record data");
        ++records_;
        return true;
    }
    std::uint64_t records() const { return records_; }

private:
    std::uint32_t u32(const std::uint8_t* p) const {
        // Magic read little-endian as a1b2c3d4 => fields are little-endian.
        return hdr_.swapped ? rd32be(p) : rd32le(p);
    }
    bool read_exact(std::uint8_t* p, std::size_t n) {
        in_.read(reinterpret_cast<char*>(p), static_cast<std::streamsize>(n));
        return in_.gcount() == static_cast<std::streamsize>(n);
    }
    std::istream& in_;
    PcapHeader hdr_;
    std::uint64_t records_ = 0;
};

// ---- packet parsing ---------------------------------------------------------

enum class Skip : int {
    kept = -1,
    truncated_l2 = 0,     // fewer than 14 bytes, or a VLAN tag cut off
    vlan_depth = 1,       // more than two VLAN tags
    non_ip = 2,           // any other EtherType / 802.3 length field (ARP, MPLS, PPPoE, LLDP ...)
    truncated_l3 = 3,     // IPv4 < 20 or IPv6 < 40 captured bytes
    malformed_l3 = 4,     // version nibble disagrees with EtherType, or IPv4 IHL < 5
};
constexpr int kSkipReasons = 5;
inline const char* skip_name(int i) {
    static const char* n[kSkipReasons] = {"truncated_l2", "vlan_depth", "non_ip", "truncated_l3", "malformed_l3"};
    return n[i];
}

enum class PortsZero : int {
    none = -1,            // ports taken from the TCP/UDP header
    not_tcp_udp = 0,      // upper-layer protocol is not TCP (6) / UDP (17)
    later_fragment = 1,   // IPv4 offset != 0, or IPv6 fragment header with offset != 0
    l4_truncated = 2,     // TCP/UDP but fewer than 4 captured bytes of its header.
                          // An IPv6 extension-header chain cut off by the snap length
                          // leaves the extension header as protocol -> not_tcp_udp.
};
constexpr int kPortsZeroReasons = 3;
inline const char* ports_zero_name(int i) {
    static const char* n[kPortsZeroReasons] = {"ports0_not_tcp_udp", "ports0_later_fragment", "ports0_l4_truncated"};
    return n[i];
}

struct FlowKey {
    std::uint8_t version = 0;                  // 4 or 6
    std::array<std::uint8_t, 16> src{};        // IPv4 uses the first 4 bytes
    std::array<std::uint8_t, 16> dst{};
    std::uint8_t proto = 0;
    std::uint16_t sport = 0, dport = 0;

    // Fixed-width byte strings used as exact hash-map keys (no hash collisions
    // can merge two flows: the map compares the full bytes).
    std::string five_tuple() const {
        std::string s(38, '\0');
        s[0] = static_cast<char>(version);
        std::memcpy(&s[1], src.data(), 16);
        std::memcpy(&s[17], dst.data(), 16);
        s[33] = static_cast<char>(proto);
        s[34] = static_cast<char>(sport >> 8); s[35] = static_cast<char>(sport & 0xff);
        s[36] = static_cast<char>(dport >> 8); s[37] = static_cast<char>(dport & 0xff);
        return s;
    }
    std::string source() const {
        std::string s(17, '\0');
        s[0] = static_cast<char>(version);
        std::memcpy(&s[1], src.data(), 16);
        return s;
    }
};

struct ParseResult {
    Skip skip = Skip::kept;
    PortsZero ports_zero = PortsZero::none;
    bool later_fragment = false;   // IPv4 offset != 0 or IPv6 fragment offset != 0
    FlowKey key;
};

// Ethernet II, up to two 802.1Q/802.1ad tags (0x8100, 0x88a8, 0x9100), then IPv4/IPv6.
inline ParseResult parse_packet(const std::uint8_t* p, std::size_t n) {
    ParseResult r;
    if (n < 14) { r.skip = Skip::truncated_l2; return r; }
    std::size_t off = 12;
    std::uint16_t type = rd16be(p + off);
    int tags = 0;
    while (type == 0x8100 || type == 0x88a8 || type == 0x9100) {
        if (++tags > 2) { r.skip = Skip::vlan_depth; return r; }
        off += 4;
        if (n < off + 2) { r.skip = Skip::truncated_l2; return r; }
        type = rd16be(p + off);
    }
    off += 2;   // start of L3
    if (type != 0x0800 && type != 0x86dd) { r.skip = Skip::non_ip; return r; }

    FlowKey& k = r.key;
    std::size_t l4 = 0;            // offset of the upper-layer header
    bool later_fragment = false;
    bool chain_cut = false;        // IPv6 extension headers ran past the capture
    if (type == 0x0800) {
        if (n < off + 20) { r.skip = Skip::truncated_l3; return r; }
        const std::uint8_t* ip = p + off;
        if ((ip[0] >> 4) != 4 || (ip[0] & 0x0f) < 5) { r.skip = Skip::malformed_l3; return r; }
        k.version = 4;
        k.proto = ip[9];
        std::memcpy(k.src.data(), ip + 12, 4);
        std::memcpy(k.dst.data(), ip + 16, 4);
        later_fragment = (rd16be(ip + 6) & 0x1fff) != 0;
        l4 = off + 4u * (ip[0] & 0x0f);
    } else {
        if (n < off + 40) { r.skip = Skip::truncated_l3; return r; }
        const std::uint8_t* ip = p + off;
        if ((ip[0] >> 4) != 6) { r.skip = Skip::malformed_l3; return r; }
        k.version = 6;
        std::memcpy(k.src.data(), ip + 8, 16);
        std::memcpy(k.dst.data(), ip + 24, 16);
        std::uint8_t nh = ip[6];
        std::size_t q = off + 40;
        // Walk hop-by-hop (0), routing (43), fragment (44), destination options (60)
        // and AH (51). Any other value is the upper-layer protocol (incl. ESP 50,
        // no-next-header 59). The key's protocol is the last next-header value
        // reached; if the chain is cut off by the snap length, ports are 0.
        // A fragment header with offset != 0 ends the walk: the rest of the
        // packet continues the original payload and holds no headers, so the
        // protocol is that fragment header's next-header value and the ports
        // are 0 (as for an IPv4 later fragment).
        for (int guard = 0; guard < 16; ++guard) {
            if (nh != 0 && nh != 43 && nh != 44 && nh != 60 && nh != 51) break;
            if (n < q + 8) { chain_cut = true; break; }
            const std::uint8_t next = p[q];
            std::size_t len;
            if (nh == 44) {
                if (rd16be(p + q + 2) & 0xfff8) { later_fragment = true; nh = next; break; }
                len = 8;
            } else if (nh == 51) {
                len = (std::size_t(p[q + 1]) + 2) * 4;
            } else {
                len = (std::size_t(p[q + 1]) + 1) * 8;
            }
            nh = next;
            q += len;
        }
        k.proto = nh;
        l4 = q;
    }

    if (k.proto != 6 && k.proto != 17) r.ports_zero = PortsZero::not_tcp_udp;
    else if (later_fragment) r.ports_zero = PortsZero::later_fragment;
    else if (chain_cut || n < l4 + 4) r.ports_zero = PortsZero::l4_truncated;
    else {
        k.sport = rd16be(p + l4);
        k.dport = rd16be(p + l4 + 2);
    }
    if (r.ports_zero != PortsZero::none) k.sport = k.dport = 0;
    r.later_fragment = later_fragment;
    return r;
}

// ---- segmentation and dense IDs --------------------------------------------

enum KeyKind { kFiveTuple = 0, kSource = 1, kKeyKinds = 2 };
inline const char* key_name(int k) { return k == kFiveTuple ? "5tuple" : "src"; }

struct SegmentStats {
    std::uint64_t packets = 0;                   // kept packets
    std::uint64_t ipv4 = 0, ipv6 = 0;
    std::array<std::uint64_t, kSkipReasons> skipped{};
    std::array<std::uint64_t, kPortsZeroReasons> ports_zero{};
    std::uint64_t later_fragment_ipv4 = 0, later_fragment_ipv6 = 0;   // any protocol
    std::uint64_t first_ts_ns = 0, last_ts_ns = 0;
    std::array<std::uint64_t, kKeyKinds> distinct{};
    std::array<std::uint64_t, kKeyKinds> top_packets{};   // packets of the top-`top` flows
};

// Feeds parsed packets; keeps `segments` full segments of `segment_packets`
// kept packets. Skipped packets are attributed to the segment being filled.
// IDs are 1, 2, 3, ... in order of first appearance within each segment.
class Segmenter {
public:
    Segmenter(std::size_t segment_packets, std::size_t segments, std::size_t top)
        : seg_packets_(segment_packets), segments_(segments), top_(top) {
        if (!segment_packets || !segments) throw std::invalid_argument("segments must be non-empty");
        start_segment();
    }
    bool done() const { return finished_.size() >= segments_; }

    // Returns true if the packet was kept.
    bool add(const ParseResult& pr, std::uint64_t ts_ns) {
        if (done()) throw std::logic_error("Segmenter: all segments are full");
        SegmentStats& s = cur_stats_;
        if (pr.skip != Skip::kept) { ++s.skipped[static_cast<int>(pr.skip)]; return false; }
        if (s.packets == 0) s.first_ts_ns = ts_ns;
        s.last_ts_ns = ts_ns;
        ++s.packets;
        if (pr.key.version == 4) ++s.ipv4; else ++s.ipv6;
        if (pr.ports_zero != PortsZero::none) ++s.ports_zero[static_cast<int>(pr.ports_zero)];
        if (pr.later_fragment) ++(pr.key.version == 4 ? s.later_fragment_ipv4 : s.later_fragment_ipv6);
        const std::string keys[kKeyKinds] = {pr.key.five_tuple(), pr.key.source()};
        for (int k = 0; k < kKeyKinds; ++k) {
            auto& map = ids_[k];
            const auto it = map.emplace(keys[k], static_cast<std::uint32_t>(map.size() + 1)).first;
            cur_ids_[k].push_back(it->second);
        }
        if (s.packets == seg_packets_) finish_segment();
        return true;
    }

    // Completed segments: streams[k] for each key kind, plus stats.
    struct Segment {
        std::array<std::vector<std::uint32_t>, kKeyKinds> ids;
        SegmentStats stats;
    };
    const std::vector<Segment>& segments() const { return finished_; }
    // The partially filled segment (dropped from the experiment, reported).
    const SegmentStats& partial() const { return cur_stats_; }

private:
    void start_segment() {
        cur_stats_ = SegmentStats{};
        for (int k = 0; k < kKeyKinds; ++k) {
            ids_[k].clear();
            ids_[k].reserve(seg_packets_ / 2 + 16);
            cur_ids_[k].clear();
            cur_ids_[k].reserve(seg_packets_);
        }
    }
    void finish_segment() {
        Segment seg;
        seg.stats = cur_stats_;
        for (int k = 0; k < kKeyKinds; ++k) {
            seg.stats.distinct[k] = ids_[k].size();
            std::vector<std::uint64_t> counts(ids_[k].size() + 1, 0);
            for (auto id : cur_ids_[k]) ++counts[id];
            const std::size_t t = std::min(top_, counts.size());
            std::partial_sort(counts.begin(), counts.begin() + t, counts.end(), std::greater<>());
            for (std::size_t i = 0; i < t; ++i) seg.stats.top_packets[k] += counts[i];
            seg.ids[k] = std::move(cur_ids_[k]);
        }
        finished_.push_back(std::move(seg));
        if (!done()) start_segment();
        else { cur_stats_ = SegmentStats{}; for (auto& m : ids_) m.clear(); }
    }

    std::size_t seg_packets_, segments_, top_;
    std::array<std::unordered_map<std::string, std::uint32_t>, kKeyKinds> ids_;
    std::array<std::vector<std::uint32_t>, kKeyKinds> cur_ids_;
    SegmentStats cur_stats_;
    std::vector<Segment> finished_;
};

// Formats ns since the epoch as seconds with 9 decimals (exact, no float).
inline std::string format_ts(std::uint64_t ns) {
    std::string frac = std::to_string(ns % 1000000000ull);
    return std::to_string(ns / 1000000000ull) + "." + std::string(9 - frac.size(), '0') + frac;
}

} // namespace pcapflow
