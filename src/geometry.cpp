#include "cartffront/geometry.hpp"

#include <cmath>
#include <algorithm>
#include <numeric>
#include <random>
#include <stdexcept>

namespace cartffront {

double distance(Vec3 a, Vec3 b) {
    return std::hypot(a.x - b.x, a.y - b.y, a.z - b.z);
}

std::vector<Sphere> make_spheroid(double tissue_radius, double cell_radius) {
    if (!std::isfinite(tissue_radius) || !std::isfinite(cell_radius) || tissue_radius <= 0.0 ||
        cell_radius <= 0.0 || cell_radius > tissue_radius) {
        throw std::invalid_argument("Require finite radii with 0 < cell_radius <= tissue_radius");
    }
    const double reach = tissue_radius / cell_radius - 1.0;
    constexpr int max_half_width = 100;
    if (!std::isfinite(reach) || reach / 2.0 > max_half_width) {
        throw std::length_error("Initial lattice exceeds supported candidate count");
    }
    const int half_width = static_cast<int>(std::floor(reach / 2.0));
    std::vector<Sphere> cells;
    for (int ix = -half_width; ix <= half_width; ++ix) {
        for (int iy = -half_width; iy <= half_width; ++iy) {
            for (int iz = -half_width; iz <= half_width; ++iz) {
                const Vec3 unit{2.0 * ix, 2.0 * iy, 2.0 * iz};
                if (std::hypot(unit.x, unit.y, unit.z) <= reach) {
                    cells.push_back(
                        {{unit.x * cell_radius, unit.y * cell_radius, unit.z * cell_radius},
                         cell_radius});
                }
            }
        }
    }
    return cells;
}

std::vector<Sphere> make_irregular_spheroid(double tissue_radius, double cell_radius,
                                            std::size_t count, std::uint64_t seed,
                                            std::size_t sweeps) {
    if (!std::isfinite(tissue_radius) || !std::isfinite(cell_radius) || tissue_radius <= 0 ||
        cell_radius <= 0 || cell_radius > tissue_radius)
        throw std::invalid_argument("Require finite radii with 0 < cell_radius <= tissue_radius");
    const double reach = tissue_radius / cell_radius - 1;
    const double spacing = std::sqrt(2.0) * (1 + 1e-8);
    if (!std::isfinite(reach) || reach / spacing > 100 || sweeps > 10000)
        throw std::length_error("Irregular packing request exceeds reference-generator limits");
    if (count == 0)
        return {};
    const int width = static_cast<int>(std::floor(reach / spacing));
    std::vector<Vec3> candidates;
    for (int x = -width; x <= width; ++x)
        for (int y = -width; y <= width; ++y)
            for (int z = -width; z <= width; ++z) {
                if ((x + y + z) % 2 != 0)
                    continue;
                const Vec3 q{spacing * x, spacing * y, spacing * z};
                if (q.x * q.x + q.y * q.y + q.z * q.z <= reach * reach)
                    candidates.push_back(q);
            }
    if (count > candidates.size())
        throw std::length_error("Too many cells for FCC-initialized packing");
    std::seed_seq sequence{0x47454f4du, static_cast<std::uint32_t>(seed),
                           static_cast<std::uint32_t>(seed >> 32)};
    std::mt19937_64 rng(sequence);
    std::shuffle(candidates.begin(), candidates.end(), rng);
    candidates.resize(count);
    auto shift = [&]() { return .9 * ((static_cast<double>(rng() >> 12) + .5) * 0x1p-52 - .5); };
    std::vector<std::size_t> order(count);
    std::iota(order.begin(), order.end(), 0);
    const double minimum_squared = 4.0 * (1 + 1e-10) * (1 + 1e-10);
    for (std::size_t sweep = 0; sweep < sweeps; ++sweep) {
        std::shuffle(order.begin(), order.end(), rng);
        for (auto i : order) {
            const Vec3 old = candidates[i];
            const Vec3 q{old.x + shift(), old.y + shift(), old.z + shift()};
            if (q.x * q.x + q.y * q.y + q.z * q.z > reach * reach)
                continue;
            bool overlap = false;
            for (std::size_t j = 0; j < count; ++j)
                if (j != i) {
                    const auto& b = candidates[j];
                    const double dx = q.x - b.x, dy = q.y - b.y, dz = q.z - b.z;
                    if (dx * dx + dy * dy + dz * dz < minimum_squared) {
                        overlap = true;
                        break;
                    }
                }
            if (!overlap)
                candidates[i] = q;
        }
    }
    std::vector<Sphere> cells;
    cells.reserve(count);
    for (auto q : candidates)
        cells.push_back({{q.x * cell_radius, q.y * cell_radius, q.z * cell_radius}, cell_radius});
    return cells;
}

}
