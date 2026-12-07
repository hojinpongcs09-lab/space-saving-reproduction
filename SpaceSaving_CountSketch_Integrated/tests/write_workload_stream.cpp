// Test helper for --trace-file: writes the stream windowed_experiment would
// generate for (scenario, alpha index, repeat) as raw little-endian uint32 IDs.
// Usage: write_workload_stream SCENARIO EVENTS ALPHABET WINDOW TOPK ALPHA SEED ALPHA_INDEX REPEAT OUT
#include "workloads.hpp"

#include <fstream>
#include <iostream>
#include <string>

int main(int argc, char** argv) {
    if (argc != 11) { std::cerr << "usage: see source\n"; return 2; }
    const std::string scenario = argv[1];
    const auto events = std::stoull(argv[2]), alphabet = std::stoull(argv[3]), window = std::stoull(argv[4]),
               topk = std::stoull(argv[5]);
    const double alpha = std::stod(argv[6]);
    const auto base = workloads::base_seed(std::stoull(argv[7]), std::stoull(argv[8]), std::stoull(argv[9]));
    const auto s = workloads::generate(scenario, events, alphabet, window, topk, alpha, base,
                                       workloads::ChallengingParams{});
    std::ofstream f(argv[10], std::ios::binary);
    for (auto x : s.data) {
        const unsigned char b[4] = {static_cast<unsigned char>(x), static_cast<unsigned char>(x >> 8),
                                    static_cast<unsigned char>(x >> 16), static_cast<unsigned char>(x >> 24)};
        f.write(reinterpret_cast<const char*>(b), 4);
    }
    return f ? 0 : 1;
}
