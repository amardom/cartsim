#include "cartffront/attack.hpp"
#include "cartffront/contact.hpp"
#include <cmath>
#include <algorithm>
#include <limits>
#include <stdexcept>
#include <vector>

namespace cartffront {
AttackClock::AttackClock(double rate, std::uint64_t seed, std::uint64_t id,
                         std::uint32_t stream_tag)
    : rate_(rate) {
    if (!std::isfinite(rate) || rate < 0)
        throw std::invalid_argument("Require finite attack rate >= 0");
    std::seed_seq sequence{stream_tag, static_cast<std::uint32_t>(seed),
                           static_cast<std::uint32_t>(seed >> 32), static_cast<std::uint32_t>(id),
                           static_cast<std::uint32_t>(id >> 32)};
    rng_.seed(sequence);
    remaining_ = sample_wait();
}
double AttackClock::sample_wait() {
    if (rate_ == 0)
        return std::numeric_limits<double>::infinity();
    const double u = (static_cast<double>(rng_() >> 12) + 0.5) * 0x1p-52;
    return -std::log(u) / rate_;
}
double AttackClock::time_to_event(double recognition) const {
    if (!std::isfinite(recognition) || recognition < 0 || recognition > 1)
        throw std::invalid_argument("Require finite recognition in [0,1]");
    return recognition == 0 ? std::numeric_limits<double>::infinity() : remaining_ / recognition;
}
std::optional<double> AttackClock::expose(double dt, double recognition) {
    (void)time_to_event(recognition);
    if (!std::isfinite(dt) || dt < 0)
        throw std::invalid_argument("Require finite contact duration >= 0");
    if (dt == 0 || recognition == 0)
        return std::nullopt;
    const double exposure = dt * recognition;
    if (remaining_ / recognition <= dt) {
        const double when = remaining_ / recognition;
        remaining_ = sample_wait();
        return when;
    }
    remaining_ -= exposure;
    return std::nullopt;
}
ContactRelease::ContactRelease(double rate, double refractory, std::uint64_t seed, std::uint64_t id)
    : clock_(rate, seed, id, 0x52454c53u), refractory_(refractory), enabled_(rate > 0) {
    if (!std::isfinite(refractory) || refractory <= 0)
        throw std::invalid_argument("Require finite refractory duration > 0");
}
void ContactRelease::elapse_cooldown(double minutes) {
    if (!std::isfinite(minutes) || minutes < 0)
        throw std::invalid_argument("Invalid cooldown interval");
    cooldown_ = std::max(0.0, cooldown_ - minutes);
}
ContactOutcome compete_contact(AttackClock& attack, ContactRelease& release, double minutes,
                               double recognition) {
    if (!std::isfinite(minutes) || minutes < 0)
        throw std::invalid_argument("Invalid contact interval");
    if (release.cooldown() > 0)
        throw std::invalid_argument("Contact during refractory period");
    const double interval = std::min(
        minutes, std::min(attack.time_to_event(recognition), release.clock_.time_to_event()));
    const auto kill = attack.expose(interval, recognition);
    const auto detach = release.clock_.expose(interval);
    if (kill)
        return {ContactEvent::kill, interval}; // Kill wins exact ties.
    if (detach) {
        release.cooldown_ = release.refractory_;
        return {ContactEvent::release, interval};
    }
    return {ContactEvent::none, minutes};
}
void advance_combat_step(std::span<TumorCell> tumor, std::span<MotileCell> cart,
                         std::span<AttackClock> attacks, double radius, double dt,
                         std::span<CellTelemetry> telemetry, double initial_radius,
                         bool debris_blocks, std::span<ContactRelease> releases) {
    if (cart.size() != attacks.size() || !std::isfinite(radius) || radius <= 0 ||
        !std::isfinite(dt) || dt < 0 || (!telemetry.empty() && telemetry.size() != cart.size()) ||
        !std::isfinite(initial_radius) || initial_radius <= 0 ||
        (!releases.empty() && releases.size() != cart.size()))
        throw std::invalid_argument("Invalid combat step arguments");
    std::vector<Sphere> obstacles;
    std::vector<TumorState> obstacle_states;
    for (const auto& cell : tumor) {
        if (!debris_blocks && cell.state() == TumorState::dead)
            continue;
        if (auto sphere = cell.obstacle()) {
            obstacles.push_back(*sphere);
            obstacle_states.push_back(cell.state());
        }
    }
    for (const auto& cell : cart)
        (void)move_until_contact(cell.position(), {}, radius, obstacles);
    if (dt == 0)
        return;
    std::vector<bool> killed(tumor.size(), false);
    for (std::size_t i = 0; i < cart.size(); ++i) {
        auto move = [&](double minutes) {
            if (minutes == 0)
                return;
            if (telemetry.empty()) {
                cart[i].advance(minutes, radius, obstacles);
                return;
            }
            for (const auto& segment : cart[i].advance_observed(minutes, radius, obstacles)) {
                auto& stats = telemetry[i];
                if (segment.blocking_obstacle) {
                    if (obstacle_states[*segment.blocking_obstacle] == TumorState::dead)
                        stats.blocked_dead_minutes += segment.minutes;
                    else
                        stats.blocked_live_minutes += segment.minutes;
                } else if (distance(segment.start, segment.end) > 0)
                    stats.moving_minutes += segment.minutes;
                else
                    stats.idle_minutes += segment.minutes;
                stats.add_path(segment.start, segment.end, segment.minutes, initial_radius);
            }
        };
        auto contact = [&](double minutes) {
            if (telemetry.empty())
                return;
            telemetry[i].live_contact_minutes += minutes;
            telemetry[i].add_path(cart[i].position(), cart[i].position(), minutes, initial_radius);
        };
        double remaining = dt;
        const bool releasable = !releases.empty() && releases[i].enabled();
        while (remaining > 0) {
            if (releasable && releases[i].cooldown() > 0) {
                const double cooling = std::min(remaining, releases[i].cooldown());
                move(cooling);
                releases[i].elapse_cooldown(cooling);
                remaining -= cooling;
                if (remaining == 0)
                    break;
            }
            std::optional<std::size_t> target;
            for (std::size_t j = 0; j < tumor.size(); ++j) {
                if (tumor[j].state() != TumorState::alive || tumor[j].recognition() == 0)
                    continue;
                const auto sphere = *tumor[j].obstacle();
                if (distance(cart[i].position(), sphere.center) <= radius + sphere.radius + 1e-10) {
                    target = j;
                    break;
                }
            }
            if (!target) {
                move(remaining);
                break;
            }
            if (!releasable) {
                contact(remaining);
                if (attacks[i].expose(remaining, tumor[*target].recognition()))
                    killed[*target] = true;
                break;
            }
            const auto outcome =
                compete_contact(attacks[i], releases[i], remaining, tumor[*target].recognition());
            if (outcome.event == ContactEvent::release) {
                contact(outcome.elapsed_minutes);
                if (!telemetry.empty())
                    ++telemetry[i].detachments;
                cart[i].reorient_after_release();
                remaining -= outcome.elapsed_minutes;
            } else {
                contact(remaining);
                if (outcome.event == ContactEvent::kill)
                    killed[*target] = true;
                break;
            }
        }
    }
    for (auto& cell : tumor)
        cell.advance(dt);
    for (std::size_t j = 0; j < tumor.size(); ++j)
        if (killed[j])
            tumor[j].mark_dead();
}
}
