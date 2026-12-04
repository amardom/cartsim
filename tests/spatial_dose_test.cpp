#include "cartffront/spatial_regrowth.hpp"
#include <gtest/gtest.h>
#include <map>
using namespace cartffront;
TEST(SpatialDose, DefaultMatchesExplicitTwenty) {
    auto a = make_spatial_patch(7300), b = make_spatial_patch(7300, 6, 1, {2, 4}, {}, 20);
    ASSERT_EQ(a.effectors.size(), b.effectors.size());
    for (std::size_t j = 0; j < a.effectors.size(); ++j) {
        EXPECT_DOUBLE_EQ(distance(a.effectors[j].position(), b.effectors[j].position()), 0);
        EXPECT_DOUBLE_EQ(distance(a.effectors[j].direction(), b.effectors[j].direction()), 0);
        EXPECT_DOUBLE_EQ(a.attacks[j].time_to_event(), b.attacks[j].time_to_event());
    }
}
TEST(SpatialDose, IncreasingDosePreservesTargetsAndEffectorPrefix) {
    auto low = make_spatial_patch(7400, 6, 1, {2, 4}, {}, 20);
    auto medium = make_spatial_patch(7400, 6, 1, {2, 4}, {}, 80);
    auto high = make_spatial_patch(7400, 6, 1, {2, 4}, {}, 400);
    for (std::size_t j = 0; j < 200; ++j) {
        EXPECT_DOUBLE_EQ(
            distance(low.targets[j].obstacle()->center, high.targets[j].obstacle()->center), 0);
        EXPECT_DOUBLE_EQ(
            distance(medium.targets[j].obstacle()->center, high.targets[j].obstacle()->center), 0);
    }
    for (std::size_t j = 0; j < 80; ++j) {
        EXPECT_DOUBLE_EQ(distance(medium.effectors[j].position(), high.effectors[j].position()), 0);
        EXPECT_DOUBLE_EQ(medium.attacks[j].time_to_event(), high.attacks[j].time_to_event());
        if (j < 20)
            EXPECT_DOUBLE_EQ(distance(low.effectors[j].position(), high.effectors[j].position()),
                             0);
    }
}
TEST(SpatialDose, AllPlannedDosesFitWithoutInitialOverlap) {
    for (std::size_t dose : {20, 80, 200, 400}) {
        const auto p = make_spatial_patch(7407, 6, 1, {2, 4}, {}, dose);
        ASSERT_EQ(p.effectors.size(), dose);
        ASSERT_EQ(p.attacks.size(), dose);
        ASSERT_EQ(p.releases.size(), dose);
        for (std::size_t j = 0; j < dose; ++j) {
            for (const auto& t : p.targets)
                EXPECT_GE(distance(p.effectors[j].position(), t.obstacle()->center), 8.1 - 1e-10);
            for (std::size_t k = 0; k < j; ++k)
                EXPECT_GE(distance(p.effectors[j].position(), p.effectors[k].position()),
                          6.1 - 1e-10);
        }
    }
}
TEST(SpatialDose, ZeroDoseKeepsTargetGeometry) {
    auto zero = make_spatial_patch(7400, 6, 1, {2, 4}, {}, 0), ref = make_spatial_patch(7400);
    EXPECT_TRUE(zero.effectors.empty());
    for (std::size_t j = 0; j < 200; ++j)
        EXPECT_DOUBLE_EQ(
            distance(zero.targets[j].obstacle()->center, ref.targets[j].obstacle()->center), 0);
}
TEST(SpatialDose, ExcessiveDoseRejected) {
    EXPECT_THROW(make_spatial_patch(1, 6, 1, {2, 4}, {}, 1001), std::invalid_argument);
}
TEST(SpatialDose, ExistingEffectorLossClocksDoNotDependOnAddedDose) {
    SpatialRegrowth low(make_spatial_patch(7401, 6, 1, {2, 4}, {}, 20), {2, 4},
                        {0, 1000, 10000, 32}, 7401);
    SpatialRegrowth high(make_spatial_patch(7401, 6, 1, {2, 4}, {}, 80), {2, 4},
                         {0, 1000, 10000, 32}, 7401);
    low.advance(.1);
    high.advance(.1);
    std::map<std::size_t, double> a, b;
    for (const auto& e : low.events())
        if (e.kind == "effector_loss")
            a[e.id] = e.time_min;
    for (const auto& e : high.events())
        if (e.kind == "effector_loss" && e.id < 20)
            b[e.id] = e.time_min;
    EXPECT_EQ(a.size(), 20);
    EXPECT_EQ(a, b);
}
