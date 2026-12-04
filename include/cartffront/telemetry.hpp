#pragma once
#include "cartffront/geometry.hpp"
#include <cstdint>

namespace cartffront {
struct PathObservation {
    double resident_minutes{};
    double depth_time_um_min{};
    std::uint64_t entries{};
    std::uint64_t exits{};
};
// Residence uses cell centers; the boundary is outside. Inward starts and outward ends count crossings.
PathObservation observe_path(Vec3 start, Vec3 end, double minutes, double radius);

// Cumulative person-time is summed over cells without cohort normalization.
struct CellTelemetry {
    double live_contact_minutes{};
    double moving_minutes{};
    double blocked_live_minutes{};
    double blocked_dead_minutes{};
    double idle_minutes{};
    double resident_minutes{};
    double depth_time_um_min{};
    std::uint64_t entries{};
    std::uint64_t exits{};
    std::uint64_t detachments{};
    void add_path(Vec3 start, Vec3 end, double minutes, double radius);
    [[nodiscard]] double accounted_minutes() const;
};
}
