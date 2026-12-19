# Real-trace experiment: implementation notes (amendment A5)

The pre-registration is `docs/REAL_TRACE.md`; it is not edited. This file
records how the implementation fills in points A5 leaves open.

What was seen of the trace while implementing (times +0800, 2026-12-07;
corrected after the final review, the earlier wording covered only item 1):

1. Before the commit of 04:23 that added the converter and the first two sections of this
   file: the converter's statistics of segment 1 (2,000,000 kept packets,
   483,978 5-tuple / 58,845 source flows, top-20 share 25.4 % / 51.8 %,
   2,079 non-IP packets, 3.83 s), while checking that the converter runs.
2. 04:42, before the commits that added the analysis script and the trace
   stage (with the last two sections of this file): the quick pipeline on the first
   2 × 200,000 packets with W = 20,000, k = 10, M ∈ {80, 400}, i.e. recall
   and Block − Periodic tables for both keys at those small parameters. No
   code or analysis rule was changed between this run and the two commits.
3. 04:43, after all code was committed: segment 1 at the official parameters
   with M = 1600 only, both keys, all methods (e.g. 5-tuple Periodic-Reset
   non-aligned recall 77.6 %, Naive B=2 − Periodic +20.5 pp).

None of these outputs led to a change of the conversion rules, the methods or
the analysis.

