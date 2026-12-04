#include "cartffront/contact.hpp"
#include "cartffront/coculture.hpp"
#include "cartffront/telemetry.hpp"
#include <gtest/gtest.h>
#include <array>
#include <cmath>
#include <vector>
namespace cf = cartffront;
TEST(NumericalRobustness, FiniteExtremeCollisionCannotEndInsideObstacle) {
    const std::vector<cf::Sphere> obstacles{{{0, 0, 0}, 5e307}};
    const auto result = cf::move_until_contact({-1.4e308, 0, 0}, {7e307, 0, 0}, 5e307, obstacles);
    ASSERT_TRUE(result.obstacle_index);
    EXPECT_NEAR(result.position.x / 1e308, -1., 1e-14);
    EXPECT_GE(cf::distance(result.position, {}), 1e308);
}
TEST(NumericalRobustness, CollisionResultScalesAcrossLengthUnits) {
    for (double scale : {1e-6, 1., 1e6, 1e150}) {
        const std::vector<cf::Sphere> obstacles{{{0, 0, 0}, 2 * scale}};
        const auto hit = cf::move_until_contact({-10 * scale, 1.5 * scale, 0}, {20 * scale, 0, 0},
                                                scale, obstacles);
        ASSERT_TRUE(hit.obstacle_index);
        EXPECT_NEAR(hit.position.x / scale, -std::sqrt(9. - 2.25), 1e-12);
        EXPECT_NEAR(hit.position.y / scale, 1.5, 1e-13);
    }
}
TEST(NumericalRobustness, CollisionIsEquivariantUnderRigidCoordinateChanges) {
    auto rotate = [](cf::Vec3 p) { return cf::Vec3{-p.z, p.x, -p.y}; };
    const cf::Vec3 offset{40, -20, 6};
    auto transform = [&](cf::Vec3 p) {
        auto q = rotate(p);
        return cf::Vec3{q.x + offset.x, q.y + offset.y, q.z + offset.z};
    };
    const std::vector<cf::Sphere> obstacles{{{0, 0, 0}, 2}}, rotated{{transform({}), 2}};
    auto a = cf::move_until_contact({-10, 1.5, 0}, {20, 0, 0}, 1, obstacles);
    auto b = cf::move_until_contact(transform({-10, 1.5, 0}), rotate({20, 0, 0}), 1, rotated);
    ASSERT_TRUE(a.obstacle_index);
    ASSERT_TRUE(b.obstacle_index);
    EXPECT_LT(cf::distance(transform(a.position), b.position), 1e-12);
}
TEST(NumericalRobustness, VolumeUnitChangesPreserveFullDynamicEventPath) {
    cf::Coculture a({2., 4., .75, .5, .05, .03}, 3, {0., .5, 1.}, 7300),
        b({16., 32., .75, .5, .05, .03}, 3, {0., .5, 1.}, 7300);
    a.advance_to(16);
    b.advance_to(16);
    ASSERT_EQ(a.events().size(), b.events().size());
    ASSERT_GT(a.events().size(), 0u);
    for (std::size_t i = 0; i < a.events().size(); ++i) {
        const auto& x = a.events()[i];
        const auto& y = b.events()[i];
        EXPECT_DOUBLE_EQ(x.time_min, y.time_min);
        EXPECT_EQ(x.type, y.type);
        EXPECT_EQ(x.target, y.target);
        EXPECT_EQ(x.effector, y.effector);
        EXPECT_EQ(x.child, y.child);
    }
}
TEST(NumericalRobustness, TimeUnitChangesScaleDynamicPathsAndEffectorBudgets) {
    cf::Coculture a({2., 4., .75, .5, .05, .03}, 3, {0., .5, 1.}, 7300),
        b({.25, 4., .09375, .0625, .00625, .00375}, 3, {0., .5, 1.}, 7300);
    a.advance_to(16);
    b.advance_to(128);
    ASSERT_EQ(a.events().size(), b.events().size());
    for (std::size_t i = 0; i < a.events().size(); ++i) {
        const auto& x = a.events()[i];
        const auto& y = b.events()[i];
        EXPECT_NEAR(x.time_min * 8, y.time_min, 1e-11);
        EXPECT_EQ(x.type, y.type);
        EXPECT_EQ(x.target, y.target);
        EXPECT_EQ(x.effector, y.effector);
        EXPECT_EQ(x.child, y.child);
    }
    for (std::size_t i = 0; i < a.budgets().size(); ++i) {
        EXPECT_NEAR(a.budgets()[i].free_min * 8, b.budgets()[i].free_min, 1e-10);
        EXPECT_NEAR(a.budgets()[i].engaged_min * 8, b.budgets()[i].engaged_min, 1e-10);
        EXPECT_NEAR(a.budgets()[i].lost_min * 8, b.budgets()[i].lost_min, 1e-10);
    }
}
TEST(NumericalRobustness, ZeroDurationStationaryObservationCreatesNoExposure) {
    const auto value = cf::observe_path({1, 2, 3}, {1, 2, 3}, 0, 10);
    EXPECT_DOUBLE_EQ(value.resident_minutes, 0.);
    EXPECT_DOUBLE_EQ(value.depth_time_um_min, 0.);
    EXPECT_EQ(value.entries, 0u);
    EXPECT_EQ(value.exits, 0u);
}
