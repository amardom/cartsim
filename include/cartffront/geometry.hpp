#pragma once

#include <vector>
#include <cstddef>
#include <cstdint>

namespace cartffront {

// All lengths are in micrometers; spheres represent excluded volume.
struct Vec3 {
    double x{};
    double y{};
    double z{};
};

struct Sphere {
    Vec3 center;
    double radius;
};

[[nodiscard]] double distance(Vec3 a, Vec3 b);

[[nodiscard]] std::vector<Sphere> make_spheroid(double tissue_radius, double cell_radius);

[[nodiscard]] std::vector<Sphere> make_irregular_spheroid(double tissue_radius, double cell_radius,
                                                          std::size_t count,
                                                          std::uint64_t geometry_seed,
                                                          std::size_t sweeps = 200);

}
