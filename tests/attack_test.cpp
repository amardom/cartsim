#include "cartffront/attack.hpp"
#include <gtest/gtest.h>
#include <cmath>
#include <limits>
#include <stdexcept>
#include <vector>
namespace cf = cartffront;
TEST(Attack, ZeroRateAndZeroExposureNeverKill) {
    cf::AttackClock off(0, 42, 1), on(1, 42, 1);
    EXPECT_FALSE(off.expose(1e100));
    EXPECT_FALSE(on.expose(0));
}
TEST(Attack, SeedsReproduceEventsAndCellIdsSeparateStreams) {
    cf::AttackClock a(1, 42, 1), b(1, 42, 1), c(1, 42, 2);
    auto ta = a.expose(1000), tb = b.expose(1000), tc = c.expose(1000);
    ASSERT_TRUE(ta);
    ASSERT_TRUE(tb);
    ASSERT_TRUE(tc);
    EXPECT_DOUBLE_EQ(*ta, *tb);
    EXPECT_NE(*ta, *tc);
}
TEST(Attack, ContactPartitionPreservesFirstEventTime) {
    cf::AttackClock a(1, 42, 1), b = a;
    auto event = a.expose(1000);
    ASSERT_TRUE(event);
    double elapsed = 0;
    for (int i = 0; i < 100000; ++i) {
        if (auto t = b.expose(.01)) {
            EXPECT_NEAR(elapsed + *t, *event, 1e-11);
            return;
        }
        elapsed += .01;
    }
    FAIL() << "Event not reached";
}
TEST(Attack, EnsembleMatchesExponentialSurvival) {
    int kills = 0;
    constexpr int n = 6000;
    for (int i = 0; i < n; ++i) {
        cf::AttackClock a(.5, 2026, i);
        if (a.expose(2))
            ++kills;
    }
    const double expected = 1 - std::exp(-1.0);
    EXPECT_NEAR(double(kills) / n, expected, 6 * std::sqrt(expected * (1 - expected) / n));
}
TEST(Attack, RejectsInvalidArguments) {
    const double nan = std::numeric_limits<double>::quiet_NaN();
    EXPECT_THROW(cf::AttackClock(-1, 0, 0), std::invalid_argument);
    EXPECT_THROW(cf::AttackClock(nan, 0, 0), std::invalid_argument);
    cf::AttackClock a(1, 0, 0);
    EXPECT_THROW(a.expose(-1), std::invalid_argument);
    EXPECT_THROW(a.expose(nan), std::invalid_argument);
}
TEST(Combat, ContactTriggersDeathThenDelayedClearance) {
    std::vector<cf::TumorCell> tumor{cf::TumorCell({{}, 5}, {2, 4})};
    std::vector<cf::MotileCell> cart{cf::MotileCell({-8, 0, 0}, 0, 2, 42, 1)};
    std::vector<cf::AttackClock> attacks{cf::AttackClock(1000, 42, 1)};
    cf::advance_combat_step(tumor, cart, attacks, 3, 1);
    EXPECT_EQ(tumor[0].state(), cf::TumorState::dead);
    EXPECT_DOUBLE_EQ(tumor[0].volume_fraction(), 1);
    cf::advance_combat_step(tumor, cart, attacks, 3, 6);
    EXPECT_EQ(tumor[0].state(), cf::TumorState::removed);
}
TEST(Combat, DistantTargetAndZeroRateRemainAlive) {
    std::vector<cf::TumorCell> tumor{cf::TumorCell({{}, 5}, {0, 0})};
    std::vector<cf::MotileCell> far{cf::MotileCell({-20, 0, 0}, 0, 2, 42, 1)};
    std::vector<cf::AttackClock> active{cf::AttackClock(1000, 42, 1)};
    cf::advance_combat_step(tumor, far, active, 3, 10);
    EXPECT_EQ(tumor[0].state(), cf::TumorState::alive);
    std::vector<cf::MotileCell> near{cf::MotileCell({-8, 0, 0}, 0, 2, 42, 1)};
    std::vector<cf::AttackClock> off{cf::AttackClock(0, 42, 1)};
    cf::advance_combat_step(tumor, near, off, 3, 10);
    EXPECT_EQ(tumor[0].state(), cf::TumorState::alive);
}
TEST(Combat, SimultaneousAttackersDoNotAgeNewDeathOrDependOnOrder) {
    std::vector<cf::TumorCell> tumor{cf::TumorCell({{}, 5}, {2, 4})};
    std::vector<cf::MotileCell> cart{cf::MotileCell({-8, 0, 0}, 0, 2, 42, 1),
                                     cf::MotileCell({8, 0, 0}, 0, 2, 42, 2)};
    std::vector<cf::AttackClock> attacks{cf::AttackClock(1000, 42, 1),
                                         cf::AttackClock(1000, 42, 2)};
    auto other = tumor;
    auto reversed = cart;
    auto reversed_attacks = attacks;
    std::swap(reversed[0], reversed[1]);
    std::swap(reversed_attacks[0], reversed_attacks[1]);
    cf::advance_combat_step(tumor, cart, attacks, 3, 1);
    cf::advance_combat_step(other, reversed, reversed_attacks, 3, 1);
    EXPECT_EQ(tumor[0].state(), other[0].state());
    EXPECT_DOUBLE_EQ(tumor[0].volume_fraction(), 1);
    EXPECT_EQ(tumor[0].state(), cf::TumorState::dead);
}
TEST(Combat, ImmediateClearanceAndZeroStepAreSupported) {
    std::vector<cf::TumorCell> tumor{cf::TumorCell({{}, 5}, {0, 0})};
    std::vector<cf::MotileCell> cart{cf::MotileCell({-8, 0, 0}, 0, 2, 42, 1)};
    std::vector<cf::AttackClock> attacks{cf::AttackClock(1000, 42, 1)};
    cf::advance_combat_step(tumor, cart, attacks, 3, 0);
    EXPECT_EQ(tumor[0].state(), cf::TumorState::alive);
    cf::advance_combat_step(tumor, cart, attacks, 3, 1);
    EXPECT_FALSE(tumor[0].obstacle());
}

