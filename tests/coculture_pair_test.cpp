#include "cartffront/coculture_pair.hpp"
#include <gtest/gtest.h>
#include <array>
#include <cmath>
#include <limits>
#include <stdexcept>
namespace cf = cartffront;

TEST(CoculturePair, RejectsInvalidRatesRecognitionAndObservationTimes) {
    const double nan = std::numeric_limits<double>::quiet_NaN();
    const double inf = std::numeric_limits<double>::infinity();
    for (auto rates :
         {cf::PairRates{-1, 1, 1, 1},
          {1, -1, 1, 1},
          {1, 1, 1, -1},
          {nan, 1, 1, 1},
          {1, inf, 1, 1},
          {1, 1, nan, 1},
          {1, 1, -.1, 1},
          {1, 1, 1.1, 1},
          {1, std::numeric_limits<double>::max(), 1, std::numeric_limits<double>::max()}})
        EXPECT_THROW(cf::CoculturePair(rates, 0), std::invalid_argument);
    cf::CoculturePair pair({1, 1, 1, 1}, 0);
    EXPECT_THROW(pair.advance_to(nan), std::invalid_argument);
    EXPECT_THROW(pair.advance_to(inf), std::invalid_argument);
    pair.advance_to(1);
    EXPECT_THROW(pair.advance_to(.5), std::invalid_argument);
}
TEST(CoculturePair, ZeroEncounterPreservesFreeLivingTarget) {
    cf::CoculturePair pair({0, 4, 1, 1}, 42);
    pair.advance_to(100);
    EXPECT_EQ(pair.state(), cf::PairState::free);
    EXPECT_TRUE(pair.events().empty());
    EXPECT_DOUBLE_EQ(pair.budget().free_min, 100);
}
TEST(CoculturePair, ZeroRecognitionStillAllowsUnproductiveOccupancy) {
    cf::CoculturePair pair({4, 4, 0, 1}, 42);
    pair.advance_to(100);
    EXPECT_GT(pair.budget().engaged_min, 0);
    ASSERT_GT(pair.events().size(), 2u);
    for (const auto& event : pair.events())
        EXPECT_NE(event.type, cf::PairEventType::killing);
    EXPECT_NE(pair.state(), cf::PairState::killed);
}
TEST(CoculturePair, ZeroKillAndZeroSeparationHaveCorrectAbsorbingLimits) {
    cf::CoculturePair stuck({1, 0, 1, 0}, 1, true);
    stuck.advance_to(100);
    EXPECT_EQ(stuck.state(), cf::PairState::engaged);
    EXPECT_TRUE(stuck.events().empty());
    EXPECT_DOUBLE_EQ(stuck.budget().engaged_min, 100);
    cf::CoculturePair kill({0, 4, 1, 0}, 1, true);
    kill.advance_to(100);
    ASSERT_EQ(kill.events().size(), 1u);
    EXPECT_EQ(kill.state(), cf::PairState::killed);
    kill.advance_to(200);
    EXPECT_EQ(kill.events().size(), 1u);
    EXPECT_NEAR(kill.budget().engaged_min + kill.budget().idle_after_kill_min, 200, 1e-12);
}
TEST(CoculturePair, ObservationCadencePreservesEveryEventAndEndpoint) {
    cf::CoculturePair whole({2, .2, .25, 3}, 135), split({2, .2, .25, 3}, 135);
    whole.advance_to(30);
    split.advance_to(0);
    for (int i = 1; i <= 300; ++i)
        split.advance_to(i * .1);
    ASSERT_EQ(whole.events().size(), split.events().size());
    for (std::size_t i = 0; i < whole.events().size(); ++i) {
        EXPECT_DOUBLE_EQ(whole.events()[i].time_min, split.events()[i].time_min);
        EXPECT_EQ(whole.events()[i].type, split.events()[i].type);
    }
    EXPECT_EQ(whole.state(), split.state());
    EXPECT_NEAR(whole.budget().free_min, split.budget().free_min, 1e-12);
    EXPECT_NEAR(whole.budget().engaged_min, split.budget().engaged_min, 1e-12);
    EXPECT_NEAR(whole.budget().idle_after_kill_min, split.budget().idle_after_kill_min, 1e-12);
}
TEST(CoculturePair, EventsRespectPairStateAndTimeBudget) {
    for (unsigned seed = 0; seed < 100; ++seed) {
        cf::CoculturePair pair({3, .1, .5, 2}, seed);
        pair.advance_to(20);
        auto state = cf::PairState::free;
        double previous = 0;
        for (const auto& event : pair.events()) {
            EXPECT_GT(event.time_min, previous);
            EXPECT_LE(event.time_min, 20);
            previous = event.time_min;
            ASSERT_NE(state, cf::PairState::killed);
            if (state == cf::PairState::free) {
                EXPECT_EQ(event.type, cf::PairEventType::encounter);
                state = cf::PairState::engaged;
            } else {
                EXPECT_NE(event.type, cf::PairEventType::encounter);
                state = event.type == cf::PairEventType::killing ? cf::PairState::killed
                                                                 : cf::PairState::free;
            }
        }
        EXPECT_EQ(state, pair.state());
        const auto b = pair.budget();
        EXPECT_NEAR(b.free_min + b.engaged_min + b.idle_after_kill_min, 20, 1e-12);
    }
}
TEST(CoculturePair, CompetingFirstEventMatchesAnalyticProbability) {
    // Fixed ensemble tolerance: six binomial standard errors + .002 over 20000 streams.
    constexpr int n = 20000;
    constexpr double t = .7, h = .5, delta = 1.2;
    int killed_first = 0;
    for (int i = 0; i < n; ++i) {
        cf::CoculturePair pair({0, 2, .25, delta}, 10000 + i, true);
        pair.advance_to(t);
        if (!pair.events().empty() && pair.events().front().type == cf::PairEventType::killing)
            ++killed_first;
    }
    const double p = h / (h + delta) * (-std::expm1(-(h + delta) * t));
    EXPECT_NEAR(double(killed_first) / n, p, 6 * std::sqrt(p * (1 - p) / n) + .002);
}
TEST(CoculturePair, ReencountersMatchIndependentMasterEquation) {
    // Independent RK4 reference: F'=-a F+d B, B'=a F-(d+h)B, D'=h B.
    constexpr double a = 1.3, d = .8, h = .4, dt = .001, t = 3;
    std::array<double, 3> p{1, 0, 0};
    auto rhs = [](std::array<double, 3> x) {
        return std::array<double, 3>{-a * x[0] + d * x[1], a * x[0] - (d + h) * x[1], h * x[1]};
    };
    auto add = [](auto x, auto v, double s) {
        for (int j = 0; j < 3; ++j)
            x[j] += s * v[j];
        return x;
    };
    for (int i = 0; i < 3000; ++i) {
        const auto k1 = rhs(p), k2 = rhs(add(p, k1, dt / 2)), k3 = rhs(add(p, k2, dt / 2)),
                   k4 = rhs(add(p, k3, dt));
        for (int j = 0; j < 3; ++j)
            p[j] += dt * (k1[j] + 2 * k2[j] + 2 * k3[j] + k4[j]) / 6;
    }
    constexpr int n = 20000;
    std::array<int, 3> counts{};
    for (int i = 0; i < n; ++i) {
        cf::CoculturePair pair({a, 2, .2, d}, 40000 + i);
        pair.advance_to(t);
        ++counts[pair.state() == cf::PairState::free      ? 0
                 : pair.state() == cf::PairState::engaged ? 1
                                                          : 2];
    }
    for (int j = 0; j < 3; ++j)
        EXPECT_NEAR(double(counts[j]) / n, p[j], 6 * std::sqrt(p[j] * (1 - p[j]) / n) + .002);
}

TEST(CoculturePair, EventAtObservationBoundaryIsAppliedExactlyOnce) {
    cf::CoculturePair reference({2, 0, 1, 0}, 33);
    reference.advance_to(100);
    ASSERT_EQ(reference.events().size(), 1u);
    const double boundary = reference.events().front().time_min;
    cf::CoculturePair pair({2, 0, 1, 0}, 33);
    pair.advance_to(boundary);
    EXPECT_EQ(pair.state(), cf::PairState::engaged);
    ASSERT_EQ(pair.events().size(), 1u);
    pair.advance_to(boundary);
    EXPECT_EQ(pair.events().size(), 1u);
    EXPECT_DOUBLE_EQ(pair.budget().free_min, boundary);
}
TEST(CoculturePair, DifferentSeedsGenerateDifferentWaitingTimes) {
    cf::CoculturePair a({2, 0, 1, 0}, 11), b({2, 0, 1, 0}, 12);
    a.advance_to(100);
    b.advance_to(100);
    ASSERT_EQ(a.events().size(), 1u);
    ASSERT_EQ(b.events().size(), 1u);
    EXPECT_NE(a.events().front().time_min, b.events().front().time_min);
}
