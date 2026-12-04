#pragma once
#include <cstdint>
#include <random>
#include <vector>

namespace cartffront {
// Rates are per minute; encounter_per_min = beta/volume for one available pair.
// Recognition is an effective coefficient.
struct PairRates {
    double encounter_per_min;
    double kill_per_contact_min;
    double recognition;
    double detach_per_contact_min;
};
enum class PairState { free, engaged, killed };
enum class PairEventType {
    encounter,
    separation,
    killing,
    division,
    effector_loss,
    effector_division,
    target_addition
};
struct PairEvent {
    double time_min;
    PairEventType type;
};
struct PairBudget {
    double free_min{0}, engaged_min{0}, idle_after_kill_min{0};
};

// Pending events survive observation boundaries to preserve output-cadence invariance.
class CoculturePair {
  public:
    CoculturePair(PairRates rates, std::uint64_t seed, bool initially_engaged = false);
    void advance_to(double time_min);
    PairState state() const {
        return state_;
    }
    double time_min() const {
        return time_;
    }
    const PairBudget& budget() const {
        return budget_;
    }
    const std::vector<PairEvent>& events() const {
        return events_;
    }

  private:
    double uniform_open();
    void schedule();
    void accumulate(double duration);
    PairRates rates_;
    std::mt19937_64 rng_;
    PairState state_;
    double time_{0}, pending_time_{0};
    PairEventType pending_type_{PairEventType::encounter};
    bool scheduled_{false};
    PairBudget budget_;
    std::vector<PairEvent> events_;
};
}
