#include "cartffront/dual_antigen.hpp"
#include <algorithm>
#include <random>
#include <stdexcept>
namespace cartffront {
AntigenStrategy parse_antigen_strategy(std::string_view name) {
    if (name == "A")
        return AntigenStrategy::a;
    if (name == "B")
        return AntigenStrategy::b;
    if (name == "OR")
        return AntigenStrategy::either;
    throw std::invalid_argument("Strategy must be A, B or OR");
}
std::size_t antigen_class(AntigenProfile p) {
    if (p.a && p.b)
        return 2;
    if (p.a)
        return 0;
    if (p.b)
        return 1;
    return 3;
}
double antigen_recognition(AntigenProfile p, AntigenStrategy strategy) {
    switch (strategy) {
    case AntigenStrategy::a:
        return p.a ? 1. : 0.;
    case AntigenStrategy::b:
        return p.b ? 1. : 0.;
    case AntigenStrategy::either:
        return (p.a || p.b) ? 1. : 0.;
    }
    throw std::invalid_argument("Unknown antigen strategy");
}
std::vector<AntigenProfile> make_antigen_profiles(std::array<std::size_t, 4> counts,
                                                  std::uint64_t seed) {
    std::size_t total = 0;
    for (auto n : counts) {
        if (n > 1000000 - total)
            throw std::length_error("At most one million profiles");
        total += n;
    }
    std::vector<AntigenProfile> result;
    result.reserve(total);
    constexpr std::array<AntigenProfile, 4> profiles{
        {{true, false}, {false, true}, {true, true}, {false, false}}};
    for (std::size_t i = 0; i < 4; ++i)
        result.insert(result.end(), counts[i], profiles[i]);
    std::seed_seq sequence{0x414e5449u, static_cast<std::uint32_t>(seed),
                           static_cast<std::uint32_t>(seed >> 32)};
    std::mt19937_64 rng(sequence);
    for (std::size_t i = result.size(); i > 1; --i) {
        const auto bound = static_cast<std::uint64_t>(i);
        const auto threshold = (std::uint64_t{0} - bound) % bound;
        std::uint64_t value;
        do {
            value = rng();
        } while (value < threshold);
        std::swap(result[i - 1], result[static_cast<std::size_t>(value % bound)]);
    }
    return result;
}
}
