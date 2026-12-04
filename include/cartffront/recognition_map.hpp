#pragma once
#include "cartffront/geometry.hpp"
#include <cstdint>
#include <span>
#include <string_view>
#include <vector>

namespace cartffront {
// Core/shell rank center distance, breaking ties by cell ID.
// Dispersed assigns a uniform random subset without enforcing minimum separation.
std::vector<double> make_recognition_map(std::span<const Sphere> geometry, std::string_view layout,
                                         std::size_t negative_count,
                                         double positive_recognition = 1.0,
                                         std::uint64_t map_seed = 2026);
}
