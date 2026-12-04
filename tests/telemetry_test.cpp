#include "cartffront/telemetry.hpp"
#include "cartffront/attack.hpp"
#include <gtest/gtest.h>
#include <cmath>
#include <limits>
#include <stdexcept>
#include <vector>
namespace cf = cartffront;

TEST(PathObservation, StationaryInsideOutsideAndBoundary) {
    const auto inside = cf::observe_path({3, 0, 0}, {3, 0, 0}, 2, 5);
    EXPECT_DOUBLE_EQ(inside.resident_minutes, 2);
    EXPECT_DOUBLE_EQ(inside.depth_time_um_min, 4);
    EXPECT_EQ(inside.entries, 0u);
    EXPECT_EQ(inside.exits, 0u);
    EXPECT_DOUBLE_EQ(cf::observe_path({6, 0, 0}, {6, 0, 0}, 2, 5).resident_minutes, 0);
    EXPECT_DOUBLE_EQ(cf::observe_path({5, 0, 0}, {5, 0, 0}, 2, 5).resident_minutes, 0);
}
TEST(PathObservation, ThroughCenterCountsBothCrossingsAndExactDepthIntegral) {
    const auto x = cf::observe_path({-10, 0, 0}, {10, 0, 0}, 4, 5);
    EXPECT_NEAR(x.resident_minutes, 2, 1e-12);
    EXPECT_NEAR(x.depth_time_um_min, 5, 1e-12);
    EXPECT_EQ(x.entries, 1u);
    EXPECT_EQ(x.exits, 1u);
}
TEST(PathObservation, BoundarySplitsDoNotDoubleCountCrossings) {
    const auto a = cf::observe_path({-10, 0, 0}, {-5, 0, 0}, 1, 5);
    const auto b = cf::observe_path({-5, 0, 0}, {0, 0, 0}, 1, 5);
    const auto c = cf::observe_path({0, 0, 0}, {5, 0, 0}, 1, 5);
    const auto d = cf::observe_path({5, 0, 0}, {10, 0, 0}, 1, 5);
    EXPECT_EQ(a.entries + b.entries + c.entries + d.entries, 1u);
    EXPECT_EQ(a.exits + b.exits + c.exits + d.exits, 1u);
    EXPECT_NEAR(a.depth_time_um_min + b.depth_time_um_min + c.depth_time_um_min +
                    d.depth_time_um_min,
                5, 1e-12);
}
TEST(PathObservation, GrazingHasNoResidenceOrCrossing) {
    const auto x = cf::observe_path({-10, 5, 0}, {10, 5, 0}, 4, 5);
    EXPECT_DOUBLE_EQ(x.resident_minutes, 0);
    EXPECT_DOUBLE_EQ(x.depth_time_um_min, 0);
    EXPECT_EQ(x.entries, 0u);
    EXPECT_EQ(x.exits, 0u);
}
TEST(PathObservation, ObliqueDepthMatchesIndependentQuadratureAndPartition) {
    const cf::Vec3 a{-8, 2, 1}, b{8, 2, 1};
    const auto whole = cf::observe_path(a, b, 4, 5);
    const auto left = cf::observe_path(a, {0, 2, 1}, 2, 5);
    const auto right = cf::observe_path({0, 2, 1}, b, 2, 5);
    EXPECT_NEAR(whole.depth_time_um_min, left.depth_time_um_min + right.depth_time_um_min, 1e-12);
    EXPECT_NEAR(whole.resident_minutes, left.resident_minutes + right.resident_minutes, 1e-12);
    double integral = 0;
    constexpr int n = 20000;
    for (int i = 0; i < n; ++i) {
        const double x = -8 + 16 * (i + .5) / n;
        integral += std::max(0.0, 5 - std::sqrt(x * x + 5)) * 4 / n;
    }
    EXPECT_NEAR(whole.depth_time_um_min, integral, 1e-6);
}
TEST(PathObservation, InvalidObservationIsRejected) {
    EXPECT_THROW(cf::observe_path({}, {1, 0, 0}, 0, 5), std::invalid_argument);
    EXPECT_THROW(cf::observe_path({}, {}, -1, 5), std::invalid_argument);
    EXPECT_THROW(cf::observe_path({}, {}, 1, 0), std::invalid_argument);
    EXPECT_THROW(cf::observe_path({std::numeric_limits<double>::quiet_NaN(), 0, 0}, {}, 1, 5),
                 std::invalid_argument);
}
TEST(MotionTelemetry, SplitsTravelAndBlockedTimeAtCollision) {
    cf::MotileCell cell({}, 6, 1e12, 42, 1);
    const auto u = cell.direction();
    std::vector<cf::Sphere> obstacles{{{10 * u.x, 10 * u.y, 10 * u.z}, 2}};
    const auto segments = cell.advance_observed(2, 1, obstacles);
    double moving = 0, blocked = 0;
    for (const auto& s : segments) {
        if (s.blocking_obstacle) {
            blocked += s.minutes;
            EXPECT_EQ(*s.blocking_obstacle, 0u);
        } else
            moving += s.minutes;
    }
    EXPECT_NEAR(moving, 7.0 / 6, 1e-12);
    EXPECT_NEAR(blocked, 2 - 7.0 / 6, 1e-12);
    EXPECT_NEAR(moving + blocked, 2, 1e-12);
}
TEST(MotionTelemetry, ObservationDoesNotChangeTrajectoryOrRandomStream) {
    cf::MotileCell plain({}, 6, 2, 42, 1), observed = plain;
    const auto u = plain.direction();
    std::vector<cf::Sphere> obstacles{{{10 * u.x, 10 * u.y, 10 * u.z}, 2}};
    for (int i = 0; i < 200; ++i) {
        plain.advance(.1, 1, obstacles);
        (void)observed.advance_observed(.1, 1, obstacles);
        EXPECT_DOUBLE_EQ(cf::distance(plain.position(), observed.position()), 0);
        EXPECT_DOUBLE_EQ(cf::distance(plain.direction(), observed.direction()), 0);
    }
}
TEST(CombatTelemetry, ContactWithLivingTargetIsNotClassifiedAsDebrisBlock) {
    std::vector<cf::TumorCell> tumor{cf::TumorCell({{}, 5}, {2, 4})};
    std::vector<cf::MotileCell> cart{cf::MotileCell({-8, 0, 0}, 0, 2, 42, 1)};
    std::vector<cf::AttackClock> attacks{cf::AttackClock(0, 42, 1)};
    std::vector<cf::CellTelemetry> telemetry(1);
    cf::advance_combat_step(tumor, cart, attacks, 3, 2, telemetry, 10);
    EXPECT_DOUBLE_EQ(telemetry[0].live_contact_minutes, 2);
    EXPECT_DOUBLE_EQ(telemetry[0].blocked_dead_minutes, 0);
    EXPECT_DOUBLE_EQ(telemetry[0].resident_minutes, 2);
    EXPECT_DOUBLE_EQ(telemetry[0].depth_time_um_min, 4);
    EXPECT_DOUBLE_EQ(telemetry[0].accounted_minutes(), 2);
}
TEST(CombatTelemetry, DeadObstacleAccountsOnlyActualBlockedRemainder) {
    cf::MotileCell cell({}, 6, 1e12, 42, 1);
    const auto u = cell.direction();
    std::vector<cf::TumorCell> tumor{cf::TumorCell({{10 * u.x, 10 * u.y, 10 * u.z}, 2}, {100, 0})};
    tumor[0].mark_dead();
    std::vector<cf::MotileCell> cart{cell};
    std::vector<cf::AttackClock> attacks{cf::AttackClock(1, 42, 1)};
    std::vector<cf::CellTelemetry> telemetry(1);
    cf::advance_combat_step(tumor, cart, attacks, 1, 2, telemetry, 50);
    EXPECT_NEAR(telemetry[0].moving_minutes, 7.0 / 6, 1e-12);
    EXPECT_NEAR(telemetry[0].blocked_dead_minutes, 2 - 7.0 / 6, 1e-12);
    EXPECT_DOUBLE_EQ(telemetry[0].live_contact_minutes, 0);
    EXPECT_NEAR(telemetry[0].accounted_minutes(), 2, 1e-12);
}
TEST(CombatTelemetry, RemovedObstacleCannotAccumulateDebrisBlock) {
    std::vector<cf::TumorCell> tumor{cf::TumorCell({{}, 5}, {0, 0})};
    tumor[0].mark_dead();
    std::vector<cf::MotileCell> cart{cf::MotileCell({-8, 0, 0}, 6, 2, 42, 1)};
    std::vector<cf::AttackClock> attacks{cf::AttackClock(1, 42, 1)};
    std::vector<cf::CellTelemetry> stats(1);
    cf::advance_combat_step(tumor, cart, attacks, 3, 1, stats, 50);
    EXPECT_DOUBLE_EQ(stats[0].blocked_dead_minutes, 0);
    EXPECT_NEAR(stats[0].moving_minutes, 1, 1e-12);
}
TEST(CombatTelemetry, StationaryUnengagedCellHasIdleTime) {
    std::vector<cf::TumorCell> tumor;
    std::vector<cf::MotileCell> cart{cf::MotileCell({}, 0, 2, 42, 1)};
    std::vector<cf::AttackClock> attacks{cf::AttackClock(1, 42, 1)};
    std::vector<cf::CellTelemetry> stats(1);
    cf::advance_combat_step(tumor, cart, attacks, 3, 1, stats, 50);
    EXPECT_DOUBLE_EQ(stats[0].idle_minutes, 1);
    EXPECT_DOUBLE_EQ(stats[0].resident_minutes, 1);
}
TEST(CombatTelemetry, InstrumentationPreservesCoupledDynamicsAndTimeBudget) {
    const auto geometry = cf::make_spheroid(15, 5);
    std::vector<cf::TumorCell> a;
    for (auto sphere : geometry)
        a.emplace_back(sphere, cf::ClearanceLaw{.2, .4});
    auto b = a;
    std::vector<cf::MotileCell> ca{cf::MotileCell({-18, 0, 0}, 6, 2, 42, 1)}, cb = ca;
    std::vector<cf::AttackClock> aa{cf::AttackClock(4, 42, 1)}, ab = aa;
    std::vector<cf::CellTelemetry> stats(1);
    for (int i = 0; i < 400; ++i) {
        cf::advance_combat_step(a, ca, aa, 3, .025);
        cf::advance_combat_step(b, cb, ab, 3, .025, stats, 15);
    }
    for (std::size_t i = 0; i < a.size(); ++i) {
        EXPECT_EQ(a[i].state(), b[i].state());
        EXPECT_DOUBLE_EQ(a[i].volume_fraction(), b[i].volume_fraction());
    }
    EXPECT_DOUBLE_EQ(cf::distance(ca[0].position(), cb[0].position()), 0);
    EXPECT_DOUBLE_EQ(cf::distance(ca[0].direction(), cb[0].direction()), 0);
    EXPECT_NEAR(stats[0].accounted_minutes(), 10, 1e-10);
    EXPECT_LE(stats[0].resident_minutes, 10 + 1e-10);
    EXPECT_LE(stats[0].depth_time_um_min, 150 + 1e-10);
}
TEST(CombatTelemetry, RejectsMismatchedTelemetrySize) {
    std::vector<cf::TumorCell> tumor;
    std::vector<cf::MotileCell> cart{cf::MotileCell({}, 0, 2, 42, 1)};
    std::vector<cf::AttackClock> attacks{cf::AttackClock(1, 42, 1)};
    std::vector<cf::CellTelemetry> stats(2);
    EXPECT_THROW(cf::advance_combat_step(tumor, cart, attacks, 3, 1, stats), std::invalid_argument);
}
