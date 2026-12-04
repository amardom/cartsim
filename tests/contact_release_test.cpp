#include "cartffront/attack.hpp"
#include <gtest/gtest.h>
#include <cmath>
#include <limits>
#include <stdexcept>
#include <vector>
namespace cf = cartffront;

TEST(ContactRelease, CompetingRisksMatchAnalyticEventProbabilities) {
    constexpr int n = 5000;
    int kills = 0, releases = 0, none = 0;
    for (int i = 0; i < n; ++i) {
        cf::AttackClock attack(1, 2026, i);
        cf::ContactRelease release(1, .5, 2026, i);
        const auto x = cf::compete_contact(attack, release, 1);
        EXPECT_GE(x.elapsed_minutes, 0);
        EXPECT_LE(x.elapsed_minutes, 1);
        if (x.event == cf::ContactEvent::kill)
            ++kills;
        else if (x.event == cf::ContactEvent::release)
            ++releases;
        else
            ++none;
    }
    const double p = .5 * (1 - std::exp(-2.0)), q = std::exp(-2.0);
    EXPECT_NEAR(double(kills) / n, p, 6 * std::sqrt(p * (1 - p) / n));
    EXPECT_NEAR(double(releases) / n, p, 6 * std::sqrt(p * (1 - p) / n));
    EXPECT_NEAR(double(none) / n, q, 6 * std::sqrt(q * (1 - q) / n));
}
TEST(ContactRelease, FirstEventTimingDoesNotDependOnContactPartition) {
    cf::AttackClock coarse(1, 42, 1), fine = coarse;
    cf::ContactRelease a(1, .5, 42, 1), b = a;
    const auto expected = cf::compete_contact(coarse, a, 100);
    ASSERT_NE(expected.event, cf::ContactEvent::none);
    double elapsed = 0;
    for (int i = 0; i < 10000; ++i) {
        const auto x = cf::compete_contact(fine, b, .01);
        if (x.event != cf::ContactEvent::none) {
            EXPECT_EQ(x.event, expected.event);
            EXPECT_NEAR(elapsed + x.elapsed_minutes, expected.elapsed_minutes, 1e-11);
            return;
        }
        elapsed += .01;
    }
    FAIL() << "No event observed";
}
TEST(ContactRelease, ReleaseStreamIsIndependentOfAttackStream) {
    cf::AttackClock a(1, 42, 1);
    cf::ContactRelease b(1, .5, 42, 1);
    const auto x = cf::compete_contact(a, b, 100);
    EXPECT_NE(x.event, cf::ContactEvent::none);
    cf::AttackClock attack(1, 42, 1), release(1, 42, 1, 0x52454c53u);
    EXPECT_NE(attack.time_to_event(), release.time_to_event());
}
TEST(ContactRelease, CooldownDisablesAttackAndPreventsImmediateRebinding) {
    std::vector<cf::TumorCell> tumor{cf::TumorCell({{}, 5}, {2, 4})};
    std::vector<cf::MotileCell> cart{cf::MotileCell({-8, 0, 0}, 0, 2, 42, 1)};
    std::vector<cf::AttackClock> attack{cf::AttackClock(0, 42, 1)};
    std::vector<cf::ContactRelease> release{cf::ContactRelease(1000, 10, 42, 1)};
    std::vector<cf::CellTelemetry> stats(1);
    cf::advance_combat_step(tumor, cart, attack, 3, 1, stats, 50, true, release);
    EXPECT_EQ(stats[0].detachments, 1u);
    EXPECT_GT(stats[0].idle_minutes, .95);
    EXPECT_LT(stats[0].live_contact_minutes, .05);
    EXPECT_NEAR(stats[0].accounted_minutes(), 1, 1e-12);
    cf::advance_combat_step(tumor, cart, attack, 3, .5, stats, 50, true, release);
    EXPECT_EQ(stats[0].detachments, 1u);
    EXPECT_NEAR(stats[0].accounted_minutes(), 1.5, 1e-12);
    EXPECT_EQ(tumor[0].state(), cf::TumorState::alive);
}
TEST(ContactRelease, ZeroDetachRatePreservesOriginalDynamicsExactly) {
    const auto geometry = cf::make_spheroid(15, 5);
    std::vector<cf::TumorCell> a;
    for (auto s : geometry)
        a.emplace_back(s, cf::ClearanceLaw{.2, .4});
    auto b = a;
    std::vector<cf::MotileCell> ca{cf::MotileCell({-18, 0, 0}, 6, 2, 42, 1)}, cb = ca;
    std::vector<cf::AttackClock> aa{cf::AttackClock(4, 42, 1)}, ab = aa;
    std::vector<cf::ContactRelease> release{cf::ContactRelease(0, .5, 42, 1)};
    std::vector<cf::CellTelemetry> sa(1), sb(1);
    for (int step = 0; step < 800; ++step) {
        cf::advance_combat_step(a, ca, aa, 3, .025, sa, 15, true);
        cf::advance_combat_step(b, cb, ab, 3, .025, sb, 15, true, release);
        EXPECT_DOUBLE_EQ(cf::distance(ca[0].position(), cb[0].position()), 0);
        for (std::size_t j = 0; j < a.size(); ++j)
            EXPECT_EQ(a[j].state(), b[j].state());
    }
    EXPECT_DOUBLE_EQ(sa[0].live_contact_minutes, sb[0].live_contact_minutes);
    EXPECT_EQ(sb[0].detachments, 0u);
}
TEST(ContactRelease, InstrumentationDoesNotPerturbDetachingDynamics) {
    std::vector<cf::TumorCell> a{cf::TumorCell({{}, 5}, {2, 4})}, b = a;
    std::vector<cf::MotileCell> ca{cf::MotileCell({-8, 0, 0}, 6, 2, 42, 1)}, cb = ca;
    std::vector<cf::AttackClock> aa{cf::AttackClock(1, 42, 1)}, ab = aa;
    std::vector<cf::ContactRelease> ra{cf::ContactRelease(2, .5, 42, 1)}, rb = ra;
    std::vector<cf::CellTelemetry> stats(1);
    for (int i = 0; i < 400; ++i) {
        cf::advance_combat_step(a, ca, aa, 3, .025, {}, 50, true, ra);
        cf::advance_combat_step(b, cb, ab, 3, .025, stats, 50, true, rb);
    }
    EXPECT_DOUBLE_EQ(cf::distance(ca[0].position(), cb[0].position()), 0);
    EXPECT_EQ(a[0].state(), b[0].state());
    EXPECT_NEAR(stats[0].accounted_minutes(), 10, 1e-10);
    EXPECT_DOUBLE_EQ(ra[0].cooldown(), rb[0].cooldown());
}
TEST(ContactRelease, ReorientationAfterReleaseIsReproducibleAndUnitLength) {
    cf::MotileCell a({}, 6, 2, 42, 1), b = a;
    const auto before = a.direction();
    a.reorient_after_release();
    b.reorient_after_release();
    EXPECT_DOUBLE_EQ(cf::distance(a.direction(), b.direction()), 0);
    EXPECT_NEAR(cf::distance(a.direction(), {}), 1, 1e-14);
    EXPECT_GT(cf::distance(a.direction(), before), 1e-6);
}
TEST(ContactRelease, RejectsInvalidRatesDurationsAndCooldownExposure) {
    EXPECT_THROW(cf::ContactRelease(-1, .5, 0, 0), std::invalid_argument);
    EXPECT_THROW(cf::ContactRelease(1, 0, 0, 0), std::invalid_argument);
    EXPECT_THROW(cf::ContactRelease(1, std::numeric_limits<double>::infinity(), 0, 0),
                 std::invalid_argument);
    cf::AttackClock off(0, 42, 1);
    cf::ContactRelease r(1000, 1, 42, 1);
    EXPECT_EQ(cf::compete_contact(off, r, 1).event, cf::ContactEvent::release);
    EXPECT_THROW(cf::compete_contact(off, r, .1), std::invalid_argument);
    EXPECT_THROW(r.elapse_cooldown(-1), std::invalid_argument);
    r.elapse_cooldown(1);
    EXPECT_DOUBLE_EQ(r.cooldown(), 0);
}
