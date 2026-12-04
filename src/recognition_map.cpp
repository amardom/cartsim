#include "cartffront/recognition_map.hpp"
#include <algorithm>
#include <cmath>
#include <numeric>
#include <random>
#include <stdexcept>

namespace cartffront {
std::vector<double> make_recognition_map(std::span<const Sphere> geometry, std::string_view layout,
                                         std::size_t negative_count, double positive_recognition,
                                         std::uint64_t map_seed) {
    if (layout != "uniform" && layout != "dispersed" && layout != "core" && layout != "shell")
        throw std::invalid_argument("Unknown recognition map");
    if (!std::isfinite(positive_recognition) || positive_recognition < 0 ||
        positive_recognition > 1 || negative_count > geometry.size() ||
        (layout == "uniform" && negative_count != 0) ||
        (layout != "uniform" && positive_recognition == 0))
        throw std::invalid_argument("Invalid recognition coefficient or negative count");
    std::vector<double> radii;
    for (const auto& sphere : geometry) {
        const auto p = sphere.center;
        const double r = std::hypot(p.x, p.y, p.z);
        if (!std::isfinite(r) || !std::isfinite(sphere.radius) || sphere.radius <= 0)
            throw std::invalid_argument("Invalid recognition map geometry");
        radii.push_back(r);
    }
    std::vector<double> recognition(geometry.size(), positive_recognition);
    if (layout == "uniform" || negative_count == 0)
        return recognition;
    std::vector<std::size_t> order(geometry.size());
    std::iota(order.begin(), order.end(), 0);
    if (layout == "dispersed") {
        std::seed_seq sequence{0x4d415053u, static_cast<std::uint32_t>(map_seed),
                               static_cast<std::uint32_t>(map_seed >> 32)};
        std::mt19937_64 rng(sequence);
        std::shuffle(order.begin(), order.end(), rng);
    } else {
        std::sort(order.begin(), order.end(), [&](auto a, auto b) {
            if (radii[a] == radii[b])
                return a < b;
            return layout == "core" ? radii[a] < radii[b] : radii[a] > radii[b];
        });
    }
    for (std::size_t i = 0; i < negative_count; ++i)
        recognition[order[i]] = 0;
    return recognition;
}
}
