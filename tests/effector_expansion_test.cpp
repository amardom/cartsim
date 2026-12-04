#include "cartffront/coculture.hpp"
#include "cartffront/coculture_run.hpp"
#include <gtest/gtest.h>
#include <algorithm>
#include <cmath>
#include <limits>
namespace cf = cartffront;
TEST(EffectorExpansion, ZeroDefaultPreservesEveryLegacyEventAndBudget) {
    cf::Coculture a({2, 1, 1, 1, .1, .2}, 3, {0, .5, 1}, 12),
        b({2, 1, 1, 1, .1, .2, 0}, 3, {0, .5, 1}, 12);
    a.advance_to(20);
    b.advance_to(20);
    ASSERT_EQ(a.events().size(), b.events().size());
    for (std::size_t i = 0; i < a.events().size(); ++i) {
        auto x = a.events()[i], y = b.events()[i];
        EXPECT_DOUBLE_EQ(x.time_min, y.time_min);
        EXPECT_EQ(x.type, y.type);
        EXPECT_EQ(x.effector, y.effector);
        EXPECT_EQ(x.target, y.target);
        EXPECT_EQ(x.child, y.child);
    }
    for (std::size_t i = 0; i < 3; ++i) {
        EXPECT_DOUBLE_EQ(a.budgets()[i].free_min, b.budgets()[i].free_min);
        EXPECT_DOUBLE_EQ(a.budgets()[i].engaged_min, b.budgets()[i].engaged_min);
        EXPECT_DOUBLE_EQ(a.budgets()[i].lost_min, b.budgets()[i].lost_min);
    }
}
TEST(EffectorExpansion, PureBirthMatchesYuleMeanAndVariance) {
    constexpr int n = 10000;
    double sum = 0, square = 0;
    for (int seed = 0; seed < n; ++seed) {
        cf::Coculture c({0, 1, 0, 0, 0, 0, std::log(2.)}, 3, {}, seed);
        c.advance_to(1);
        double value = c.partners().size();
        sum += value;
        square += value * value;
    }
    const double mean = sum / n, var = square / n - mean * mean;
    EXPECT_NEAR(mean, 6, 6 * std::sqrt(6. / n));
    // Yule N0=3,p=.5: central fourth moment=186.
    EXPECT_NEAR(var, 6, 6 * std::sqrt(150. / n));
}
TEST(EffectorExpansion, CriticalBirthDeathMatchesMeanVarianceAndExtinction) {
    constexpr int n = 12000;
    double sum = 0, square = 0;
    int extinct = 0;
    for (int seed = 0; seed < n; ++seed) {
        cf::Coculture c({0, 1, 0, 0, 0, .5, .5}, 4, {}, seed);
        c.advance_to(1);
        double value = std::count(c.living_effectors().begin(), c.living_effectors().end(), true);
        sum += value;
        square += value * value;
        if (value == 0)
            ++extinct;
    }
    const double mean = sum / n, var = square / n - mean * mean, p = std::pow(1. / 3, 4);
    EXPECT_NEAR(mean, 4, 6 * std::sqrt(4. / n));
    // Critical branching: Var=2*N0*lambda*t=4; central fourth moment=64.
    EXPECT_NEAR(var, 4, 6 * std::sqrt(48. / n));
    EXPECT_NEAR(double(extinct) / n, p, 6 * std::sqrt(p * (1 - p) / n));
}
TEST(EffectorExpansion, OccupiedParentKeepsTargetAndDaughtersStartFree) {
    cf::Coculture c({1000, 1, 0, 0, 0, 0, 1}, 1, {1}, 12);
    c.advance_to(2);
    ASSERT_GT(c.partners().size(), 1u);
    ASSERT_EQ(c.partners()[0], 0u);
    EXPECT_EQ(c.targets()[0].effector, 0u);
    for (std::size_t j = 1; j < c.partners().size(); ++j) {
        EXPECT_EQ(c.partners()[j], cf::no_partner);
        EXPECT_TRUE(c.living_effectors()[j]);
        EXPECT_LT(c.effector_lineages()[j].parent, j);
        EXPECT_EQ(c.effector_lineages()[j].founder, 0u);
        EXPECT_GT(c.effector_lineages()[j].birth_min, 0.);
    }
}
TEST(EffectorExpansion, CadencePreservesEventsAndBornEffectorPersonTime) {
    cf::Coculture a({2, 1, 1, 1, .1, .1, .2}, 3, {0, .5, 1}, 7300),
        b({2, 1, 1, 1, .1, .1, .2}, 3, {0, .5, 1}, 7300);
    a.advance_to(10);
    for (int i = 0; i <= 100; ++i)
        b.advance_to(i * .1);
    ASSERT_EQ(a.events().size(), b.events().size());
    for (std::size_t i = 0; i < a.events().size(); ++i) {
        auto x = a.events()[i], y = b.events()[i];
        EXPECT_DOUBLE_EQ(x.time_min, y.time_min);
        EXPECT_EQ(x.type, y.type);
        EXPECT_EQ(x.target, y.target);
        EXPECT_EQ(x.effector, y.effector);
        EXPECT_EQ(x.child, y.child);
    }
    ASSERT_GT(a.partners().size(), 3u);
    for (std::size_t j = 0; j < a.partners().size(); ++j) {
        const auto x = a.budgets()[j], y = b.budgets()[j];
        EXPECT_NEAR(x.free_min + x.engaged_min + x.lost_min,
                    10 - a.effector_lineages()[j].birth_min, 1e-11);
        EXPECT_NEAR(x.free_min, y.free_min, 1e-11);
        EXPECT_NEAR(x.engaged_min, y.engaged_min, 1e-11);
        EXPECT_NEAR(x.lost_min, y.lost_min, 1e-11);
    }
}
TEST(EffectorExpansion, LostEffectorsNeverDivideAndEmptyPopulationIsAbsorbing) {
    cf::Coculture c({0, 1, 0, 0, 0, 1, 1}, 1, {}, 42);
    c.advance_to(10);
    std::vector<bool> alive(1, true);
    for (const auto& event : c.events()) {
        ASSERT_LT(event.effector, alive.size());
        ASSERT_TRUE(alive[event.effector]);
        if (event.type == cf::PairEventType::effector_loss)
            alive[event.effector] = false;
        else {
            ASSERT_EQ(event.type, cf::PairEventType::effector_division);
            EXPECT_EQ(event.child, alive.size());
            alive.push_back(true);
        }
    }
    cf::Coculture empty({0, 1, 0, 0, 0, 1, 1}, 0, {}, 42);
    empty.advance_to(100);
    EXPECT_TRUE(empty.events().empty());
    EXPECT_TRUE(empty.partners().empty());
}
TEST(EffectorExpansion, ResourceCapFailsWithoutPublishingAnExtraDaughter) {
    cf::Coculture c({0, 1, 0, 0, 0, 0, 10}, 1, {}, 42, 100, 1);
    EXPECT_THROW(c.advance_to(1), std::runtime_error);
    EXPECT_EQ(c.partners().size(), 1u);
    EXPECT_EQ(c.effector_lineages().size(), 1u);
    EXPECT_TRUE(c.events().empty());
    EXPECT_THROW(cf::Coculture({0, 1, 0, 0, 0, 0, -1}, 1, {}, 42), std::invalid_argument);
    EXPECT_THROW(
        cf::Coculture({0, 1, 0, 0, 0, 0, std::numeric_limits<double>::quiet_NaN()}, 1, {}, 42),
        std::invalid_argument);
    EXPECT_THROW(cf::Coculture({0, 1, 0, 0, 0, 0, 1}, 2, {}, 42, 100, 1), std::invalid_argument);
}
TEST(EffectorExpansion, RunnerParsesAndValidatesNewOptions) {
    auto c =
        cf::parse_coculture_run({"out", "--effector-division", ".1", "--max-effectors", "1000"});
    EXPECT_DOUBLE_EQ(c.rates.effector_division_per_min, .1);
    EXPECT_EQ(c.max_effectors, 1000u);
    EXPECT_THROW(cf::parse_coculture_run({"out", "--effector-division", "-1"}),
                 std::invalid_argument);
    EXPECT_THROW(cf::parse_coculture_run({"out", "--max-effectors", "0"}), std::invalid_argument);
}
