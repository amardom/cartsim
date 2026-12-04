#pragma once
#include "cartffront/coculture_pair.hpp"
#include <cstddef>
#include <limits>
#include <span>

namespace cartffront {
struct CocultureRates {
    double beta_volume_per_min, volume, kill_per_contact_min, detach_per_contact_min;
    double division_per_min{0};
    double effector_loss_per_min{0};
    double effector_division_per_min{
        0}; // Constant per-effector hazard, independent of antigen activation.
};
inline constexpr std::size_t no_partner = std::numeric_limits<std::size_t>::max();
struct CocultureTarget {
    double recognition;
    bool alive{true};
    std::size_t effector{no_partner};
    std::size_t parent{no_partner}, founder{no_partner};
    double birth_min{0};
    std::size_t cohort{0}; // Initial cohort is zero; external additions create new cohorts.
};
struct CocultureEvent {
    double time_min;
    PairEventType type;
    std::size_t effector, target;
    std::size_t child{no_partner};
};
struct EffectorLineage {
    std::size_t parent{no_partner}, founder{no_partner};
    double birth_min{0};
};
struct EffectorBudget {
    double free_min{0}, engaged_min{0}, lost_min{0};
};

// Exclusive pair occupancy; IDs are stable vector indices.
// Resource caps fail the run rather than acting as biological carrying capacities.
class Coculture {
  public:
    Coculture(CocultureRates rates, std::size_t effectors, std::vector<double> recognition,
              std::uint64_t seed, std::size_t max_targets = 100000,
              std::size_t max_effectors = 100000);
    void advance_to(double time_min);
    std::size_t add_targets(std::span<const double> recognition);
    double time_min() const {
        return time_;
    }
    const std::vector<CocultureTarget>& targets() const {
        return targets_;
    }
    const std::vector<std::size_t>& partners() const {
        return partners_;
    }
    const std::vector<bool>& living_effectors() const {
        return effector_alive_;
    }
    const std::vector<EffectorBudget>& budgets() const {
        return budgets_;
    }
    const std::vector<EffectorLineage>& effector_lineages() const {
        return effector_lineages_;
    }
    const std::vector<CocultureEvent>& events() const {
        return events_;
    }

  private:
    double uniform_open();
    void schedule();
    void accumulate(double duration);
    CocultureRates rates_;
    std::mt19937_64 rng_;
    std::vector<CocultureTarget> targets_;
    std::vector<std::size_t> partners_;
    std::vector<EffectorBudget> budgets_;
    std::vector<bool> effector_alive_;
    std::vector<CocultureEvent> events_;
    std::vector<EffectorLineage> effector_lineages_;
    double time_{0}, pending_time_{0};
    CocultureEvent pending_{};
    bool scheduled_{false};
    std::size_t max_targets_, max_effectors_;
    std::size_t last_cohort_{0};
};
}
