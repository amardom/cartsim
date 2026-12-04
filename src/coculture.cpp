#include "cartffront/coculture.hpp"
#include <cmath>
#include <algorithm>
#include <stdexcept>

namespace cartffront {
Coculture::Coculture(CocultureRates rates, std::size_t effectors, std::vector<double> recognition,
                     std::uint64_t seed, std::size_t max_targets, std::size_t max_effectors)
    : rates_(rates), rng_(seed), partners_(effectors, no_partner), budgets_(effectors),
      effector_alive_(effectors, true), max_targets_(max_targets), max_effectors_(max_effectors) {
    if (max_targets == 0 || (rates.division_per_min > 0 && recognition.size() > max_targets))
        throw std::invalid_argument("Invalid target resource cap");
    if (max_effectors == 0 || (rates.effector_division_per_min > 0 && effectors > max_effectors))
        throw std::invalid_argument("Invalid effector resource cap");
    for (std::size_t e = 0; e < effectors; ++e)
        effector_lineages_.push_back({no_partner, e, 0});
    for (double rate :
         {rates.beta_volume_per_min, rates.kill_per_contact_min, rates.detach_per_contact_min,
          rates.division_per_min, rates.effector_loss_per_min, rates.effector_division_per_min})
        if (!std::isfinite(rate) || rate < 0)
            throw std::invalid_argument("Invalid rate");
    if (!std::isfinite(rates.volume) || rates.volume <= 0)
        throw std::invalid_argument("Invalid volume");
    for (double q : recognition) {
        if (!std::isfinite(q) || q < 0 || q > 1)
            throw std::invalid_argument("Invalid recognition");
        targets_.push_back({q, true, no_partner, no_partner, targets_.size(), 0});
    }
    const double bound =
        (rates.beta_volume_per_min / rates.volume) * effectors * targets_.size() +
        (rates.kill_per_contact_min + rates.detach_per_contact_min) * effectors +
        rates.division_per_min * targets_.size() +
        (rates.effector_loss_per_min + rates.effector_division_per_min) * effectors;
    if (!std::isfinite(bound))
        throw std::invalid_argument("Propensity overflow");
}
std::size_t Coculture::add_targets(std::span<const double> recognition) {
    const auto first = targets_.size();
    if (recognition.empty())
        return first;
    for (double q : recognition)
        if (!std::isfinite(q) || q < 0 || q > 1)
            throw std::invalid_argument("Invalid challenge recognition");
    if (first > max_targets_ || recognition.size() > max_targets_ - first)
        throw std::runtime_error("Target resource cap reached by challenge; batch rejected");
    bool free_living_effector = false;
    for (std::size_t e = 0; e < partners_.size(); ++e)
        if (effector_alive_[e] && partners_[e] == no_partner)
            free_living_effector = true;
    const bool changes_hazards =
        rates_.division_per_min > 0 || (rates_.beta_volume_per_min > 0 && free_living_effector);
    const auto size = first + recognition.size();
    const double bound =
        (rates_.beta_volume_per_min / rates_.volume) * partners_.size() * size +
        (rates_.kill_per_contact_min + rates_.detach_per_contact_min) * partners_.size() +
        rates_.division_per_min * size +
        (rates_.effector_loss_per_min + rates_.effector_division_per_min) * partners_.size();
    if (!std::isfinite(bound))
        throw std::overflow_error("Challenge propensity overflow");
    targets_.reserve(size);
    events_.reserve(events_.size() + recognition.size());
    const auto cohort = last_cohort_ + 1;
    for (double q : recognition) {
        const auto id = targets_.size();
        targets_.push_back({q, true, no_partner, no_partner, id, time_, cohort});
        events_.push_back({time_, PairEventType::target_addition, no_partner, id});
    }
    last_cohort_ = cohort;
    // Resample changed hazards by memorylessness; preserve unchanged pending clocks for pathwise coupling.
    if (changes_hazards)
        scheduled_ = false;
    return first;
}
double Coculture::uniform_open() {
    return (static_cast<double>(rng_() >> 12) + .5) * 0x1p-52;
}
void Coculture::schedule() {
    std::vector<std::size_t> free_e, free_t, living, live_effectors;
    double contact_rate = 0;
    for (std::size_t e = 0; e < partners_.size(); ++e) {
        if (!effector_alive_[e])
            continue;
        if (rates_.effector_loss_per_min > 0 || rates_.effector_division_per_min > 0)
            live_effectors.push_back(e);
        if (partners_[e] == no_partner)
            free_e.push_back(e);
        else
            contact_rate += rates_.kill_per_contact_min * targets_[partners_[e]].recognition +
                            rates_.detach_per_contact_min;
    }
    for (std::size_t t = 0; t < targets_.size(); ++t)
        if (targets_[t].alive && targets_[t].effector == no_partner)
            free_t.push_back(t);
    if (rates_.division_per_min > 0)
        for (std::size_t t = 0; t < targets_.size(); ++t)
            if (targets_[t].alive)
                living.push_back(t);
    const double growth = rates_.division_per_min * living.size();
    const double encounter =
        (rates_.beta_volume_per_min / rates_.volume) * free_e.size() * free_t.size();
    const double loss = rates_.effector_loss_per_min * live_effectors.size();
    const double previous_total = encounter + contact_rate + growth + loss;
    const double expansion = rates_.effector_division_per_min * live_effectors.size();
    const double total = previous_total + expansion;
    if (!std::isfinite(total))
        throw std::overflow_error("Total propensity overflow");
    pending_time_ = std::numeric_limits<double>::infinity();
    if (total > 0) {
        pending_time_ = time_ - std::log(uniform_open()) / total;
        if (!(pending_time_ > time_))
            throw std::overflow_error("Event time cannot advance");
        long double choice = static_cast<long double>(uniform_open()) * total;
        if (choice < encounter) {
            // Rejection sampling avoids modulo bias and floating-point index rounding.
            auto pick = [this](std::size_t size) {
                const std::uint64_t n = size, threshold = (-n) % n;
                std::uint64_t draw;
                do {
                    draw = rng_();
                } while (draw < threshold);
                return static_cast<std::size_t>(draw % n);
            };
            pending_ = {pending_time_, PairEventType::encounter, free_e[pick(free_e.size())],
                        free_t[pick(free_t.size())]};
        } else if (expansion > 0 && choice >= previous_total) {
            const std::uint64_t n = live_effectors.size(), threshold = (-n) % n;
            std::uint64_t draw;
            do {
                draw = rng_();
            } while (draw < threshold);
            const auto e = live_effectors[draw % n];
            pending_ = {pending_time_, PairEventType::effector_division, e, partners_[e]};
        } else if (loss > 0 && choice >= encounter + contact_rate + growth) {
            const std::uint64_t n = live_effectors.size(), threshold = (-n) % n;
            std::uint64_t draw;
            do {
                draw = rng_();
            } while (draw < threshold);
            const auto e = live_effectors[draw % n];
            pending_ = {pending_time_, PairEventType::effector_loss, e, partners_[e]};
        } else if (growth > 0 && choice >= encounter + contact_rate) {
            const std::uint64_t n = living.size(), threshold = (-n) % n;
            std::uint64_t draw;
            do {
                draw = rng_();
            } while (draw < threshold);
            pending_ = {pending_time_, PairEventType::division, no_partner, living[draw % n]};
        } else {
            choice -= encounter;
            // Use the last positive channel at floating-point summation boundaries.
            CocultureEvent last{};
            bool chosen = false;
            for (std::size_t e = 0; e < partners_.size() && !chosen; ++e) {
                if (partners_[e] == no_partner)
                    continue;
                const auto t = partners_[e];
                for (auto type : {PairEventType::killing, PairEventType::separation}) {
                    const double rate = type == PairEventType::killing
                                            ? rates_.kill_per_contact_min * targets_[t].recognition
                                            : rates_.detach_per_contact_min;
                    if (rate == 0)
                        continue;
                    last = {pending_time_, type, e, t};
                    if (choice < rate) {
                        pending_ = last;
                        chosen = true;
                        break;
                    }
                    choice -= rate;
                }
            }
            if (!chosen)
                pending_ = last;
        }
    }
    scheduled_ = true;
}
void Coculture::accumulate(double duration) {
    for (std::size_t e = 0; e < partners_.size(); ++e) {
        if (!effector_alive_[e])
            budgets_[e].lost_min += duration;
        else if (partners_[e] == no_partner)
            budgets_[e].free_min += duration;
        else
            budgets_[e].engaged_min += duration;
    }
}
void Coculture::advance_to(double horizon) {
    if (!std::isfinite(horizon) || horizon < time_)
        throw std::invalid_argument("Invalid observation time");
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
        const auto e = pending_.effector, t = pending_.target;
        if (pending_.type == PairEventType::effector_division) {
            if (partners_.size() >= max_effectors_)
                throw std::runtime_error("Effector resource cap reached; simulation incomplete");
            const auto founder = effector_lineages_[e].founder;
            pending_.child = partners_.size();
            partners_.push_back(no_partner);
            effector_alive_.push_back(true);
            budgets_.push_back({});
            effector_lineages_.push_back({e, founder, time_});
        } else if (pending_.type == PairEventType::effector_loss) {
            if (t != no_partner)
                targets_[t].effector = no_partner;
            partners_[e] = no_partner;
            effector_alive_[e] = false;
        } else if (pending_.type == PairEventType::division) {
            if (targets_.size() >= max_targets_)
                throw std::runtime_error("Target resource cap reached; simulation incomplete");
            const auto parent = targets_[t];
            pending_.child = targets_.size();
            targets_.push_back(
                {parent.recognition, true, no_partner, t, parent.founder, time_, parent.cohort});
        } else if (pending_.type == PairEventType::encounter) {
            partners_[e] = t;
            targets_[t].effector = e;
        } else {
            partners_[e] = no_partner;
            targets_[t].effector = no_partner;
            if (pending_.type == PairEventType::killing)
                targets_[t].alive = false;
        }
        events_.push_back(pending_);
        scheduled_ = false;
    }
}
}
