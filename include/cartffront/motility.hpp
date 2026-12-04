#pragma once
#include "cartffront/geometry.hpp"
#include <cstdint>
#include <random>
#include <span>
#include <optional>
#include <vector>

namespace cartffront {
// Speed is in um/min and persistence in minutes; reorientation is Poisson and isotropic.
struct MotionSegment {
    Vec3 start;
    Vec3 end;
    double minutes;
    std::optional<std::size_t> blocking_obstacle;
};
class MotileCell {
  public:
    MotileCell(Vec3 position, double speed, double persistence, std::uint64_t campaign_seed,
               std::uint64_t cell_id);
    void advance(double dt_minutes);
    // Blocked time consumes the run interval while the reorientation clock continues.
    void advance(double dt_minutes, double radius, std::span<const Sphere> obstacles);
    std::vector<MotionSegment> advance_observed(double dt_minutes, double radius,
                                                std::span<const Sphere> obstacles);
    void reorient_after_release() {
        reorient();
    }
    [[nodiscard]] Vec3 position() const {
        return position_;
    }
    [[nodiscard]] Vec3 direction() const {
        return direction_;
    }

  private:
    void advance_impl(double dt_minutes, double radius, std::span<const Sphere> obstacles,
                      std::vector<MotionSegment>* observations);
    double uniform_open();
    void reorient();
    Vec3 position_;
    Vec3 direction_{};
    double speed_;
    double persistence_;
    double remaining_{};
    std::mt19937_64 rng_;
};
}
