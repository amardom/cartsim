#include "cartffront/coculture.hpp"
#include <gtest/gtest.h>
#include <algorithm>
#include <cmath>
#include <stdexcept>
namespace cf = cartffront;
TEST(CocultureLoss, AnalyticSurvivalMeanAndVarianceWithoutTargets) {
    constexpr int n = 10000;
    double sum = 0, square = 0;
    for (int seed = 0; seed < n; ++seed) {
        cf::Coculture c({0, 1, 0, 0, 0, std::log(2.)}, 10, {}, seed);
        c.advance_to(1);
        const double alive =
            std::count(c.living_effectors().begin(), c.living_effectors().end(), true);
        sum += alive;
        square += alive * alive;
    }
    const double mean = sum / n, var = square / n - mean * mean;
    EXPECT_NEAR(mean, 5, 6 * std::sqrt(2.5 / n));
    // Binomial(10,.5) has fourth central moment 17.5.
    EXPECT_NEAR(var, 2.5, 6 * std::sqrt((17.5 - 6.25) / n));
}
TEST(CocultureLoss, OccupiedEffectorLossReleasesTargetWithoutKilling) {
    cf::Coculture c({100, 1, 0, 0, 0, 1}, 1, {1}, 12);
    c.advance_to(100);
    ASSERT_EQ(c.events().size(), 2u);
    EXPECT_EQ(c.events()[0].type, cf::PairEventType::encounter);
    EXPECT_EQ(c.events()[1].type, cf::PairEventType::effector_loss);
    EXPECT_FALSE(c.living_effectors()[0]);
    EXPECT_EQ(c.partners()[0], cf::no_partner);
    EXPECT_TRUE(c.targets()[0].alive);
    EXPECT_EQ(c.targets()[0].effector, cf::no_partner);
    const auto b = c.budgets()[0];
    EXPECT_NEAR(b.free_min + b.engaged_min + b.lost_min, 100, 1e-12);
}
TEST(CocultureLoss, LossIsIrreversibleAndCadenceIndependent) {
    cf::Coculture a({2, 1, 1, 1, .1, .2}, 3, {0, .5, 1}, 12),
        b({2, 1, 1, 1, .1, .2}, 3, {0, .5, 1}, 12);
    a.advance_to(20);
    for (int i = 0; i <= 200; ++i)
        b.advance_to(i * .1);
    ASSERT_EQ(a.events().size(), b.events().size());
    std::vector<bool> lost(3, false);
    for (std::size_t i = 0; i < a.events().size(); ++i) {
        const auto event = a.events()[i];
        EXPECT_DOUBLE_EQ(event.time_min, b.events()[i].time_min);
        EXPECT_EQ(event.type, b.events()[i].type);
        if (event.effector != cf::no_partner) {
            ASSERT_FALSE(lost[event.effector]);
            if (event.type == cf::PairEventType::effector_loss)
                lost[event.effector] = true;
        }
    }
    for (std::size_t e = 0; e < 3; ++e) {
        EXPECT_EQ(!lost[e], a.living_effectors()[e]);
        const auto t = a.budgets()[e];
        EXPECT_NEAR(t.free_min + t.engaged_min + t.lost_min, 20, 1e-12);
    }
}
TEST(CocultureLoss, ZeroLossKeepsExistingGrowthTrajectory) {
    cf::Coculture a({2, 1, 1, 1, .2}, 2, {0, 1}, 1), b({2, 1, 1, 1, .2, 0}, 2, {0, 1}, 1);
    a.advance_to(10);
    b.advance_to(10);
    ASSERT_EQ(a.events().size(), b.events().size());
    for (std::size_t i = 0; i < a.events().size(); ++i)
        EXPECT_DOUBLE_EQ(a.events()[i].time_min, b.events()[i].time_min);
    EXPECT_THROW(cf::Coculture({0, 1, 0, 0, 0, -1}, 1, {}, 0), std::invalid_argument);
}
