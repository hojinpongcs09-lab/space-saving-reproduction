#pragma once

#include <charconv>
#include <cmath>
#include <cstdint>
#include <limits>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace experiment {

inline std::uint64_t unsigned_integer(const std::string& value) {
    std::uint64_t n = 0;
    const auto end = value.data() + value.size();
    const auto result = std::from_chars(value.data(), end, n);
    if (result.ec != std::errc{} || result.ptr != end)
        throw std::invalid_argument("expected unsigned integer: " + value);
    return n;
}

inline std::size_t positive(const std::string& value) {
    const auto n = unsigned_integer(value);
    if (!n || n > std::numeric_limits<std::size_t>::max())
        throw std::invalid_argument("expected positive integer: " + value);
    return static_cast<std::size_t>(n);
}

inline std::vector<double> alphas(const std::string& csv) {
    if (csv.empty() || csv.back() == ',') throw std::invalid_argument("incomplete alpha list");
    std::stringstream input(csv);
    std::vector<double> values;
    std::set<double> seen;
    std::string token;
    while (std::getline(input, token, ',')) {
        std::size_t end = 0;
        const double alpha = std::stod(token, &end);
        if (end != token.size() || !std::isfinite(alpha) || alpha < 0 || !seen.insert(alpha).second)
            throw std::invalid_argument("invalid or duplicate alpha: " + token);
        values.push_back(alpha);
    }
    return values;
}

}  // namespace experiment
