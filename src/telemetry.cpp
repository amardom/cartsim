#include "cartffront/telemetry.hpp"
#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace cartffront {
PathObservation observe_path(Vec3 start, Vec3 end, double minutes, double radius) {
    if (!std::isfinite(start.x) || !std::isfinite(start.y) || !std::isfinite(start.z) ||
        !std::isfinite(end.x) || !std::isfinite(end.y) || !std::isfinite(end.z) ||
        !std::isfinite(minutes) || minutes < 0 || !std::isfinite(radius) || radius <= 0)
        throw std::invalid_argument("Invalid path observation");
    const double length = distance(start, end);
    if (!std::isfinite(length))
        throw std::invalid_argument("Unrepresentable path length");
    if (minutes == 0) {
        if (length != 0)
            throw std::invalid_argument("Displacement with zero duration");
        return {};
    }
    const double r = distance(start, {});
    if (length == 0) {
        return {r < radius ? minutes : 0, minutes * std::max(0.0, radius - r), 0, 0};
    }
    const Vec3 u{(end.x - start.x) / length, (end.y - start.y) / length,
                 (end.z - start.z) / length};
    const double along = start.x * u.x + start.y * u.y + start.z * u.z;
    // The cross-product form avoids cancellation for near-radial paths.
    const Vec3 cross{start.y * u.z - start.z * u.y, start.z * u.x - start.x * u.z,
                     start.x * u.y - start.y * u.x};
    const double height = distance(cross, {});
    if (height >= radius)
        return {};
    const double half = std::sqrt((radius - height) * (radius + height));
    const double entry = -along - half, exit = -along + half;
    const double lo = std::max(0.0, entry), hi = std::min(length, exit);
    if (hi <= lo)
        return {};
    auto primitive = [height](double x) {
        if (height == 0)
            return .5 * x * std::abs(x);
        return .5 * (x * std::hypot(x, height) + height * height * std::asinh(x / height));
    };
    const double depth_integral =
        radius * (hi - lo) - (primitive(along + hi) - primitive(along + lo));
    return {minutes * (hi - lo) / length, std::max(0.0, minutes * depth_integral / length),
            static_cast<std::uint64_t>(entry >= 0 && entry < length),
            static_cast<std::uint64_t>(exit > 0 && exit <= length)};
}
void CellTelemetry::add_path(Vec3 a, Vec3 b, double minutes, double radius) {
    const auto path = observe_path(a, b, minutes, radius);
    resident_minutes += path.resident_minutes;
    depth_time_um_min += path.depth_time_um_min;
    entries += path.entries;
    exits += path.exits;
}
double CellTelemetry::accounted_minutes() const {
    return live_contact_minutes + moving_minutes + blocked_live_minutes + blocked_dead_minutes +
           idle_minutes;
}
}
