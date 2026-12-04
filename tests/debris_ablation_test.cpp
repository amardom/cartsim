#include "cartffront/attack.hpp"
#include <gtest/gtest.h>
#include <vector>
#include <stdexcept>
namespace cf = cartffront;

TEST(DebrisAblation, DisablesOnlyDeadExclusionWhilePreservingVolumeLaw) {
    cf::MotileCell moving({}, 6, 1e12, 42, 1);
    const auto u = moving.direction();
    const cf::Sphere sphere{{10 * u.x, 10 * u.y, 10 * u.z}, 2};
    std::vector<cf::TumorCell> solid{cf::TumorCell(sphere, {2, 4})};
    solid[0].mark_dead();
    auto ghost = solid;
    std::vector<cf::MotileCell> a{moving}, b = a;
    std::vector<cf::AttackClock> aa{cf::AttackClock(1, 42, 1)}, ab = aa;
    std::vector<cf::CellTelemetry> sa(1), sb(1);
    cf::advance_combat_step(solid, a, aa, 1, 4, sa, 50, true);
    cf::advance_combat_step(ghost, b, ab, 1, 4, sb, 50, false);
    EXPECT_NEAR(cf::distance(a[0].position(), {}), 7, 1e-12);
    EXPECT_NEAR(cf::distance(b[0].position(), {}), 24, 1e-12);
    EXPECT_GT(sa[0].blocked_dead_minutes, 0);
    EXPECT_DOUBLE_EQ(sb[0].blocked_dead_minutes, 0);
    EXPECT_EQ(solid[0].state(), cf::TumorState::dead);
    EXPECT_EQ(ghost[0].state(), cf::TumorState::dead);
    EXPECT_DOUBLE_EQ(solid[0].volume_fraction(), .5);
    EXPECT_DOUBLE_EQ(ghost[0].volume_fraction(), .5);
    EXPECT_DOUBLE_EQ(solid[0].obstacle()->radius, ghost[0].obstacle()->radius);
}
TEST(DebrisAblation, LivingCellsStillBlockMotion) {
    cf::MotileCell moving({}, 6, 1e12, 42, 1);
    const auto u = moving.direction();
    std::vector<cf::TumorCell> tumor{cf::TumorCell({{10 * u.x, 10 * u.y, 10 * u.z}, 2}, {2, 4})};
    std::vector<cf::MotileCell> cart{moving};
    std::vector<cf::AttackClock> attacks{cf::AttackClock(0, 42, 1)};
    std::vector<cf::CellTelemetry> stats(1);
    cf::advance_combat_step(tumor, cart, attacks, 1, 4, stats, 50, false);
    EXPECT_NEAR(cf::distance(cart[0].position(), {}), 7, 1e-12);
    EXPECT_GT(stats[0].blocked_live_minutes, 0);
    EXPECT_EQ(tumor[0].state(), cf::TumorState::alive);
}
TEST(DebrisAblation, OverlapWithDeadIsAllowedButLivingOverlapRejected) {
    std::vector<cf::TumorCell> tumor{cf::TumorCell({{}, 5}, {2, 4})};
    std::vector<cf::MotileCell> cart{cf::MotileCell({}, 0, 2, 42, 1)};
    std::vector<cf::AttackClock> attacks{cf::AttackClock(1, 42, 1)};
    EXPECT_THROW(cf::advance_combat_step(tumor, cart, attacks, 1, 1, {}, 50, false),
                 std::invalid_argument);
    tumor[0].mark_dead();
    EXPECT_NO_THROW(cf::advance_combat_step(tumor, cart, attacks, 1, 1, {}, 50, false));
    EXPECT_GT(tumor[0].volume_fraction(), 0);
}
TEST(DebrisAblation, FirstAttackIsUnchangedBeforeMechanicalHistoriesDiverge) {
    std::vector<cf::TumorCell> solid{cf::TumorCell({{}, 5}, {2, 4})}, ghost = solid;
    std::vector<cf::MotileCell> a{cf::MotileCell({-8, 0, 0}, 0, 2, 42, 1)}, b = a;
    std::vector<cf::AttackClock> aa{cf::AttackClock(1, 42, 1)}, ab = aa;
    bool died = false;
    for (int i = 0; i < 1000; ++i) {
        cf::advance_combat_step(solid, a, aa, 3, .05, {}, 50, true);
        cf::advance_combat_step(ghost, b, ab, 3, .05, {}, 50, false);
        EXPECT_EQ(solid[0].state(), ghost[0].state());
        if (solid[0].state() == cf::TumorState::dead) {
            died = true;
            break;
        }
    }
    EXPECT_TRUE(died);
}
TEST(DebrisAblation, PassThroughDelayedAndImmediateHaveIdenticalLivingDynamics) {
    const auto geometry = cf::make_spheroid(15, 5);
    std::vector<cf::TumorCell> immediate, ghost;
    for (auto sphere : geometry) {
        immediate.emplace_back(sphere, cf::ClearanceLaw{0, 0});
        ghost.emplace_back(sphere, cf::ClearanceLaw{2, 4});
    }
    std::vector<cf::MotileCell> a{cf::MotileCell({-18, 0, 0}, 6, 2, 42, 1)}, b = a;
    std::vector<cf::AttackClock> aa{cf::AttackClock(4, 42, 1)}, ab = aa;
    std::vector<cf::CellTelemetry> sa(1), sb(1);
    bool retained = false;
    for (int step = 0; step < 800; ++step) {
        cf::advance_combat_step(immediate, a, aa, 3, .025, sa, 15, true);
        cf::advance_combat_step(ghost, b, ab, 3, .025, sb, 15, false);
        EXPECT_DOUBLE_EQ(cf::distance(a[0].position(), b[0].position()), 0);
        EXPECT_DOUBLE_EQ(cf::distance(a[0].direction(), b[0].direction()), 0);
        for (std::size_t i = 0; i < ghost.size(); ++i) {
            EXPECT_EQ(immediate[i].state() == cf::TumorState::alive,
                      ghost[i].state() == cf::TumorState::alive);
            if (ghost[i].state() == cf::TumorState::dead)
                retained = true;
        }
    }
    EXPECT_TRUE(retained);
    EXPECT_DOUBLE_EQ(sa[0].live_contact_minutes, sb[0].live_contact_minutes);
    EXPECT_DOUBLE_EQ(sa[0].resident_minutes, sb[0].resident_minutes);
    EXPECT_DOUBLE_EQ(sa[0].depth_time_um_min, sb[0].depth_time_um_min);
    EXPECT_DOUBLE_EQ(sb[0].blocked_dead_minutes, 0);
}
TEST(DebrisAblation, DefaultPreservesExplicitSolidBehavior) {
    std::vector<cf::TumorCell> a{cf::TumorCell({{}, 5}, {100, 0})};
    a[0].mark_dead();
    auto b = a;
    std::vector<cf::MotileCell> ca{cf::MotileCell({-8, 0, 0}, 6, 2, 42, 1)}, cb = ca;
    std::vector<cf::AttackClock> aa{cf::AttackClock(1, 42, 1)}, ab = aa;
    for (int i = 0; i < 100; ++i) {
        cf::advance_combat_step(a, ca, aa, 3, .1);
        cf::advance_combat_step(b, cb, ab, 3, .1, {}, 50, true);
    }
    EXPECT_DOUBLE_EQ(cf::distance(ca[0].position(), cb[0].position()), 0);
    EXPECT_DOUBLE_EQ(a[0].volume_fraction(), b[0].volume_fraction());
}
