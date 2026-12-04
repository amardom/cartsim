#include "cartffront/coculture.hpp"
#include "cartffront/coculture_run.hpp"
#include <gtest/gtest.h>
#include <cmath>
#include <limits>
namespace cf = cartffront;
namespace {
void same_events(const cf::Coculture& a, const cf::Coculture& b) {
    ASSERT_EQ(a.events().size(), b.events().size());
    for (std::size_t i = 0; i < a.events().size(); ++i) {
        const auto x = a.events()[i], y = b.events()[i];
        EXPECT_DOUBLE_EQ(x.time_min, y.time_min);
        EXPECT_EQ(x.type, y.type);
        EXPECT_EQ(x.effector, y.effector);
        EXPECT_EQ(x.target, y.target);
        EXPECT_EQ(x.child, y.child);
    }
}
}
TEST(TargetChallenge, EmptyBatchIsAnExactPendingClockNoOp) {
    cf::Coculture a({2, 1, 1, 1, .05, .1, .1}, 2, {.5, 1}, 42);
    a.advance_to(1.25);
    auto b = a;
    EXPECT_EQ(a.add_targets({}), a.targets().size());
    a.advance_to(10);
    b.advance_to(10);
    same_events(a, b);
}
TEST(TargetChallenge, RejectedBatchPreservesStateAndRandomStream) {
    cf::Coculture a({2, 1, 1, 1}, 1, {1}, 42, 2);
    a.advance_to(.2);
    auto b = a;
    const auto before = a.events().size();
    const std::vector<double> invalid{1, std::numeric_limits<double>::quiet_NaN()}, too_many{1, 1};
    EXPECT_THROW(a.add_targets(invalid), std::invalid_argument);
    EXPECT_THROW(a.add_targets(too_many), std::runtime_error);
    EXPECT_EQ(a.targets().size(), 1u);
    EXPECT_EQ(a.events().size(), before);
    a.advance_to(5);
    b.advance_to(5);
    same_events(a, b);
}
TEST(TargetChallenge, ExistingEffectorContactAndBudgetsAreRetained) {
    cf::Coculture c({1000, 1, 0, 0}, 1, {1}, 12);
    c.advance_to(1);
    ASSERT_EQ(c.partners()[0], 0u);
    const auto before = c.budgets()[0];
    const auto first = c.add_targets(std::vector<double>{.5, 1});
    EXPECT_EQ(first, 1u);
    EXPECT_EQ(c.partners().size(), 1u);
    EXPECT_EQ(c.partners()[0], 0u);
    EXPECT_DOUBLE_EQ(c.budgets()[0].free_min, before.free_min);
    EXPECT_DOUBLE_EQ(c.budgets()[0].engaged_min, before.engaged_min);
    for (std::size_t j = 1; j < 3; ++j) {
        EXPECT_TRUE(c.targets()[j].alive);
        EXPECT_EQ(c.targets()[j].effector, cf::no_partner);
        EXPECT_EQ(c.targets()[j].parent, cf::no_partner);
        EXPECT_EQ(c.targets()[j].founder, j);
        EXPECT_EQ(c.targets()[j].cohort, 1u);
        EXPECT_DOUBLE_EQ(c.targets()[j].birth_min, 1.);
    }
    c.advance_to(1.5);
    EXPECT_EQ(c.partners()[0], 0u);
    EXPECT_NEAR(c.budgets()[0].engaged_min - before.engaged_min, .5, 1e-12);
}
TEST(TargetChallenge, NewTargetReactivatesAnInfinitePendingClockWithAnalyticEncounterLaw) {
    constexpr int n = 5000;
    int encountered = 0;
    for (int seed = 0; seed < n; ++seed) {
        cf::Coculture c({2, 1, 0, 0}, 1, {}, seed);
        c.advance_to(2);
        c.add_targets(std::vector<double>{1});
        c.advance_to(3);
        for (const auto& e : c.events())
            if (e.type == cf::PairEventType::encounter)
                ++encountered;
    }
    const double p = 1 - std::exp(-2.);
    EXPECT_NEAR(double(encountered) / n, p, 6 * std::sqrt(p * (1 - p) / n));
}
TEST(TargetChallenge, CohortsAndFoundersAreInheritedByDescendants) {
    cf::Coculture c({0, 1, 0, 0, 1}, 0, {1}, 7300);
    c.advance_to(1);
    const auto first = c.add_targets(std::vector<double>{.25, .25});
    c.advance_to(4);
    bool descendant = false;
    for (std::size_t t = 0; t < c.targets().size(); ++t) {
        const auto cell = c.targets()[t];
        if (cell.parent != cf::no_partner) {
            const auto p = c.targets()[cell.parent];
            EXPECT_EQ(cell.cohort, p.cohort);
            EXPECT_EQ(cell.founder, p.founder);
            if (cell.cohort == 1)
                descendant = true;
        }
        if (cell.cohort == 1) {
            EXPECT_GE(cell.founder, first);
            EXPECT_LT(cell.founder, first + 2);
            EXPECT_DOUBLE_EQ(cell.recognition, .25);
        }
    }
    EXPECT_TRUE(descendant);
}
TEST(TargetChallenge, OutputCadenceDoesNotChangeTheInterventionOrLaterPath) {
    cf::Coculture a({2, 1, 1, 1, .1, .05, .1}, 2, {.5, 1}, 7300), b = a;
    a.advance_to(2.25);
    a.add_targets(std::vector<double>{0, .5, 1});
    a.advance_to(8);
    for (int i = 0; i <= 22; ++i)
        b.advance_to(i * .1);
    b.advance_to(2.25);
    b.add_targets(std::vector<double>{0, .5, 1});
    for (int i = 23; i <= 80; ++i)
        b.advance_to(i * .1);
    same_events(a, b);
}
TEST(TargetChallenge, EndogenousEventAtBoundaryPrecedesExternalAddition) {
    cf::Coculture probe({1, 1, 0, 0}, 1, {1}, 42);
    probe.advance_to(100);
    ASSERT_EQ(probe.events().size(), 1u);
    const double when = probe.events()[0].time_min;
    cf::Coculture c({1, 1, 0, 0}, 1, {1}, 42);
    c.advance_to(when);
    c.add_targets(std::vector<double>{1});
    ASSERT_EQ(c.events().size(), 2u);
    EXPECT_EQ(c.events()[0].type, cf::PairEventType::encounter);
    EXPECT_EQ(c.events()[1].type, cf::PairEventType::target_addition);
    EXPECT_DOUBLE_EQ(c.events()[0].time_min, c.events()[1].time_min);
    EXPECT_EQ(c.partners()[0], 0u);
}
TEST(TargetChallenge, RunnerRejectsInvalidProtocolBeforeCreatingOutput) {
    const auto c =
        cf::parse_coculture_run({"out", "--duration", "10", "--challenge-at", "3",
                                 "--challenge-targets", "20", "--challenge-recognition", ".5"});
    ASSERT_TRUE(c.challenge_at_min);
    EXPECT_DOUBLE_EQ(*c.challenge_at_min, 3);
    EXPECT_EQ(c.challenge_targets, 20u);
    EXPECT_THROW(
        cf::parse_coculture_run({"out", "--challenge-at", "0", "--challenge-targets", "1"}),
        std::invalid_argument);
    EXPECT_THROW(cf::parse_coculture_run({"out", "--duration", "10", "--challenge-at", "10",
                                          "--challenge-targets", "1"}),
                 std::invalid_argument);
    EXPECT_THROW(cf::parse_coculture_run({"out", "--challenge-targets", "1"}),
                 std::invalid_argument);
    EXPECT_THROW(
        cf::parse_coculture_run({"out", "--challenge-at", "1", "--challenge-targets", "0"}),
        std::invalid_argument);
}

TEST(TargetChallenge, NoninteractingAdditionPreservesTheEffectorBirthLossPath) {
    cf::Coculture a({0, 1, 0, 0, 0, .2, .3}, 3, {}, 7300);
    a.advance_to(1.25);
    auto b = a;
    a.add_targets(std::vector<double>{1, 1});
    a.advance_to(8);
    b.advance_to(8);
    std::vector<cf::CocultureEvent> filtered;
    for (auto e : a.events())
        if (e.type != cf::PairEventType::target_addition)
            filtered.push_back(e);
    ASSERT_EQ(filtered.size(), b.events().size());
    for (std::size_t i = 0; i < filtered.size(); ++i) {
        auto x = filtered[i], y = b.events()[i];
        EXPECT_DOUBLE_EQ(x.time_min, y.time_min);
        EXPECT_EQ(x.type, y.type);
        EXPECT_EQ(x.effector, y.effector);
        EXPECT_EQ(x.child, y.child);
    }
}
