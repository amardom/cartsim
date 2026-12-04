#include "cartffront/contact.hpp"
#include <algorithm>
#include <cmath>
#include <limits>
#include <stdexcept>

namespace cartffront {
namespace {
bool finite(Vec3 v) {
    return std::isfinite(v.x) && std::isfinite(v.y) && std::isfinite(v.z);
}
}
ContactMove move_until_contact(Vec3 start, Vec3 delta, double radius,
                               std::span<const Sphere> obstacles) {
    if (!finite(start) || !finite(delta) || !std::isfinite(radius) || radius <= 0)
        throw std::invalid_argument("Invalid moving sphere or displacement");
    const double length = distance(delta, {});
    if (!std::isfinite(length) ||
        !finite({start.x + delta.x, start.y + delta.y, start.z + delta.z}))
        throw std::invalid_argument("Displacement exceeds representable range");
    const Vec3 u = length > 0 ? Vec3{delta.x / length, delta.y / length, delta.z / length} : Vec3{};
    double travel = length;
    std::optional<std::size_t> hit;
    for (std::size_t i = 0; i < obstacles.size(); ++i) {
        const auto& obstacle = obstacles[i];
        const double r = radius + obstacle.radius;
        if (!finite(obstacle.center) || !std::isfinite(obstacle.radius) || obstacle.radius <= 0 ||
            !std::isfinite(r))
            throw std::invalid_argument("Invalid obstacle");
        const Vec3 q{start.x - obstacle.center.x, start.y - obstacle.center.y,
                     start.z - obstacle.center.z};
        const double d = distance(q, {});
        if (!std::isfinite(d))
            throw std::invalid_argument("Geometry exceeds representable range");
        const double tolerance = 64 * std::numeric_limits<double>::epsilon() * std::max(d, r);
        if (d < r - tolerance)
            throw std::invalid_argument("Moving sphere initially overlaps obstacle");
        if (length == 0)
            continue;
        const double b = q.x * u.x + q.y * u.y + q.z * u.z;
        if (b >= 0)
            continue;
        // Normalization prevents overflow; the rationalized root avoids cancellation near contact.
        const double scale = std::max(d, r);
        const double bn = b / scale;
        // Avoid overflow in d+r while preserving ordinary-range arithmetic.
        const double normalized_sum =
            d > std::numeric_limits<double>::max() - r ? d / scale + r / scale : (d + r) / scale;
        const double c = std::max(0.0, ((d - r) / scale) * normalized_sum);
        const double disc = bn * bn - c;
        if (disc <= 0)
            continue;
        const double entry = scale * c / (-bn + std::sqrt(disc));
        if (entry <= travel) {
            if (!hit || entry < travel) {
                travel = entry;
                hit = i;
            }
        }
    }
    // Round toward the start to avoid stepping inside by one ulp.
    if (hit && travel > 0)
        travel = std::nextafter(travel, 0.0);
    return {{start.x + u.x * travel, start.y + u.y * travel, start.z + u.z * travel}, hit};
}
}
