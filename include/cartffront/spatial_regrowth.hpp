#pragma once
#include "cartffront/spatial_patch.hpp"
#include <limits>
#include <random>
#include <string>
namespace cartffront {
struct SpatialGrowthRates {
    double division_per_min{0};
    double loss_per_min{0};
    std::size_t max_targets{10000};
    std::size_t placement_trials{32};
};
struct SpatialLineage {
    std::size_t parent{std::numeric_limits<std::size_t>::max()};
    std::size_t founder{};
    double birth_min{};
    Sphere initial;
};
struct SpatialGrowthEvent {
    double time_min;
    std::string kind;
    std::size_t id;
    std::size_t parent;
};
// Split order: combat/clearance, scheduled effector loss, then births.
// Each surviving step-start target gets one Bernoulli attempt with p=1-exp(-g*dt).
// Full-size daughters are placed tangent to stationary parents; blocked placement inhibits birth.
class SpatialRegrowth {
  public:
    SpatialRegrowth(SpatialPatch patch, ClearanceLaw clearance, SpatialGrowthRates rates,
                    std::uint64_t seed);
    void advance(double dt);
    [[nodiscard]] const SpatialPatch& patch() const {
        return patch_;
    }
    [[nodiscard]] const std::vector<SpatialLineage>& lineages() const {
        return lineage_;
    }
    [[nodiscard]] const std::vector<bool>& living_effectors() const {
        return living_;
    }
    [[nodiscard]] const std::vector<SpatialGrowthEvent>& events() const {
        return events_;
    }
    [[nodiscard]] double time() const {
        return time_;
    }
    [[nodiscard]] std::size_t blocked_births() const {
        return blocked_;
    }
    [[nodiscard]] std::size_t birth_attempts() const {
        return attempts_;
    }

  private:
    void combat(double dt, double end);
    static double uniform(std::mt19937_64& rng);
    std::mt19937_64 stream(std::size_t id, std::uint32_t tag) const;
    SpatialPatch patch_;
    ClearanceLaw clearance_;
    SpatialGrowthRates rates_;
    std::uint64_t seed_;
    double time_{};
    std::size_t attempts_{}, blocked_{};
    std::vector<SpatialLineage> lineage_;
    std::vector<std::mt19937_64> birth_rng_;
    std::vector<bool> living_;
    std::vector<double> loss_at_;
    std::vector<SpatialGrowthEvent> events_;
};
}