4. 2026-12-07 07:05 UTC (15:05 +0800), after the PR #9 review found that the
   converter kept walking IPv6 extension headers after a non-initial fragment
   header (fixed in the commit that adds this item): the converter before and
   after the fix was run on the official input (5 × 2,000,000 kept packets),
   in the development container, output in scratch space only. Only the
   following were looked at: the sha256 of the ten ID streams (identical
   before and after), the statistics CSV (all existing columns identical, and
   identical to the official run's `trace/segments.csv`), and the new
   `later_fragment_ipv4` / `later_fragment_ipv6` counts (IPv4 350, 218, 177,
   164, 154 in segments 1–5; IPv6 0 in every segment). No recall or other
   experiment result was computed or looked at. The official trace results
   are therefore not affected.

## Converter: `build/pcap_to_ids` (`src/pcap_to_ids.cpp`, `include/pcap_flow.hpp`)

```
zcat 202612061400.pcap.gz | build/pcap_to_ids --out-dir DIR --stats stats.csv \
    [--segments 5] [--segment-packets 2000000] [--top 20]
```

* Input: classic pcap on stdin (no libpcap, no zlib). Magic `a1b2c3d4`
  (µs) and `a1b23c4d` (ns), either byte order. pcapng is rejected. Only
  linktype 1 (Ethernet) is accepted; anything else stops with an error.
  A truncated record (cut in the middle) is an error, not a skip.
* Reading stops as soon as the last segment is full, so `zcat` ends with
  SIGPIPE (exit status 141); the pipeline accepts 0 or 141 from `zcat` and
  requires 0 from the converter.
* Link layer: Ethernet II; up to two tags with TPID 0x8100, 0x88a8 or 0x9100.
* Kept packets: EtherType 0x0800 or 0x86dd with a complete fixed IP header
  (20 / 40 captured bytes) and a matching version nibble (IPv4 also IHL ≥ 5).
* Skip reasons (counted per segment, attributed to the segment being filled):

  | reason | meaning |
  |---|---|
  | `truncated_l2` | fewer than 14 bytes, or a VLAN tag cut off |
  | `vlan_depth` | a third VLAN tag |
  | `non_ip` | any other EtherType or an 802.3 length field (ARP, MPLS, PPPoE, LLDP, …) |
  | `truncated_l3` | IPv4 < 20 or IPv6 < 40 captured bytes after L2 |
  | `malformed_l3` | version nibble ≠ EtherType, or IPv4 IHL < 5 |

* Protocol in the key: IPv4 protocol field. IPv6: the extension headers
  hop-by-hop (0), routing (43), fragment (44), destination options (60) and
  AH (51) are walked; the first other next-header value is the protocol (ESP
  50 and no-next-header 59 included). If the chain runs past the captured
  bytes, the protocol is the extension header reached (ports 0). A fragment
  header with offset ≠ 0 ends the walk (the rest is payload): the protocol is
  that header's next-header value and the ports are 0.
* Ports (A5: "only for TCP/UDP with the transport header present … and in
  the first fragment; otherwise both 0"), counted by reason:
  `ports0_not_tcp_udp`, `ports0_later_fragment` (IPv4 offset ≠ 0; IPv6
  fragment header with offset ≠ 0), `ports0_l4_truncated` (fewer than 4
  captured bytes at the transport header, e.g. long IPv4 options).
  SCTP/DCCP ports are not used (A5 names TCP/UDP only).
* Keys are compared as exact bytes (IP version, 16-byte addresses with IPv4
  in the first 4 bytes, protocol, ports), so two flows are never merged by a
  hash collision, and IPv4/IPv6 never collide.
  - `5tuple`: version, source, destination, protocol, source port, destination port.
  - `src`: version, source address.
* Segments: kept packets 0..N−1, N..2N−1, …; IDs 1, 2, 3, … in order of first
  appearance, restarted in each segment, separately for each key. One pass
  produces both keys from the same kept packets. An incomplete last segment
  is not written; its statistics appear as a `partial` row for each key.
* Output: `DIR/5tuple_seg<i>.u32`, `DIR/src_seg<i>.u32` (i = 1..S): raw
  little-endian uint32 IDs, one per kept packet, no header (file size =
  4 × N). These are written only to scratch space (`/work` in the container),
  never to `results/` or `data/`.
* Statistics CSV, one row per segment × key: `packets`, `distinct_flows`,
  `top_k`, `top_packets` / `top_share` (packets of the `top_k` largest flows of
  the whole segment, divided by `packets`), `ipv4`, `ipv6`, the three
  `ports0_*` and five `skipped_*` counts, `skipped_total`, `first_ts`,
  `last_ts`, `duration_s` (timestamps of the first and last kept packet,
  seconds with 9 decimals, computed in integers), then (appended later, the
  columns before them are unchanged) `later_fragment_ipv4` and
  `later_fragment_ipv6`: packets with a nonzero fragment offset, of any
  protocol. Key-independent columns repeat in both rows of a segment.

## Tests

`tests/test_pcap_flow.cpp` (`make test-pcap`, part of `make test`) builds small
pcap files byte by byte: all four header variants; VLAN, QinQ and a third tag;
ARP and an 802.3 frame; IPv4 options, first and later fragments (lowest and
highest offset bit, DF/MF alone); IPv6 hop-by-hop, destination options, AH,
fragment headers (first and later, and a later fragment whose payload looks
like further extension headers, which must not be parsed) and a chain cut by
the snap length; ICMP
and ICMPv6; truncation at every layer boundary; segment boundaries, an
incomplete last segment, early stop, a truncated record and a bad magic. The
expected IDs and statistics are worked out by hand in the comments; the last
part runs `build/pcap_to_ids` end to end and compares the files byte by byte.

## Experiment input: `windowed_experiment --trace-file`

`--trace-file PATH --trace-label 'key=<5tuple|src>;segment=<i>'` replaces the
generated workloads with one stream. CSV and per-query log rows carry
`scenario=trace`, `alpha=0`, `repeat=0`, `seed=0`, `alphabet` = largest ID,
`events` = stream length, and the label in `workload_params`, which is how
flow key and segment are told apart. Detection-delay columns are NaN (no
injected flows). All 8 method configurations, `--validate` and
`--query-log` work as for generated streams. `tests/test_trace_input.sh`
checks that a generated stream written to a file and read back gives
byte-identical per-query results.

## Pipeline: `run_experiments.sh --stages verify,trace`

`container/inside/pipeline_trace.sh`, in the accuracy container (network
off, `/source` read-only):

1. SHA-256 of `data/mawi/samplepoint-F/2026-12-06/202612061400.pcap.gz`
   against the value in the addendum of `docs/REAL_TRACE.md`; any mismatch
   stops the stage (`trace/trace_sha256.txt`).
2. Copy source, `make all`, `make test`.
3. `zcat | pcap_to_ids` into `/work/trace` (5 × 2,000,000 kept packets; quick:
   2 × 200,000). The streams are deleted at the end and never reach
   `/results` or `data/`. Statistics: `trace/segments.csv`, `trace/convert.log`.
4. 2 keys × segments × M ∈ {400, 800, 1600, 3200, 6400, 10000} jobs (quick:
   M ∈ {80, 400}, W = 20,000, k = 10, Q = 10,000), W = 100,000, k = 20,
   Q = 50,000, B ∈ {2, 4, 8}, `--validate`: `trace/runs/*.csv`,
   `trace/query_logs/*.queries.csv.gz`, `trace/job_logs/*.log`.
5. `scripts/analyze_trace.py` → `analysis/trace/` (`TRACE_RESULTS.md`,
   `trace_recall.csv`, `trace_paired.csv`, `trace_validation.csv`,
   `trace_segments.csv`); exits non-zero on a bound violation, a missing run
   or a job that did not finish.

Committed from a run: the statistics, CSVs, per-query logs (no flow IDs)
and analysis. Not committed: the trace and the converted streams.