TEST(Combat, FixedContactSurvivalMatchesAnalyticLawAtThreeTimeSteps) {
    constexpr int n = 1000;
    constexpr double rate = .5, T = 2;
    int reference = -1;
    for (double dt : {.1, .05, .025}) {
        int survived = 0;
        for (int seed = 0; seed < n; ++seed) {
            std::vector<cf::TumorCell> tumor{cf::TumorCell({{}, 5}, {2, 4})};
            std::vector<cf::MotileCell> cart{cf::MotileCell({-8, 0, 0}, 0, 2, seed, 1)};
            std::vector<cf::AttackClock> attacks{cf::AttackClock(rate, seed, 1)};
            const int steps = static_cast<int>(std::lround(T / dt));
            for (int step = 0; step < steps; ++step)
                cf::advance_combat_step(tumor, cart, attacks, 3, dt);
            if (tumor[0].state() == cf::TumorState::alive)
                ++survived;
        }
        const double expected = std::exp(-rate * T);
        EXPECT_NEAR(double(survived) / n, expected, 6 * std::sqrt(expected * (1 - expected) / n));
        if (reference < 0)
            reference = survived;
        EXPECT_EQ(survived, reference);
    }
}

TEST(Combat, ClearanceLawDoesNotChangeFirstKillUnderIdenticalContact) {
    std::vector<cf::TumorCell> immediate{cf::TumorCell({{}, 5}, {0, 0})};
    std::vector<cf::TumorCell> delayed{cf::TumorCell({{}, 5}, {2, 4})};
    std::vector<cf::MotileCell> a{cf::MotileCell({-8, 0, 0}, 0, 2, 42, 1)}, b = a;
    std::vector<cf::AttackClock> attack_a{cf::AttackClock(1, 42, 1)}, attack_b = attack_a;
    bool died = false;
    for (int i = 0; i < 1000; ++i) {
        cf::advance_combat_step(immediate, a, attack_a, 3, .05);
        cf::advance_combat_step(delayed, b, attack_b, 3, .05);
        const bool alive_a = immediate[0].state() == cf::TumorState::alive;
        const bool alive_b = delayed[0].state() == cf::TumorState::alive;
        ASSERT_EQ(alive_a, alive_b);
        if (!alive_a) {
            EXPECT_FALSE(immediate[0].obstacle());
            EXPECT_TRUE(delayed[0].obstacle());
            died = true;
            break;
        }
    }
    EXPECT_TRUE(died);
}

TEST(Attack, MatchedRandomStreamsScaleWaitingTimeInverselyWithRate) {
    for (int seed = 1000; seed < 1032; ++seed) {
        cf::AttackClock slow(.25, seed, 1), baseline(1, seed, 1), fast(4, seed, 1);
        const auto a = slow.expose(1e6), b = baseline.expose(1e6), c = fast.expose(1e6);
        ASSERT_TRUE(a);
        ASSERT_TRUE(b);
        ASSERT_TRUE(c);
        EXPECT_NEAR(.25 * (*a), *b, 1e-12);
        EXPECT_NEAR(4 * (*c), *b, 1e-12);
    }
}
TEST(Combat, RateSweepMatchesFixedContactAnalyticSurvival) {
    constexpr int n = 1500;
    for (double rate : {.25, 1.0, 4.0}) {
        int alive = 0;
        for (int seed = 0; seed < n; ++seed) {
            std::vector<cf::TumorCell> tumor{cf::TumorCell({{}, 5}, {2, 4})};
            std::vector<cf::MotileCell> cart{cf::MotileCell({-8, 0, 0}, 0, 2, seed, 1)};
            std::vector<cf::AttackClock> attacks{cf::AttackClock(rate, seed, 1)};
            for (int step = 0; step < 80; ++step)
                cf::advance_combat_step(tumor, cart, attacks, 3, .0125);
            if (tumor[0].state() == cf::TumorState::alive)
                ++alive;
        }
        const double expected = std::exp(-rate);
        EXPECT_NEAR(double(alive) / n, expected, 6 * std::sqrt(expected * (1 - expected) / n));
    }
}
