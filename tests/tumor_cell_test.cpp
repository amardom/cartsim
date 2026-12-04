#include "cartffront/tumor_cell.hpp"
#include "cartffront/contact.hpp"
#include <gtest/gtest.h>
#include <cmath>
#include <limits>
#include <stdexcept>
#include <vector>
namespace cf = cartffront;

TEST(TumorCell, LivingCellDoesNotClearWithElapsedTime) {
    cf::TumorCell c({{1, 2, 3}, 5}, {2, 4});
    c.advance(1000);
    EXPECT_EQ(c.state(), cf::TumorState::alive);
    EXPECT_DOUBLE_EQ(c.volume_fraction(), 1);
    ASSERT_TRUE(c.obstacle());
    EXPECT_DOUBLE_EQ(c.obstacle()->radius, 5);
}
TEST(TumorCell, DeathPreservesFullExcludedVolumeDuringHold) {
    cf::TumorCell c({{}, 5}, {2, 4});
    EXPECT_TRUE(c.mark_dead());
    c.advance(2);
    EXPECT_EQ(c.state(), cf::TumorState::dead);
    EXPECT_DOUBLE_EQ(c.volume_fraction(), 1);
    EXPECT_DOUBLE_EQ(c.obstacle()->radius, 5);
}
TEST(TumorCell, VolumeRatherThanRadiusDecreasesLinearly) {
    cf::TumorCell c({{1, 2, 3}, 5}, {2, 4});
    c.mark_dead();
    c.advance(4);
    EXPECT_DOUBLE_EQ(c.volume_fraction(), 0.5);
    const auto s = c.obstacle();
    ASSERT_TRUE(s);
    EXPECT_NEAR(s->radius * s->radius * s->radius / (5 * 5 * 5), 0.5, 1e-14);
    EXPECT_DOUBLE_EQ(cf::distance(s->center, {1, 2, 3}), 0);
}
TEST(TumorCell, RemovedCellHasNoCollisionGeometryAndCannotRevive) {
    cf::TumorCell c({{}, 5}, {2, 4});
    c.mark_dead();
    c.advance(6);
    EXPECT_EQ(c.state(), cf::TumorState::removed);
    EXPECT_FALSE(c.obstacle());
    EXPECT_DOUBLE_EQ(c.volume_fraction(), 0);
    EXPECT_FALSE(c.mark_dead());
    c.advance(100);
    EXPECT_EQ(c.state(), cf::TumorState::removed);
}
TEST(TumorCell, RepeatedDeathDoesNotResetClearance) {
    cf::TumorCell c({{}, 5}, {2, 4});
    c.mark_dead();
    c.advance(4);
    EXPECT_FALSE(c.mark_dead());
    EXPECT_DOUBLE_EQ(c.volume_fraction(), 0.5);
    c.advance(2);
    EXPECT_FALSE(c.obstacle());
}
TEST(TumorCell, ImmediateAndDelayedAbruptRemovalAreSupported) {
    cf::TumorCell immediate({{}, 5}, {0, 0});
    immediate.mark_dead();
    EXPECT_EQ(immediate.state(), cf::TumorState::removed);
    cf::TumorCell delayed({{}, 5}, {2, 0});
    delayed.mark_dead();
    delayed.advance(1);
    EXPECT_DOUBLE_EQ(delayed.volume_fraction(), 1);
    delayed.advance(1);
    EXPECT_FALSE(delayed.obstacle());
    cf::TumorCell no_hold({{}, 5}, {0, 4});
    no_hold.mark_dead();
    no_hold.advance(2);
    EXPECT_DOUBLE_EQ(no_hold.volume_fraction(), 0.5);
}
TEST(TumorCell, ClearanceIsIndependentOfTimePartition) {
    cf::TumorCell coarse({{}, 5}, {2, 4});
    coarse.mark_dead();
    auto fine = coarse;
    coarse.advance(4);
    for (int i = 0; i < 40; ++i)
        fine.advance(0.1);
    EXPECT_EQ(coarse.state(), fine.state());
    EXPECT_NEAR(coarse.volume_fraction(), fine.volume_fraction(), 1e-14);
    EXPECT_NEAR(coarse.obstacle()->radius, fine.obstacle()->radius, 1e-13);
}
TEST(TumorCell, VolumeIsMonotoneAndLargeStepSafelyRemovesCell) {
    cf::TumorCell c({{}, 5}, {2, 4});
    c.mark_dead();
    double previous = 1;
    for (int i = 0; i < 70; ++i) {
        c.advance(0.1);
        EXPECT_LE(c.volume_fraction(), previous);
        EXPECT_GE(c.volume_fraction(), 0);
        previous = c.volume_fraction();
    }
    cf::TumorCell large({{}, 5}, {2, 4});
    large.mark_dead();
    large.advance(std::numeric_limits<double>::max());
    EXPECT_FALSE(large.obstacle());
}
TEST(TumorContact, DeathAloneDoesNotOpenPassageButRemovalDoes) {
    cf::TumorCell c({{}, 5}, {2, 4});
    c.mark_dead();
    std::vector<cf::Sphere> obstacles{*c.obstacle()};
    const auto blocked = cf::move_until_contact({-20, 0, 0}, {40, 0, 0}, 2, obstacles);
    EXPECT_TRUE(blocked.obstacle_index);
    EXPECT_NEAR(blocked.position.x, -7, 1e-12);
    c.advance(6);
    obstacles.clear();
    if (c.obstacle())
        obstacles.push_back(*c.obstacle());
    const auto free = cf::move_until_contact({-20, 0, 0}, {40, 0, 0}, 2, obstacles);
    EXPECT_FALSE(free.obstacle_index);
    EXPECT_NEAR(free.position.x, 20, 1e-12);
}
TEST(TumorCell, RejectsInvalidGeometryDurationsAndTime) {
    const double inf = std::numeric_limits<double>::infinity();
    const double nan = std::numeric_limits<double>::quiet_NaN();
    EXPECT_THROW((cf::TumorCell{{{}, 0}, {2, 4}}), std::invalid_argument);
    EXPECT_THROW((cf::TumorCell{{{nan, 0, 0}, 5}, {2, 4}}), std::invalid_argument);
    for (double bad : {-1.0, inf, nan}) {
        EXPECT_THROW((cf::TumorCell{{{}, 5}, {bad, 4}}), std::invalid_argument);
        EXPECT_THROW((cf::TumorCell{{{}, 5}, {2, bad}}), std::invalid_argument);
    }
    cf::TumorCell c({{}, 5}, {2, 4});
    EXPECT_THROW(c.advance(-1), std::invalid_argument);
    EXPECT_THROW(c.advance(nan), std::invalid_argument);
}

TEST(TumorContact, ShrinkingDeadVolumeMovesTheBlockingSurfaceBeforeRemoval) {
    cf::TumorCell c({{}, 5}, {2, 4});
    c.mark_dead();
    c.advance(4);
    ASSERT_TRUE(c.obstacle());
    std::vector<cf::Sphere> obs{*c.obstacle()};
    const auto result = cf::move_until_contact({-20, 0, 0}, {40, 0, 0}, 2, obs);
    EXPECT_TRUE(result.obstacle_index);
    EXPECT_GT(result.position.x, -7);
    EXPECT_NEAR(result.position.x, -(2 + 5 * std::cbrt(.5)), 1e-12);
}
