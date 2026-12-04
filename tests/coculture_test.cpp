#include "cartffront/coculture.hpp"
#include <gtest/gtest.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <stdexcept>
namespace cf = cartffront;

TEST(Coculture, RejectsInvalidInputsAndObservationTimes) {
    const double inf = std::numeric_limits<double>::infinity(),
                 nan = std::numeric_limits<double>::quiet_NaN();
    for (auto rates : {cf::CocultureRates{-1, 1, 1, 1},
                       {1, 0, 1, 1},
                       {1, -1, 1, 1},
                       {1, 1, -1, 1},
                       {1, 1, 1, -1},
                       {inf, 1, 1, 1},
                       {1, nan, 1, 1}})
        EXPECT_THROW(cf::Coculture(rates, 1, {1}, 0), std::invalid_argument);
    for (double q : {-.1, 1.1, nan})
        EXPECT_THROW(cf::Coculture({1, 1, 1, 1}, 1, {q}, 0), std::invalid_argument);
    cf::Coculture c({1, 1, 1, 1}, 1, {1}, 0);
    c.advance_to(1);
    for (double t : {0., inf, nan})
        EXPECT_THROW(c.advance_to(t), std::invalid_argument);
}
TEST(Coculture, EmptyPopulationsAndZeroEncounterHaveNoEvents) {
    cf::Coculture no_e({1, 1, 1, 1}, 0, {1}, 0), no_t({1, 1, 1, 1}, 3, {}, 0),
        zero({0, 1, 1, 1}, 3, {1, 1}, 0);
    for (auto* c : {&no_e, &no_t, &zero}) {
        c->advance_to(10);
        EXPECT_TRUE(c->events().empty());
    }
    for (auto b : no_t.budgets())
        EXPECT_DOUBLE_EQ(b.free_min, 10);
    EXPECT_TRUE(no_e.targets()[0].alive);
}
TEST(Coculture, NullTargetsOccupyPairsAndCannotBeKilled) {
    cf::Coculture c({5, 1, 4, 1}, 4, {0, 0, 0}, 42);
    c.advance_to(20);
    ASSERT_GT(c.events().size(), 5u);
    for (auto event : c.events())
        EXPECT_NE(event.type, cf::PairEventType::killing);
    double contact = 0;
    for (auto b : c.budgets())
        contact += b.engaged_min;
    EXPECT_GT(contact, 0);
    for (auto t : c.targets())
        EXPECT_TRUE(t.alive);
}
TEST(Coculture, EventReplayProvesExclusivityConservationAndIrreversibleDeath) {
    cf::Coculture c({4, 1, 1, 2}, 5, {0, .1, .5, 1, 1, 0, 1}, 18);
    c.advance_to(30);
    std::vector<std::size_t> ep(5, cf::no_partner), tp(7, cf::no_partner);
    std::vector<bool> alive(7, true);
    double previous = 0;
    for (auto event : c.events()) {
        EXPECT_GT(event.time_min, previous);
        previous = event.time_min;
        const auto e = event.effector, t = event.target;
        ASSERT_LT(e, 5u);
        ASSERT_LT(t, 7u);
        ASSERT_TRUE(alive[t]);
        if (event.type == cf::PairEventType::encounter) {
            ASSERT_EQ(ep[e], cf::no_partner);
            ASSERT_EQ(tp[t], cf::no_partner);
            ep[e] = t;
            tp[t] = e;
        } else {
            ASSERT_EQ(ep[e], t);
            ASSERT_EQ(tp[t], e);
            ep[e] = tp[t] = cf::no_partner;
            if (event.type == cf::PairEventType::killing)
                alive[t] = false;
        }
    }
    EXPECT_EQ(ep, c.partners());
    for (std::size_t t = 0; t < 7; ++t) {
        EXPECT_EQ(alive[t], c.targets()[t].alive);
        EXPECT_EQ(tp[t], c.targets()[t].effector);
    }
    EXPECT_TRUE(c.targets()[0].alive);
    EXPECT_TRUE(c.targets()[5].alive);
    for (auto b : c.budgets())
        EXPECT_NEAR(b.free_min + b.engaged_min, 30, 1e-12);
}
TEST(Coculture, TrappedNullPairsConsumeFiniteEffectorCapacity) {
    cf::Coculture c({10, 1, 0, 0}, 2, {0, 0, 0, 0}, 6);
    c.advance_to(100);
    ASSERT_EQ(c.events().size(), 2u);
    EXPECT_EQ(std::count(c.partners().begin(), c.partners().end(), cf::no_partner), 0);
    for (auto b : c.budgets())
        EXPECT_GT(b.engaged_min, 90);
}
TEST(Coculture, OutputCadencePreservesFullPopulationEventHistory) {
    cf::Coculture whole({2, 1, .2, 1}, 3, {0, .2, .5, 1}, 55),
        split({2, 1, .2, 1}, 3, {0, .2, .5, 1}, 55);
    whole.advance_to(20);
    for (int i = 0; i <= 200; ++i)
        split.advance_to(i * .1);
    ASSERT_EQ(whole.events().size(), split.events().size());
    for (std::size_t i = 0; i < whole.events().size(); ++i) {
        const auto a = whole.events()[i], b = split.events()[i];
        EXPECT_DOUBLE_EQ(a.time_min, b.time_min);
        EXPECT_EQ(a.type, b.type);
        EXPECT_EQ(a.effector, b.effector);
        EXPECT_EQ(a.target, b.target);
    }
    EXPECT_EQ(whole.partners(), split.partners());
    for (std::size_t e = 0; e < 3; ++e)
        EXPECT_NEAR(whole.budgets()[e].engaged_min, split.budgets()[e].engaged_min, 1e-12);
}
TEST(Coculture, FirstEncounterHasPopulationScalingAndUniformPairSelection) {
    constexpr int n = 16000;
    constexpr double beta = .3, volume = 2, t = .4;
    int none = 0;
    std::array<int, 6> pairs{};
    for (int seed = 0; seed < n; ++seed) {
        cf::Coculture c({beta, volume, 0, 0}, 2, {1, 1, 1}, seed);
        c.advance_to(t);
        if (c.events().empty())
            ++none;
        else {
            auto e = c.events()[0];
            ++pairs[3 * e.effector + e.target];
        }
    }
    const double p = std::exp(-beta / volume * 2 * 3 * t);
    EXPECT_NEAR(double(none) / n, p, 6 * std::sqrt(p * (1 - p) / n) + .002);
    const double each = (1 - p) / 6;
    for (int count : pairs)
        EXPECT_NEAR(double(count) / n, each, 6 * std::sqrt(each * (1 - each) / n) + .002);
}
TEST(Coculture, SinglePairReductionMatchesVerifiedPairKernelDistribution) {
    constexpr int n = 20000;
    int population = 0, pair = 0;
    for (int seed = 0; seed < n; ++seed) {
        cf::Coculture c({2, 1, 1.6, .7}, 1, {.25}, seed);
        cf::CoculturePair p({2, 1.6, .25, .7}, seed);
        c.advance_to(3);
        p.advance_to(3);
        population += !c.targets()[0].alive;
        pair += p.state() == cf::PairState::killed;
    }
    // The samplers consume different draw sequences; compare their distributions.
    EXPECT_NEAR(double(population - pair) / n, 0, 6 * std::sqrt(.5 / n) + .002);
}
TEST(Coculture, HeterogeneousTwoTargetSystemMatchesIndependentMasterEquation) {
    struct State {
        int mask, bound;
    };
    std::vector<State> states;
    for (int mask = 0; mask < 4; ++mask)
        for (int b = -1; b < 2; ++b)
            if (b == -1 || (mask & (1 << b)))
                states.push_back({mask, b});
    const auto index = [&](int m, int b) {
        for (std::size_t i = 0; i < states.size(); ++i)
            if (states[i].mask == m && states[i].bound == b)
                return i;
        throw std::logic_error("Invalid state");
    };
    std::vector<double> p(states.size());
    p[index(3, -1)] = 1;
    const auto rhs = [&](const std::vector<double>& x) {
        std::vector<double> dx(x.size());
        const auto transfer = [&](std::size_t i, std::size_t j, double rate) {
            dx[i] -= rate * x[i];
            dx[j] += rate * x[i];
        };
        for (std::size_t i = 0; i < states.size(); ++i) {
            auto s = states[i];
            if (s.bound == -1) {
                for (int t = 0; t < 2; ++t)
                    if (s.mask & (1 << t))
                        transfer(i, index(s.mask, t), .8);
            } else {
                transfer(i, index(s.mask, -1), .7);
                transfer(i, index(s.mask & ~(1 << s.bound), -1), s.bound == 1 ? .6 : 0);
            }
        }
        return dx;
    };
    const auto add = [](auto x, const auto& v, double scale) {
        for (std::size_t j = 0; j < x.size(); ++j)
            x[j] += scale * v[j];
        return x;
    };
    constexpr double dt = .001;
    for (int i = 0; i < 3000; ++i) {
        auto a = rhs(p), b = rhs(add(p, a, dt / 2)), c = rhs(add(p, b, dt / 2)),
             d = rhs(add(p, c, dt));
        for (std::size_t j = 0; j < p.size(); ++j)
            p[j] += dt * (a[j] + 2 * b[j] + 2 * c[j] + d[j]) / 6;
    }
    constexpr int n = 20000;
    std::vector<int> counts(states.size());
    for (int seed = 0; seed < n; ++seed) {
        cf::Coculture c({.8, 1, 1.2, .7}, 1, {0, .5}, 30000 + seed);
        c.advance_to(3);
        int mask = (c.targets()[0].alive ? 1 : 0) + (c.targets()[1].alive ? 2 : 0);
        ++counts[index(mask, c.partners()[0] == cf::no_partner ? -1 : int(c.partners()[0]))];
    }
    for (std::size_t j = 0; j < p.size(); ++j)
        EXPECT_NEAR(double(counts[j]) / n, p[j],
                    6 * std::sqrt(std::max(0., p[j] * (1 - p[j])) / n) + .002);
}

