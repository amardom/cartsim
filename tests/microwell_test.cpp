#include "cartffront/microwell.hpp"
#include <gtest/gtest.h>
#include <array>
#include <cmath>
#include <limits>
namespace cf = cartffront;
TEST(Microwell, ZeroHazardsAndZeroHorizonAreCensored) {
    const auto off = cf::sample_microwell({0, 0, 0}, 720, 1);
    EXPECT_EQ(off.event, cf::MicrowellEvent::censored);
    EXPECT_EQ(off.time_min, 720);
    EXPECT_EQ(cf::sample_microwell({1, 2, 3}, 0, 1).event, cf::MicrowellEvent::censored);
}
TEST(Microwell, InvalidHazardsAndHorizonsAreRejected) {
    for (double bad :
         {-1., std::numeric_limits<double>::infinity(), std::numeric_limits<double>::quiet_NaN()}) {
        EXPECT_THROW(cf::sample_microwell({bad, 0, 0}, 1, 1), std::invalid_argument);
        EXPECT_THROW(cf::sample_microwell({0, bad, 0}, 1, 1), std::invalid_argument);
        EXPECT_THROW(cf::sample_microwell({0, 0, bad}, 1, 1), std::invalid_argument);
        EXPECT_THROW(cf::sample_microwell({1, 0, 0}, bad, 1), std::invalid_argument);
    }
}
TEST(Microwell, SingleChannelUsesExistingContinuousClock) {
    for (std::uint64_t seed = 0; seed < 64; ++seed) {
        const auto result = cf::sample_microwell({.2, 0, 0}, 1000, seed);
        EXPECT_EQ(result.event, cf::MicrowellEvent::target_death);
        EXPECT_DOUBLE_EQ(result.time_min, cf::AttackClock(.2, seed, 0).time_to_event());
        const auto again = cf::sample_microwell({.2, 0, 0}, 1000, seed);
        EXPECT_EQ(again.event, result.event);
        EXPECT_DOUBLE_EQ(again.time_min, result.time_min);
    }
}
TEST(Microwell, ScalingAllHazardsPreservesWinnerAndScalesTime) {
    for (std::uint64_t seed = 0; seed < 128; ++seed) {
        const auto a = cf::sample_microwell({.2, .3, .5}, 10, seed);
        const auto b = cf::sample_microwell({2, 3, 5}, 1, seed);
        EXPECT_EQ(a.event, b.event);
        EXPECT_NEAR(a.time_min, b.time_min * 10, 1e-13);
    }
}
TEST(Microwell, EveryEventChannelAndCensoringMatchExactCompetingRiskLaw) {
    constexpr int n = 8192;
    std::array<int, 4> counts{};
    for (std::uint64_t seed = 100000; seed < 100000 + n; ++seed) {
        const auto result = cf::sample_microwell({.2, .3, .5}, 1, seed);
        ++counts[static_cast<int>(result.event)];
        EXPECT_GE(result.time_min, 0);
        EXPECT_LE(result.time_min, 1);
    }
    const double events = -std::expm1(-1.);
    const std::array<double, 4> probabilities{.2 * events, .3 * events, .5 * events, std::exp(-1.)};
    const double radius = std::sqrt(std::log(2e9) / (2 * n));
    for (std::size_t i = 0; i < 4; ++i)
        EXPECT_NEAR(double(counts[i]) / n, probabilities[i], radius);
}
TEST(Microwell, OutcomeFractionsDoNotIdentifyAbsoluteTimeScale) {
    for (std::uint64_t seed = 200000; seed < 200128; ++seed) {
        const auto slow = cf::sample_microwell({.002, .003, .005}, 1e6, seed);
        const auto fast = cf::sample_microwell({.2, .3, .5}, 1e4, seed);
        EXPECT_EQ(slow.event, fast.event);
        EXPECT_NEAR(slow.time_min / 100, fast.time_min, 1e-12);
    }
}
