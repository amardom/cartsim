#include "cartffront/spatial_patch.hpp"
#include <algorithm>
#include <cmath>
#include <random>
#include <stdexcept>
namespace cartffront {
SpatialPatch make_spatial_patch(std::uint64_t seed, double speed, double kill,
                                ClearanceLaw clearance, std::span<const double> recognition,
                                std::size_t effector_count) {
    if (!std::isfinite(speed) || speed < 0 || !std::isfinite(kill) || kill < 0)
        throw std::invalid_argument("Invalid patch speed or killing rate");
    if (!recognition.empty() && recognition.size() != 200)
        throw std::invalid_argument("Recognition table must have 200 rows");
    for (double q : recognition)
        if (!std::isfinite(q) || q < 0 || q > 1)
            throw std::invalid_argument("Invalid patch recognition");
    if (effector_count > 1000)
        throw std::invalid_argument("Effector dose exceeds placement resource limit (1000)");
    SpatialPatch patch;
    // Explicit engine-bit mapping keeps sampling reproducible across standard libraries.
    std::seed_seq sequence{0x50415443u, static_cast<std::uint32_t>(seed),
                           static_cast<std::uint32_t>(seed >> 32)};
    std::mt19937_64 rng(sequence);
    auto u = [&]() { return (static_cast<double>(rng() >> 12) + .5) * 0x1p-52; };
    std::vector<Sphere> spheres;
    for (int z = 0; z < 8; ++z)
        for (int y = 0; y < 5; ++y)
            for (int x = 0; x < 5; ++x) {
                Sphere s{{16. * (x - 2) + 1.6 * (u() - .5), 16. * (y - 2) + 1.6 * (u() - .5),
                          16. * (z - 3.5) + 1.6 * (u() - .5)},
                         5.};
                spheres.push_back(s);
                patch.targets.emplace_back(
                    s, clearance, recognition.empty() ? 1. : recognition[patch.targets.size()]);
            }
    std::vector<Vec3> starts;
    for (std::size_t i = 0; i < effector_count; ++i) {
        bool accepted = false;
        Vec3 p;
        for (int attempt = 0; attempt < 100000; ++attempt) {
            p = {90 * (u() - .5), 90 * (u() - .5), 138 * (u() - .5)};
            const bool target_clear =
                std::all_of(spheres.begin(), spheres.end(), [&](const Sphere& s) {
                    return distance(p, s.center) >= s.radius + 3.1;
                });
            const bool effector_clear = std::all_of(starts.begin(), starts.end(),
                                                    [&](Vec3 q) { return distance(p, q) >= 6.1; });
            if (target_clear && effector_clear) {
                accepted = true;
                break;
            }
        }
        if (!accepted)
            throw std::runtime_error("Could not place patch effectors");
        starts.push_back(p);
        patch.effectors.emplace_back(p, speed, 2., seed, 200 + i);
        patch.attacks.emplace_back(kill, seed, 200 + i);
        patch.releases.emplace_back(1., .1, seed, 200 + i);
    }
    return patch;
}
}
