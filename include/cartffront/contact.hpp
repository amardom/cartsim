#pragma once
#include "cartffront/geometry.hpp"
#include <cstddef>
#include <optional>
#include <span>

namespace cartffront {
struct ContactMove {
    Vec3 position;
    std::optional<std::size_t> obstacle_index;
};
// Lengths are in micrometers. Tangencies and separating motion are allowed; initial overlap is rejected.
[[nodiscard]] ContactMove move_until_contact(Vec3 start, Vec3 displacement, double radius,
                                             std::span<const Sphere> obstacles);
}
