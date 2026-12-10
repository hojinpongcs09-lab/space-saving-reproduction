# Real-trace experiment: pre-registration (amendment A5)

Written 2026-12-07, while the trace was still downloading and before any of
its contents were inspected. Changes after this point are added as dated
amendments at the end; this section is not edited.

## Data

* MAWI Working Group Traffic Archive, samplepoint-F, 2026-12-06 14:00 JST
  (`http://mawi.nezu.wide.ad.jp/mawi/samplepoint-F/2026/202612061400.pcap.gz`,
  9,990,898,937 bytes). Packet headers only; IP addresses anonymised by the
  archive (Crypto-PAn). Terms: research use only.
* Stored locally in `data/mawi/samplepoint-F/2026-12-06/` (gitignored, read-only
  inside containers). Committed: URL, SHA-256, the conversion code and aggregate
  results. Not committed: the trace, the converted ID streams, any per-flow
  listing.

## Conversion (trace → ID stream)

* Read packets in file order. Keep IPv4 and IPv6 packets (after Ethernet and up
  to two VLAN tags); skip everything else and count what is skipped, by reason.
* Primary flow key: 5-tuple (source address, destination address, IP protocol,
  source port, destination port). Ports are taken only for TCP/UDP with the
  transport header present in the capture and in the first fragment; otherwise
  both ports are 0.
* Secondary flow key: source address only (heavy-hitter sources).
* IDs: dense integers in order of first appearance **within each segment**
  (1, 2, 3, …), so the stream is deterministic given the file.
* Segments: 5 consecutive, disjoint segments of N = 2,000,000 kept packets
  each, starting at kept packet 0, 2M, 4M, 6M, 8M. Segments play the role of
  the seeds in the synthetic experiments. If the trace has fewer than 10M kept
  packets, use as many full segments as exist and report that.
* Recorded per segment: packet count, distinct flows, share of the top-20
  flows, skipped-packet counts, first/last timestamps (duration in seconds).

## Experiment

* Same parameters as the main grid: W = 100,000 packets, k = 20, Q = 50,000,
  M ∈ {400, 800, 1600, 3200, 6400, 10000}, methods Cumulative, Periodic-Reset,
  Naive and Bound-Aware with B ∈ {2, 4, 8}, `--validate` on.
* 2 flow keys × 5 segments × 6 M. Runs in a container with the image used for
  the supplementary run, network disabled, trace mounted read-only.

## Reported

* Tie-aware recall, all queries / aligned / non-aligned, mean ± SD over the
  5 segments, per flow key and M.
* Same-segment difference Block − Periodic-Reset (pp): mean, SD, min, max,
  wins/ties/losses out of 5.
* Bound violations (expected 0) and certified-query correctness.
* Trace description: per-segment statistics above.

## Expectations (E8)

* Non-aligned queries: Block-based ≥ Periodic-Reset for M/B ≥ 200, with a gap
  smaller than in the switching/burst workloads (real heavy hitters change
  more slowly than the injected episodes). No prediction of the size.
* Aligned queries: Block and Periodic-Reset close, as in the synthetic runs.
* Source-address key: more skewed than 5-tuple, so higher recall for every
  method and smaller differences.

## Limits stated in advance

* One trace, one link, one 15-minute interval; the 5 segments are consecutive
  parts of the same capture and are not independent samples.
* A count-based window of 100,000 packets is a short time span on this link
  (expected well under a second); results say nothing about time-based windows.
* There are no injected episodes, so the reset-boundary and block-boundary
  mechanism analyses (RQ1 point 7, A4) cannot be done on this data; only
  aggregate accuracy is compared.
* Anonymisation is prefix-preserving and one-to-one within a trace, so flow
  identity and counts are unaffected.

## Addendum 2026-12-07: downloaded file (facts only; nothing above changed)

* SHA-256 of `202612061400.pcap.gz`:
  `cc4a0dc89e7ebe265a7edc196245cbb0854874f6961b4d48ea362e9980417762`;
  `gzip -t` passed. The archive's info page `202612061400.html` is stored next
  to it (not committed).
* From the archive's info page (not yet checked against the file): 14:00:00–14:15:00,
  899.99 s; 411,505,752 packets, 87.44 % IPv4 and 12.46 % IPv6; average rate
  2,868 Mbit/s; snap length 96 bytes (enough for Ethernet + 2 VLAN tags +
  IPv6 + TCP/UDP ports); uncompressed pcap 31,336 MB.
* Implied time scale at ~457,000 packets/s: W = 100,000 packets ≈ 0.22 s, one
  2M-packet segment ≈ 4.4 s, all 5 segments ≈ 22 s from the start of the
  capture. The limit "well under a second" stated above holds.
