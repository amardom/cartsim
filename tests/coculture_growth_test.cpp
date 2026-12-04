#include "cartffront/coculture.hpp"
#include <gtest/gtest.h>
#include <cmath>
#include <stdexcept>
namespace cf = cartffront;
TEST(CocultureGrowth, ZeroGrowthPreservesFullEventTrajectory) {
    cf::Coculture a({2, 1, 1, 1}, 2, {0, .5, 1}, 42), b({2, 1, 1, 1, 0}, 2, {0, .5, 1}, 42);
    a.advance_to(20);
    b.advance_to(20);
    ASSERT_EQ(a.events().size(), b.events().size());
    for (std::size_t i = 0; i < a.events().size(); ++i) {
        EXPECT_DOUBLE_EQ(a.events()[i].time_min, b.events()[i].time_min);
        EXPECT_EQ(a.events()[i].type, b.events()[i].type);
    }
}
TEST(CocultureGrowth, PureBirthMatchesAnalyticMeanAndVariance) {
    constexpr int n = 12000;
    const double g = std::log(2.);
    double sum = 0, squares = 0;
    for (int seed = 0; seed < n; ++seed) {
        cf::Coculture c({0, 1, 0, 0, g}, 0, {1, 1, 1}, seed);
        c.advance_to(1);
        const double value = c.targets().size();
        sum += value;
        squares += value * value;
    }
    const double mean = sum / n, var = squares / n - mean * mean;
    EXPECT_NEAR(mean, 6, 6 * std::sqrt(6. / n));
    // Yule fourth central moment for N0=3,p=.5 is 186; Var(sample variance) ~ (186-36)/n.
    EXPECT_NEAR(var, 6, 6 * std::sqrt(150. / n));
}
TEST(CocultureGrowth, DivisionPreservesLineageAndOccupiedParent) {
    cf::Coculture c({100, 1, 0, 0, 2}, 1, {.25}, 12);
    c.advance_to(2);
    ASSERT_GT(c.targets().size(), 1u);
    EXPECT_EQ(c.partners()[0], 0u);
    for (std::size_t t = 1; t < c.targets().size(); ++t) {
        const auto cell = c.targets()[t];
        EXPECT_LT(cell.parent, t);
        EXPECT_EQ(cell.founder, 0u);
        EXPECT_DOUBLE_EQ(cell.recognition, .25);
        EXPECT_TRUE(cell.alive);
        EXPECT_EQ(cell.effector, cf::no_partner);
    }
}
TEST(CocultureGrowth, CadenceDoesNotResampleDivisionEvents) {
    cf::Coculture a({2, 1, 1, 1, .2}, 2, {0, .5}, 12), b({2, 1, 1, 1, .2}, 2, {0, .5}, 12);
    a.advance_to(10);
    for (int i = 0; i <= 100; ++i)
        b.advance_to(i * .1);
    ASSERT_EQ(a.events().size(), b.events().size());
    for (std::size_t i = 0; i < a.events().size(); ++i) {
        EXPECT_DOUBLE_EQ(a.events()[i].time_min, b.events()[i].time_min);
        EXPECT_EQ(a.events()[i].child, b.events()[i].child);
    }
}
TEST(CocultureGrowth, CapAndInvalidRateFailExplicitly) {
    EXPECT_THROW(cf::Coculture({0, 1, 0, 0, -1}, 0, {1}, 0), std::invalid_argument);
    cf::Coculture c({0, 1, 0, 0, 10}, 0, {1}, 0, 1);
    EXPECT_THROW(c.advance_to(10), std::runtime_error);
    EXPECT_EQ(c.targets().size(), 1u);
}
