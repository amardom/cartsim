#include "cartffront/spatial_patch.hpp"
#include <gtest/gtest.h>
#include <limits>
using namespace cartffront;
TEST(SpatialPatch, InitialGeometryHasExactCountsAndNoOverlaps) {
    for (auto seed : {0ull, 7300ull, 0xffffffffffffffffull}) {
        auto p = make_spatial_patch(seed);
        ASSERT_EQ(p.targets.size(), 200);
        ASSERT_EQ(p.effectors.size(), 20);
        for (std::size_t i = 0; i < 200; ++i) {
            const auto a = *p.targets[i].obstacle();
            for (std::size_t j = 0; j < i; ++j) {
                const auto b = *p.targets[j].obstacle();
                EXPECT_GE(distance(a.center, b.center), a.radius + b.radius);
            }
            for (const auto& e : p.effectors)
                EXPECT_GE(distance(a.center, e.position()), a.radius + 3.);
        }
        for (std::size_t i = 0; i < 20; ++i)
            for (std::size_t j = 0; j < i; ++j)
                EXPECT_GE(distance(p.effectors[i].position(), p.effectors[j].position()), 6.);
    }
}
TEST(SpatialPatch, InterventionsPreserveInitialPositionsAndTargets) {
    auto a = make_spatial_patch(7300), b = make_spatial_patch(7300, 1.5, .25);
    for (std::size_t i = 0; i < 20; ++i)
        EXPECT_DOUBLE_EQ(distance(a.effectors[i].position(), b.effectors[i].position()), 0.);
    for (std::size_t i = 0; i < 200; ++i)
        EXPECT_DOUBLE_EQ(distance(a.targets[i].obstacle()->center, b.targets[i].obstacle()->center),
                         0.);
}
TEST(SpatialPatch, ZeroAttackNeverKillsAndPositionsRemainFinite) {
    auto p = make_spatial_patch(7300, 6., 0.);
    std::vector<CellTelemetry> stats(20);
    for (int i = 0; i < 200; ++i)
        advance_combat_step(p.targets, p.effectors, p.attacks, 3., .05, stats, 70., true,
                            p.releases);
    for (const auto& t : p.targets)
        EXPECT_EQ(t.state(), TumorState::alive);
    for (const auto& e : p.effectors) {
        EXPECT_TRUE(std::isfinite(e.position().x));
        EXPECT_TRUE(std::isfinite(e.position().y));
        EXPECT_TRUE(std::isfinite(e.position().z));
    }
    double contact = 0;
    for (const auto& s : stats)
        contact += s.live_contact_minutes;
    EXPECT_GT(contact, 0.);
}
TEST(SpatialPatch, ZeroMotionWithoutInitialContactCannotKill) {
    auto p = make_spatial_patch(7300, 0., 100.);
    for (int i = 0; i < 100; ++i)
        advance_combat_step(p.targets, p.effectors, p.attacks, 3., .05, {}, 70., true, p.releases);
    for (const auto& t : p.targets)
        EXPECT_EQ(t.state(), TumorState::alive);
}
TEST(SpatialPatch, InvalidParametersRejected) {
    EXPECT_THROW(make_spatial_patch(1, -1., 1.), std::invalid_argument);
    EXPECT_THROW(make_spatial_patch(1, 1., std::numeric_limits<double>::quiet_NaN()),
                 std::invalid_argument);
    EXPECT_THROW(make_spatial_patch(1, 1., 1., {-1., 1.}), std::invalid_argument);
}

TEST(SpatialPatch, ClearanceInterventionsPreserveInitialGeometryAndMotionStreams) {
    auto a = make_spatial_patch(7300, 6., 0., {0., 0.}),
         b = make_spatial_patch(7300, 6., 0., {20., 40.});
    for (std::size_t j = 0; j < 200; ++j)
        EXPECT_DOUBLE_EQ(distance(a.targets[j].obstacle()->center, b.targets[j].obstacle()->center),
                         0.);
    for (int i = 0; i < 100; ++i) {
        advance_combat_step(a.targets, a.effectors, a.attacks, 3., .05, {}, 70., true, a.releases);
        advance_combat_step(b.targets, b.effectors, b.attacks, 3., .05, {}, 70., true, b.releases);
        for (std::size_t j = 0; j < 20; ++j)
            EXPECT_DOUBLE_EQ(distance(a.effectors[j].position(), b.effectors[j].position()), 0.);
    }
}
TEST(SpatialPatch, ClearanceChangesOnlyGeometryAfterDeath) {
    auto fast = make_spatial_patch(7300, 6., 1., {0., 0.}), ref = make_spatial_patch(7300),
         slow = make_spatial_patch(7300, 6., 1., {20., 40.});
    fast.targets[0].mark_dead();
    ref.targets[0].mark_dead();
    slow.targets[0].mark_dead();
    EXPECT_FALSE(fast.targets[0].obstacle());
    EXPECT_EQ(ref.targets[0].state(), TumorState::dead);
    EXPECT_EQ(slow.targets[0].state(), TumorState::dead);
    ref.targets[0].advance(4.);
    slow.targets[0].advance(4.);
    EXPECT_NEAR(ref.targets[0].volume_fraction(), .5, 1e-12);
    EXPECT_DOUBLE_EQ(slow.targets[0].volume_fraction(), 1.);
    ref.targets[0].advance(2.);
    EXPECT_FALSE(ref.targets[0].obstacle());
    EXPECT_TRUE(slow.targets[0].obstacle());
}
TEST(SpatialPatch, ClearanceDoesNotChangeFirstKillingTimeOrVictim) {
    auto a = make_spatial_patch(7300, 6., 1., {0., 0.}),
         b = make_spatial_patch(7300, 6., 1., {20., 40.});
    bool killed = false;
    for (int step = 0; step < 2400 && !killed; ++step) {
        advance_combat_step(a.targets, a.effectors, a.attacks, 3., .05, {}, 70., true, a.releases);
        advance_combat_step(b.targets, b.effectors, b.attacks, 3., .05, {}, 70., true, b.releases);
        for (std::size_t j = 0; j < 200; ++j) {
            const bool dead = a.targets[j].state() != TumorState::alive;
            EXPECT_EQ(dead, b.targets[j].state() != TumorState::alive);
            killed |= dead;
        }
        for (std::size_t j = 0; j < 20; ++j)
            EXPECT_DOUBLE_EQ(distance(a.effectors[j].position(), b.effectors[j].position()), 0.);
    }
    EXPECT_TRUE(killed);
}
