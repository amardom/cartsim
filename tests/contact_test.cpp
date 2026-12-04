#include "cartffront/contact.hpp"
#include "cartffront/motility.hpp"
#include <gtest/gtest.h>
#include <limits>
#include <stdexcept>
#include <vector>
namespace cf = cartffront;

TEST(Contact, EmptySpacePreservesDisplacement) {
    const auto moved = cf::move_until_contact({1, 2, 3}, {4, 5, 6}, 1, {});
    EXPECT_LT(cf::distance(moved.position, {5, 7, 9}), 1e-12);
    EXPECT_FALSE(moved.obstacle_index);
}
TEST(Contact, LongStepCannotTunnelThroughSphere) {
    const std::vector<cf::Sphere> obs{{{0, 0, 0}, 5}};
    const auto moved = cf::move_until_contact({-20, 0, 0}, {100, 0, 0}, 2, obs);
    ASSERT_TRUE(moved.obstacle_index);
    EXPECT_EQ(*moved.obstacle_index, 0u);
    EXPECT_NEAR(moved.position.x, -7, 1e-12);
    EXPECT_GE(cf::distance(moved.position, {}), 7);
}
TEST(Contact, ChoosesNearestObstacleRegardlessOfListOrder) {
    const std::vector<cf::Sphere> obs{{{10, 0, 0}, 2}, {{0, 0, 0}, 2}};
    const auto moved = cf::move_until_contact({-10, 0, 0}, {40, 0, 0}, 1, obs);
    ASSERT_TRUE(moved.obstacle_index);
    EXPECT_EQ(*moved.obstacle_index, 1u);
    EXPECT_NEAR(moved.position.x, -3, 1e-12);
}
TEST(Contact, StopsAtObliqueEntry) {
    const std::vector<cf::Sphere> obs{{{0, 0, 0}, 2}};
    const auto moved = cf::move_until_contact({-10, 2, 0}, {20, 0, 0}, 1, obs);
    EXPECT_TRUE(moved.obstacle_index);
    EXPECT_NEAR(cf::distance(moved.position, {}), 3, 1e-12);
    EXPECT_NEAR(moved.position.y, 2, 1e-12);
}
TEST(Contact, ExactGrazingDoesNotBlock) {
    const std::vector<cf::Sphere> obs{{{0, 0, 0}, 2}};
    const auto moved = cf::move_until_contact({-10, 3, 0}, {20, 0, 0}, 1, obs);
    EXPECT_FALSE(moved.obstacle_index);
    EXPECT_NEAR(moved.position.x, 10, 1e-12);
}
TEST(Contact, ExistingContactBlocksInwardButAllowsOutwardAndTangent) {
    const std::vector<cf::Sphere> obs{{{0, 0, 0}, 2}};
    const auto inward = cf::move_until_contact({-3, 0, 0}, {1, 0, 0}, 1, obs);
    EXPECT_TRUE(inward.obstacle_index);
    EXPECT_DOUBLE_EQ(inward.position.x, -3);
    EXPECT_FALSE(cf::move_until_contact({-3, 0, 0}, {-1, 0, 0}, 1, obs).obstacle_index);
    EXPECT_FALSE(cf::move_until_contact({-3, 0, 0}, {0, 1, 0}, 1, obs).obstacle_index);
}
TEST(Contact, RejectsOverlapEvenWithoutMotion) {
    const std::vector<cf::Sphere> obs{{{0, 0, 0}, 2}};
    EXPECT_THROW((void)cf::move_until_contact({1, 0, 0}, {}, 1, obs), std::invalid_argument);
}
TEST(Contact, RejectsInvalidGeometry) {
    const double nan = std::numeric_limits<double>::quiet_NaN();
    EXPECT_THROW((void)cf::move_until_contact({}, {}, 0, {}), std::invalid_argument);
    EXPECT_THROW((void)cf::move_until_contact({}, {nan, 0, 0}, 1, {}), std::invalid_argument);
    const std::vector<cf::Sphere> obs{{{10, 0, 0}, -1}};
    EXPECT_THROW((void)cf::move_until_contact({}, {}, 1, obs), std::invalid_argument);
}
TEST(ContactMotility, BlockedRunKeepsItsClockAndIsStepPartitionInvariant) {
    cf::MotileCell coarse({}, 6, 2, 42, 1);
    const auto u = coarse.direction();
    const std::vector<cf::Sphere> obs{{{10 * u.x, 10 * u.y, 10 * u.z}, 2}};
    auto fine = coarse;
    coarse.advance(20, 1, obs);
    for (int i = 0; i < 200; ++i)
        fine.advance(0.1, 1, obs);
    EXPECT_LT(cf::distance(coarse.position(), fine.position()), 1e-9);
    EXPECT_LT(cf::distance(coarse.direction(), fine.direction()), 1e-12);
    EXPECT_GE(cf::distance(coarse.position(), obs[0].center), 3 - 1e-12);
}
TEST(ContactMotility, FirstRunStopsAtSurface) {
    cf::MotileCell cell({}, 6, 1e12, 42, 1);
    const auto u = cell.direction();
    const std::vector<cf::Sphere> obs{{{10 * u.x, 10 * u.y, 10 * u.z}, 2}};
    cell.advance(10, 1, obs);
    EXPECT_NEAR(cf::distance(cell.position(), {}), 7, 1e-12);
    cell.advance(10, 1, obs);
    EXPECT_NEAR(cf::distance(cell.position(), {}), 7, 1e-12);
}
