#include "cartffront/assay.hpp"
#include <gtest/gtest.h>
#include <cmath>
#include <limits>
#include <stdexcept>
namespace cf = cartffront;

TEST(Assay, ZeroTimeAndZeroRatesPreserveBothCompartments) {
    const cf::AssayState state{2, 3};
    auto zero = cf::advance_assay(state, {1, 2, 3}, 0);
    EXPECT_DOUBLE_EQ(zero.live, 2);
    EXPECT_DOUBLE_EQ(zero.dead_reporter, 3);
    zero = cf::advance_assay(state, {0, 0, 0}, 100);
    EXPECT_DOUBLE_EQ(zero.live, 2);
    EXPECT_DOUBLE_EQ(zero.dead_reporter, 3);
}
TEST(Assay, UntransducedControlOnlyConstrainsEffectiveGrowth) {
    for (double decay : {0., .1, 1.}) {
        const auto state = cf::advance_assay({1, 0}, {.02, 0, decay}, 24);
        EXPECT_NEAR(state.live, std::exp(.48), 1e-14);
        EXPECT_DOUBLE_EQ(state.dead_reporter, 0);
        for (double brightness : {0., .5, 1.})
            EXPECT_DOUBLE_EQ(cf::assay_fluorescence(state, brightness), state.live);
    }
}
TEST(Assay, DeathNeedNotDecreaseReporterSignal) {
    const auto state = cf::advance_assay({1, 0}, {0, .5, 0}, 10);
    EXPECT_LT(state.live, .01);
    EXPECT_NEAR(cf::assay_fluorescence(state, 1), 1, 1e-14);
    EXPECT_DOUBLE_EQ(cf::assay_fluorescence(state, 0), state.live);
}
TEST(Assay, DecayAloneHasKnownHalfLifeAndDoesNotRestoreLiveCells) {
    const auto state = cf::advance_assay({0, 4}, {0, 0, std::log(2.) / 3}, 6);
    EXPECT_DOUBLE_EQ(state.live, 0);
    EXPECT_NEAR(state.dead_reporter, 1, 1e-14);
}
TEST(Assay, EvolutionPartitionPreservesStateIncludingCoincidentExponents) {
    for (cf::AssayRates rates : {cf::AssayRates{.02, .1, .2}, cf::AssayRates{0, .25, .25},
                                 cf::AssayRates{0, .25, .250000000001}}) {
        const auto whole = cf::advance_assay({1, .3}, rates, 10);
        auto split = cf::AssayState{1, .3};
        for (int i = 0; i < 100; ++i)
            split = cf::advance_assay(split, rates, .1);
        EXPECT_NEAR(split.live, whole.live, 1e-12);
        EXPECT_NEAR(split.dead_reporter, whole.dead_reporter, 1e-12);
        EXPECT_GE(whole.live, 0);
        EXPECT_GE(whole.dead_reporter, 0);
    }
}
TEST(Assay, ExactSolutionAgreesWithIndependentRungeKuttaIntegration) {
    const cf::AssayRates rates{.02, .08, .15};
    cf::AssayState state{1, .2};
    auto derivative = [&](cf::AssayState s) {
        return cf::AssayState{(rates.growth_per_hour - rates.kill_per_hour) * s.live,
                              rates.kill_per_hour * s.live -
                                  rates.reporter_decay_per_hour * s.dead_reporter};
    };
    auto add = [](cf::AssayState s, cf::AssayState d, double scale) {
        return cf::AssayState{s.live + scale * d.live, s.dead_reporter + scale * d.dead_reporter};
    };
    constexpr double dt = .01;
    for (int i = 0; i < 600; ++i) {
        const auto a = derivative(state), b = derivative(add(state, a, dt / 2)),
                   c = derivative(add(state, b, dt / 2)), d = derivative(add(state, c, dt));
        state.live += dt * (a.live + 2 * b.live + 2 * c.live + d.live) / 6;
        state.dead_reporter +=
            dt * (a.dead_reporter + 2 * b.dead_reporter + 2 * c.dead_reporter + d.dead_reporter) /
            6;
    }
    const auto exact = cf::advance_assay({1, .2}, rates, 6);
    EXPECT_NEAR(state.live, exact.live, 1e-12);
    EXPECT_NEAR(state.dead_reporter, exact.dead_reporter, 1e-12);
}
TEST(Assay, RejectsInvalidStatesRatesBrightnessAndNonfiniteOutput) {
    const double nan = std::numeric_limits<double>::quiet_NaN();
    EXPECT_THROW(cf::advance_assay({-1, 0}, {0, 0, 0}, 1), std::invalid_argument);
    EXPECT_THROW(cf::advance_assay({1, 0}, {nan, 0, 0}, 1), std::invalid_argument);
    EXPECT_THROW(cf::advance_assay({1, 0}, {0, -1, 0}, 1), std::invalid_argument);
    EXPECT_THROW(cf::advance_assay({1, 0}, {0, 0, 0}, -1), std::invalid_argument);
    EXPECT_THROW(cf::assay_fluorescence({1, 0}, 1.1), std::invalid_argument);
    EXPECT_THROW(cf::assay_fluorescence({1, 0}, nan), std::invalid_argument);
    EXPECT_THROW(cf::advance_assay({1, 0}, {100, 0, 0}, 100), std::overflow_error);
}
