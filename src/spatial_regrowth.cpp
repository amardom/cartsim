#include "cartffront/spatial_regrowth.hpp"
#include <algorithm>
#include <cmath>
#include <numbers>
#include <stdexcept>
namespace cartffront {
double SpatialRegrowth::uniform(std::mt19937_64& r) {
    return (static_cast<double>(r() >> 12) + .5) * 0x1p-52;
}
std::mt19937_64 SpatialRegrowth::stream(std::size_t id, std::uint32_t tag) const {
    std::seed_seq seq{tag, static_cast<std::uint32_t>(seed_),
                      static_cast<std::uint32_t>(seed_ >> 32), static_cast<std::uint32_t>(id),
                      static_cast<std::uint32_t>(id >> 32)};
    return std::mt19937_64(seq);
}
SpatialRegrowth::SpatialRegrowth(SpatialPatch patch, ClearanceLaw clearance,
                                 SpatialGrowthRates rates, std::uint64_t seed)
    : patch_(std::move(patch)), clearance_(clearance), rates_(rates), seed_(seed) {
    if (!std::isfinite(rates.division_per_min) || rates.division_per_min < 0 ||
        !std::isfinite(rates.loss_per_min) || rates.loss_per_min < 0 ||
        rates.max_targets < patch_.targets.size() || rates.placement_trials == 0 ||
        rates.placement_trials > 4096 || patch_.effectors.size() != patch_.attacks.size() ||
        patch_.effectors.size() != patch_.releases.size())
        throw std::invalid_argument("Invalid spatial growth settings");
    (void)TumorCell({{0, 0, 0}, 5}, clearance);
    for (std::size_t j = 0; j < patch_.targets.size(); ++j) {
        const auto s = patch_.targets[j].obstacle();
        if (patch_.targets[j].state() != TumorState::alive || !s)
            throw std::invalid_argument("Initial targets must be living");
        lineage_.push_back({std::numeric_limits<std::size_t>::max(), j, 0, *s});
        birth_rng_.push_back(stream(j, 0x42495254u));
        for (std::size_t k = 0; k < j; ++k) {
            const auto b = lineage_[k].initial;
            if (distance(s->center, b.center) < s->radius + b.radius - 1e-10)
                throw std::invalid_argument("Initial target overlap");
        }
        for (const auto& e : patch_.effectors)
            if (distance(s->center, e.position()) < s->radius + 3. - 1e-10)
                throw std::invalid_argument("Initial effector overlap");
    }
    for (std::size_t j = 0; j < patch_.effectors.size(); ++j) {
        auto rng = stream(j, 0x4c4f5353u);
        living_.push_back(true);
        loss_at_.push_back(rates.loss_per_min == 0 ? std::numeric_limits<double>::infinity()
                                                   : -std::log(uniform(rng)) / rates.loss_per_min);
    }
}
void SpatialRegrowth::combat(double dt, double end) {
    std::vector<std::size_t> ids;
    std::vector<MotileCell> carts;
    std::vector<AttackClock> attacks;
    std::vector<ContactRelease> releases;
    for (std::size_t j = 0; j < living_.size(); ++j)
        if (living_[j]) {
            ids.push_back(j);
            carts.push_back(patch_.effectors[j]);
            attacks.push_back(patch_.attacks[j]);
            releases.push_back(patch_.releases[j]);
        }
    std::vector<bool> alive;
    for (const auto& t : patch_.targets)
        alive.push_back(t.state() == TumorState::alive);
    advance_combat_step(patch_.targets, carts, attacks, 3., dt, {}, 70., true, releases);
    for (std::size_t k = 0; k < ids.size(); ++k) {
        patch_.effectors[ids[k]] = carts[k];
        patch_.attacks[ids[k]] = attacks[k];
        patch_.releases[ids[k]] = releases[k];
    }
    for (std::size_t j = 0; j < alive.size(); ++j)
        if (alive[j] && patch_.targets[j].state() != TumorState::alive)
            events_.push_back({end, "death", j, j});
}
void SpatialRegrowth::advance(double dt) {
    if (!std::isfinite(dt) || dt < 0 || dt > .1 || !std::isfinite(time_ + dt))
        throw std::invalid_argument("Require spatial dt in [0,0.1] min");
    if (dt == 0)
        return;
    const double end = time_ + dt;
    if (end == time_)
        throw std::invalid_argument("Time increment too small");
    const std::size_t n = patch_.targets.size();
    std::vector<bool> eligible;
    for (const auto& t : patch_.targets)
        eligible.push_back(t.state() == TumorState::alive);
    bool split = false;
    for (std::size_t j = 0; j < living_.size(); ++j)
        if (living_[j] && loss_at_[j] <= end)
            split = true;
    if (!split) {
        combat(dt, end);
        time_ = end;
    }
    while (time_ < end) {
        double next = end;
        for (std::size_t j = 0; j < living_.size(); ++j)
            if (living_[j])
                next = std::min(next, loss_at_[j]);
        if (next > time_)
            combat(next - time_, next);
        time_ = next;
        for (std::size_t j = 0; j < living_.size(); ++j)
            if (living_[j] && loss_at_[j] <= time_) {
                living_[j] = false;
                events_.push_back({time_, "effector_loss", j, j});
            }
    }
    if (rates_.division_per_min == 0)
        return;
    const double probability = -std::expm1(-rates_.division_per_min * dt);
    for (std::size_t parent = 0; parent < n; ++parent) {
        if (!eligible[parent] || patch_.targets[parent].state() != TumorState::alive ||
            uniform(birth_rng_[parent]) >= probability)
            continue;
        ++attempts_;
        const Sphere mother = *patch_.targets[parent].obstacle();
        bool placed = false;
        Sphere daughter = mother;
        for (std::size_t k = 0; k < rates_.placement_trials; ++k) {
            const double z = 2 * uniform(birth_rng_[parent]) - 1,
                         phi = 2 * std::numbers::pi * uniform(birth_rng_[parent]);
            const double r = std::sqrt(std::max(0., 1 - z * z)), spacing = 2 * mother.radius + 1e-7;
            daughter.center = {mother.center.x + spacing * r * std::cos(phi),
                               mother.center.y + spacing * r * std::sin(phi),
                               mother.center.z + spacing * z};
            bool clear = std::isfinite(daughter.center.x) && std::isfinite(daughter.center.y) &&
                         std::isfinite(daughter.center.z);
            for (const auto& target : patch_.targets)
                if (auto s = target.obstacle())
                    if (distance(daughter.center, s->center) < daughter.radius + s->radius + 1e-8) {
                        clear = false;
                        break;
                    }
            if (clear)
                for (std::size_t j = 0; j < living_.size(); ++j)
                    if (living_[j] && distance(daughter.center, patch_.effectors[j].position()) <
                                          daughter.radius + 3. + 1e-8) {
                        clear = false;
                        break;
                    }
            if (clear) {
                placed = true;
                break;
            }
        }
        if (!placed) {
            ++blocked_;
            events_.push_back({time_, "birth_blocked", parent, parent});
            continue;
        }
        if (patch_.targets.size() >= rates_.max_targets)
            throw std::length_error("Spatial target resource cap exceeded");
        const std::size_t id = patch_.targets.size();
        const double recognition = patch_.targets[parent].recognition();
        const auto founder = lineage_[parent].founder;
        patch_.targets.emplace_back(daughter, clearance_, recognition);
        lineage_.push_back({parent, founder, time_, daughter});
        birth_rng_.push_back(stream(id, 0x42495254u));
        events_.push_back({time_, "birth", id, parent});
    }
}
}
