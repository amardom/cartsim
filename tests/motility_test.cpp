#include "cartffront/motility.hpp"
#include <gtest/gtest.h>
#include <cmath>
#include <limits>
#include <stdexcept>

namespace cf = cartffront;

TEST(Motility, ZeroStepAndZeroSpeedLeavePositionUnchanged) {
    cf::MotileCell cell({1, 2, 3}, 6, 2, 42, 0);
    cell.advance(0);
    EXPECT_DOUBLE_EQ(cf::distance(cell.position(), {1, 2, 3}), 0);
    cf::MotileCell stationary({1, 2, 3}, 0, 2, 42, 0);
    stationary.advance(100);
    EXPECT_DOUBLE_EQ(cf::distance(stationary.position(), {1, 2, 3}), 0);
}

TEST(Motility, InitialDirectionIsUnitAndShortRunHasPrescribedSpeed) {
    cf::MotileCell cell({}, 6, 1e12, 42, 0);
    const auto initial = cell.direction();
    EXPECT_NEAR(cf::distance(initial, {}), 1.0, 1e-14);
    cell.advance(0.25);
    EXPECT_NEAR(cf::distance(cell.position(), {}), 1.5, 1e-12);
    EXPECT_DOUBLE_EQ(cf::distance(cell.direction(), initial), 0.0);
}

TEST(Motility, SameSeedAndIdReproduceTrajectory) {
    cf::MotileCell a({}, 6, 2, 42, 7), b({}, 6, 2, 42, 7);
    for (int i = 0; i < 100; ++i) {
        a.advance(0.5);
        b.advance(0.5);
        EXPECT_DOUBLE_EQ(cf::distance(a.position(), b.position()), 0.0);
    }
}

TEST(Motility, CellStreamsDoNotDependOnUpdateOrder) {
    cf::MotileCell a({}, 6, 2, 42, 1), b({}, 6, 2, 42, 2);
    cf::MotileCell reverse_a = a, reverse_b = b;
    for (int i = 0; i < 30; ++i) {
        a.advance(1);
        b.advance(1);
        reverse_b.advance(1);
        reverse_a.advance(1);
    }
    EXPECT_DOUBLE_EQ(cf::distance(a.position(), reverse_a.position()), 0);
    EXPECT_DOUBLE_EQ(cf::distance(b.position(), reverse_b.position()), 0);
    EXPECT_GT(cf::distance(a.position(), b.position()), 1e-6);
    cf::MotileCell other_seed({}, 6, 2, 43, 1);
    other_seed.advance(30);
    EXPECT_GT(cf::distance(a.position(), other_seed.position()), 1e-6);
}

TEST(Motility, EventTimingIsIndependentOfOutputTimeStep) {
    cf::MotileCell coarse({}, 6, 2, 42, 7), fine = coarse;
    coarse.advance(20.0);
    for (int i = 0; i < 200; ++i)
        fine.advance(0.1);
    EXPECT_LT(cf::distance(coarse.position(), fine.position()), 1e-10);
    EXPECT_LT(cf::distance(coarse.direction(), fine.direction()), 1e-12);
    EXPECT_LE(cf::distance(coarse.position(), {}), 120.0 + 1e-12);
}

TEST(Motility, EnsembleMatchesIsotropyAndAnalyticMeanSquaredDisplacement) {
    // Poisson isotropic reorientation: E[r^2]=2*v^2*tau*(t-tau*(1-exp(-t/tau))).
    constexpr int n = 6000;
    constexpr double v = 6, tau = 2, t = 10;
    double sum_x = 0, sum_y = 0, sum_z = 0, sum_r2 = 0;
    for (int i = 0; i < n; ++i) {
        cf::MotileCell cell({}, v, tau, 2026, i);
        cell.advance(t);
        const auto pos = cell.position();
        sum_x += pos.x;
        sum_y += pos.y;
        sum_z += pos.z;
        const double r = cf::distance(pos, {});
        sum_r2 += r * r;
    }
    const double expected = 2 * v * v * tau * (t - tau * (1 - std::exp(-t / tau)));
    // Fixed coordinate-mean tolerances are approximately six standard errors.
    const double mean_tolerance = 6 * std::sqrt(expected / (3 * n));
    EXPECT_NEAR(sum_x / n, 0, mean_tolerance);
    EXPECT_NEAR(sum_y / n, 0, mean_tolerance);
    EXPECT_NEAR(sum_z / n, 0, mean_tolerance);
    EXPECT_NEAR(sum_r2 / n, expected, 0.06 * expected);
}

TEST(Motility, RejectsInvalidInputs) {
    const double inf = std::numeric_limits<double>::infinity();
    const double nan = std::numeric_limits<double>::quiet_NaN();
    EXPECT_THROW(cf::MotileCell({}, -1, 2, 0, 0), std::invalid_argument);
    for (double bad : {0.0, -1.0, inf, nan}) {
        EXPECT_THROW(cf::MotileCell({}, 6, bad, 0, 0), std::invalid_argument);
    }
    EXPECT_THROW(cf::MotileCell({inf, 0, 0}, 6, 2, 0, 0), std::invalid_argument);
    EXPECT_THROW(cf::MotileCell({}, nan, 2, 0, 0), std::invalid_argument);
    cf::MotileCell cell({}, 6, 2, 0, 0);
    for (double bad : {-1.0, inf, nan}) {
        EXPECT_THROW(cell.advance(bad), std::invalid_argument);
    }
}
