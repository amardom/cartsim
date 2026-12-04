#pragma once
#include "cartffront/attack.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <stdexcept>

namespace cartffront {
// One initially contacting pair, stopped at its first outcome; effective hazards are in 1/min.
struct MicrowellRates {
    double target_death_per_min;
    double detach_per_min;
    double effector_death_per_min;
};
enum class MicrowellEvent { target_death, detachment, effector_death, censored };
struct MicrowellOutcome {
    MicrowellEvent event;
    double time_min;
};
inline MicrowellOutcome sample_microwell(MicrowellRates rates, double horizon_min,
                                         std::uint64_t seed) {
    if (!std::isfinite(horizon_min) || horizon_min < 0)
        throw std::invalid_argument("Require finite nonnegative observation horizon");
    AttackClock kill(rates.target_death_per_min, seed, 0);
    AttackClock detach(rates.detach_per_min, seed, 0, 0x52454c53u);
    AttackClock loss(rates.effector_death_per_min, seed, 0, 0x4c4f5353u);
    const std::array<double, 3> waits{kill.time_to_event(), detach.time_to_event(),
                                      loss.time_to_event()};
    const auto first = std::min_element(waits.begin(), waits.end());
    if (*first > horizon_min)
        return {MicrowellEvent::censored, horizon_min};
    return {static_cast<MicrowellEvent>(first - waits.begin()), *first};
}
}