TEST(Coculture, KillingReleasesEffectorForSerialKillingAndLeavesNoDanglingPartners) {
    cf::Coculture c({10, 1, 10, 0}, 1, {1, 1, 1}, 123);
    c.advance_to(100);
    ASSERT_EQ(c.events().size(), 6u);
    for (auto target : c.targets()) {
        EXPECT_FALSE(target.alive);
        EXPECT_EQ(target.effector, cf::no_partner);
    }
    EXPECT_EQ(c.partners()[0], cf::no_partner);
    const auto count = c.events().size();
    c.advance_to(200);
    EXPECT_EQ(c.events().size(), count);
    EXPECT_NEAR(c.budgets()[0].free_min + c.budgets()[0].engaged_min, 200, 1e-12);
}
TEST(Coculture, ExactObservationBoundaryAppliesEventOnce) {
    cf::Coculture reference({1, 1, 0, 0}, 1, {1}, 11);
    reference.advance_to(100);
    ASSERT_EQ(reference.events().size(), 1u);
    const auto time = reference.events()[0].time_min;
    cf::Coculture c({1, 1, 0, 0}, 1, {1}, 11);
    c.advance_to(time);
    c.advance_to(time);
    ASSERT_EQ(c.events().size(), 1u);
    EXPECT_EQ(c.partners()[0], 0u);
    EXPECT_DOUBLE_EQ(c.budgets()[0].free_min, time);
}
