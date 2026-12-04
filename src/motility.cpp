#include "cartffront/motility.hpp"
#include "cartffront/contact.hpp"
#include <algorithm>
#include <cmath>
#include <numbers>
#include <stdexcept>

namespace cartffront {
MotileCell::MotileCell(Vec3 position, double speed, double persistence, std::uint64_t seed,
                       std::uint64_t id)
    : position_(position), speed_(speed), persistence_(persistence) {
    if (!std::isfinite(position.x) || !std::isfinite(position.y) || !std::isfinite(position.z) ||
        !std::isfinite(speed) || speed < 0.0 || !std::isfinite(persistence) || persistence <= 0.0) {
        throw std::invalid_argument("Require finite position, speed >= 0 and persistence > 0");
    }
    std::seed_seq sequence{static_cast<std::uint32_t>(seed), static_cast<std::uint32_t>(seed >> 32),
                           static_cast<std::uint32_t>(id), static_cast<std::uint32_t>(id >> 32)};
    rng_.seed(sequence);
    reorient();
}

double MotileCell::uniform_open() {
    return (static_cast<double>(rng_() >> 12) + 0.5) * 0x1p-52;
}

void MotileCell::reorient() {
    const double z = 2.0 * uniform_open() - 1.0;
    const double phi = 2.0 * std::numbers::pi * uniform_open();
    const double radial = std::sqrt(std::max(0.0, 1.0 - z * z));
    direction_ = {radial * std::cos(phi), radial * std::sin(phi), z};
    remaining_ = -persistence_ * std::log(uniform_open());
}

void MotileCell::advance(double dt) {
    advance(dt, 1.0, {});
}

void MotileCell::advance(double dt, double radius, std::span<const Sphere> obstacles) {
    advance_impl(dt, radius, obstacles, nullptr);
}
std::vector<MotionSegment> MotileCell::advance_observed(double dt, double radius,
                                                        std::span<const Sphere> obstacles) {
    std::vector<MotionSegment> observations;
    advance_impl(dt, radius, obstacles, &observations);
    return observations;
}
void MotileCell::advance_impl(double dt, double radius, std::span<const Sphere> obstacles,
                              std::vector<MotionSegment>* observations) {
    if (!std::isfinite(dt) || dt < 0.0) {
        throw std::invalid_argument("Require finite dt >= 0");
    }
    (void)move_until_contact(position_, {}, radius, obstacles);
    if (dt == 0.0)
        return;
    if (speed_ == 0.0) {
        if (observations)
            observations->push_back({position_, position_, dt, {}});
        return;
    }
    while (dt > 0.0) {
        const double segment = std::min(dt, remaining_);
        const double length = speed_ * segment;
        const Vec3 start = position_;
        const auto move = move_until_contact(
            position_, {length * direction_.x, length * direction_.y, length * direction_.z},
            radius, obstacles);
        position_ = move.position;
        if (observations) {
            const double travel =
                move.obstacle_index ? std::clamp(distance(start, position_) / speed_, 0.0, segment)
                                    : segment;
            if (travel > 0)
                observations->push_back({start, position_, travel, {}});
            if (segment > travel)
                observations->push_back(
                    {position_, position_, segment - travel, move.obstacle_index});
        }
        dt -= segment;
        remaining_ -= segment;
        if (remaining_ <= 0.0)
            reorient();
    }
}
}
