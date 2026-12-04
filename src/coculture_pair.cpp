#include "cartffront/coculture_pair.hpp"
#include <cmath>
#include <limits>
#include <stdexcept>

namespace cartffront {
CoculturePair::CoculturePair(PairRates rates, std::uint64_t seed, bool engaged)
    : rates_(rates), rng_(seed), state_(engaged ? PairState::engaged : PairState::free) {
    for (double rate :
         {rates.encounter_per_min, rates.kill_per_contact_min, rates.detach_per_contact_min})
        if (!std::isfinite(rate) || rate < 0)
            throw std::invalid_argument("Rates must be finite and nonnegative");
    if (!std::isfinite(rates.recognition) || rates.recognition < 0 || rates.recognition > 1)
        throw std::invalid_argument("Recognition must be in [0,1]");
    if (!std::isfinite(rates.kill_per_contact_min * rates.recognition +
                       rates.detach_per_contact_min))
        throw std::invalid_argument("Combined event rate overflow");
}
double CoculturePair::uniform_open() {
    return (static_cast<double>(rng_() >> 12) + .5) * 0x1p-52;
}
void CoculturePair::schedule() {
    const double kill = rates_.kill_per_contact_min * rates_.recognition;
    const double rate = state_ == PairState::free      ? rates_.encounter_per_min
                        : state_ == PairState::engaged ? kill + rates_.detach_per_contact_min
                                                       : 0;
    pending_time_ = std::numeric_limits<double>::infinity();
    if (rate > 0) {
        const double wait = -std::log(uniform_open()) / rate;
        pending_time_ = time_ + wait;
        if (!(pending_time_ > time_))
            throw std::overflow_error("Event time cannot advance at this precision");
        if (state_ == PairState::free)
            pending_type_ = PairEventType::encounter;
        else
            pending_type_ =
                uniform_open() < kill / rate ? PairEventType::killing : PairEventType::separation;
    }
    scheduled_ = true;
}
void CoculturePair::accumulate(double duration) {
    if (state_ == PairState::free)
        budget_.free_min += duration;
    else if (state_ == PairState::engaged)
        budget_.engaged_min += duration;
    else
        budget_.idle_after_kill_min += duration;
}
void CoculturePair::advance_to(double horizon) {
    if (!std::isfinite(horizon) || horizon < time_)
        throw std::invalid_argument("Observation time must be finite and nondecreasing");
    while (time_ < horizon) {
        if (!scheduled_)
            schedule();
        if (pending_time_ > horizon) {
            accumulate(horizon - time_);
            time_ = horizon;
            break;
        }
        accumulate(pending_time_ - time_);
        time_ = pending_time_;
        events_.push_back({time_, pending_type_});
        state_ = pending_type_ == PairEventType::encounter ? PairState::engaged
                 : pending_type_ == PairEventType::killing ? PairState::killed
                                                           : PairState::free;
        scheduled_ = false;
    }
}
}
