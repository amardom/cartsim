#include "cartffront/attack.hpp"
#include "cartffront/contact.hpp"
#include "cartffront/run_config.hpp"
#include <gtest/gtest.h>
#include <array>
#include <cmath>
#include <limits>
#include <stdexcept>
#include <vector>
namespace cf = cartffront;
using namespace std::literals;

TEST(Recognition, RejectsCoefficientsOutsideFiniteUnitInterval) {
    for (double q : {-1.0, 1.001, std::numeric_limits<double>::infinity(),
                     std::numeric_limits<double>::quiet_NaN()}) {
        EXPECT_THROW(cf::TumorCell((cf::Sphere{{}, 5}), (cf::ClearanceLaw{2, 4}), q),
                     std::invalid_argument);
        cf::AttackClock attack(1, 42, 1);
        EXPECT_THROW((void)attack.time_to_event(q), std::invalid_argument);
        EXPECT_THROW(attack.expose(1, q), std::invalid_argument);
    }
    EXPECT_DOUBLE_EQ(cf::TumorCell((cf::Sphere{{}, 5}), (cf::ClearanceLaw{2, 4})).recognition(), 1);
}

TEST(Recognition, NullContactPausesExposureAndRandomStream) {
    cf::AttackClock paused(1, 42, 1), untouched = paused;
    EXPECT_TRUE(std::isinf(paused.time_to_event(0)));
    EXPECT_FALSE(paused.expose(1e100, 0));
    EXPECT_DOUBLE_EQ(paused.time_to_event(), untouched.time_to_event());
    for (int i = 0; i < 8; ++i) {
        const auto a = paused.expose(100), b = untouched.expose(100);
        ASSERT_TRUE(a);
        ASSERT_TRUE(b);
        EXPECT_DOUBLE_EQ(*a, *b);
    }
}

TEST(Recognition, ConstantCoefficientRescalesPhysicalEventTime) {
    for (int seed = 1000; seed < 1100; ++seed) {
        cf::AttackClock reference(1, seed, 1), scaled = reference;
        const auto a = reference.expose(1e6), b = scaled.expose(1e6, .25);
        ASSERT_TRUE(a);
        ASSERT_TRUE(b);
        EXPECT_DOUBLE_EQ(*b, 4 * (*a));
    }
}

TEST(Recognition, TargetSwitchUsesIntegratedHazardNotPhysicalContactSum) {
    cf::AttackClock attack(1, 42, 1);
    const double initial = attack.time_to_event();
    EXPECT_FALSE(attack.expose(initial * .25, .5));
    EXPECT_FALSE(attack.expose(1000, 0));
    const auto event = attack.expose(1000, 1);
    ASSERT_TRUE(event);
    EXPECT_NEAR(*event, initial * .875, 1e-13);
}

TEST(Recognition, FractionalContactPartitionPreservesCompetingEventTime) {
    for (int seed = 0; seed < 100; ++seed) {
        cf::AttackClock coarse(2, seed, 1), fine = coarse;
        cf::ContactRelease a(.5, .5, seed, 1), b = a;
        const auto expected = cf::compete_contact(coarse, a, 100, .3);
        ASSERT_NE(expected.event, cf::ContactEvent::none);
        double elapsed = 0;
        bool reached = false;
        for (int step = 0; step < 10000; ++step) {
            const auto outcome = cf::compete_contact(fine, b, .01, .3);
            if (outcome.event != cf::ContactEvent::none) {
                EXPECT_EQ(outcome.event, expected.event);
                EXPECT_NEAR(elapsed + outcome.elapsed_minutes, expected.elapsed_minutes, 1e-10);
                reached = true;
                break;
            }
            elapsed += .01;
        }
        EXPECT_TRUE(reached);
    }
}

TEST(Recognition, NullTumorCannotBeKilledAndRetainsExcludedVolume) {
    for (bool release_enabled : {false, true}) {
        std::vector<cf::TumorCell> tumor{cf::TumorCell({{}, 5}, {2, 4}, 0)};
        std::vector<cf::MotileCell> cart{cf::MotileCell({-8, 0, 0}, 0, 2, 42, 1)};
        std::vector<cf::AttackClock> attacks{cf::AttackClock(1e6, 42, 1)};
        std::vector<cf::ContactRelease> releases{
            cf::ContactRelease(release_enabled ? 1 : 0, .5, 42, 1)};
        std::vector<cf::CellTelemetry> stats(1);
        const double initial_wait = attacks[0].time_to_event();
        for (int step = 0; step < 1000; ++step)
            cf::advance_combat_step(tumor, cart, attacks, 3, .1, stats, 50, false, releases);
        EXPECT_EQ(tumor[0].state(), cf::TumorState::alive);
        EXPECT_DOUBLE_EQ(tumor[0].volume_fraction(), 1);
        ASSERT_TRUE(tumor[0].obstacle());
        const std::array obstacles{*tumor[0].obstacle()};
        const auto collision = cf::move_until_contact({-20, 0, 0}, {40, 0, 0}, 3, obstacles);
        EXPECT_TRUE(collision.obstacle_index.has_value());
        EXPECT_DOUBLE_EQ(attacks[0].time_to_event(), initial_wait);
        EXPECT_DOUBLE_EQ(stats[0].live_contact_minutes, 0);
        EXPECT_EQ(stats[0].detachments, 0u);
        EXPECT_NEAR(stats[0].accounted_minutes(), 100, 1e-10);
    }
}

TEST(Recognition, NullContactDoesNotOverrideNormalMotility) {
    std::vector<cf::TumorCell> tumor{cf::TumorCell({{}, 5}, {2, 4}, 0)};
    std::vector<cf::MotileCell> cart{cf::MotileCell({-8, 0, 0}, 6, 2, 42, 1)};
    auto reference = cart;
    const std::array obstacles{*tumor[0].obstacle()};
    std::vector<cf::AttackClock> attacks{cf::AttackClock(1e6, 42, 1)};
    for (int step = 0; step < 100; ++step) {
        cf::advance_combat_step(tumor, cart, attacks, 3, .025);
        reference[0].advance(.025, 3, obstacles);
        EXPECT_DOUBLE_EQ(cf::distance(cart[0].position(), reference[0].position()), 0);
    }
}

TEST(Recognition, MixedTouchingTargetsSelectPositiveRegardlessOfNullOrdering) {
    for (bool null_first : {false, true}) {
        std::vector<cf::TumorCell> tumor{cf::TumorCell({{-5, 0, 0}, 5}, {2, 4}, 0),
                                         cf::TumorCell({{5, 0, 0}, 5}, {2, 4}, 1)};
        if (!null_first)
            std::swap(tumor[0], tumor[1]);
        std::vector<cf::MotileCell> cart{cf::MotileCell({0, std::sqrt(39.0), 0}, 0, 2, 42, 1)};
        std::vector<cf::AttackClock> attacks{cf::AttackClock(1000, 42, 1)};
        cf::advance_combat_step(tumor, cart, attacks, 3, 1);
        for (const auto& cell : tumor)
            EXPECT_EQ(cell.state(),
                      cell.recognition() == 0 ? cf::TumorState::alive : cf::TumorState::dead);
    }
}

TEST(Recognition, PositiveDefaultPreservesSeededDynamicsWithAndWithoutRelease) {
    for (double detach_rate : {0., 1.}) {
        const auto geometry = cf::make_spheroid(15, 5);
        std::vector<cf::TumorCell> a, b;
        for (auto sphere : geometry) {
            a.emplace_back(sphere, cf::ClearanceLaw{.2, .4});
            b.emplace_back(sphere, cf::ClearanceLaw{.2, .4}, 1);
        }
        std::vector<cf::MotileCell> ca{cf::MotileCell({-18, 0, 0}, 6, 2, 42, 1)}, cb = ca;
        std::vector<cf::AttackClock> aa{cf::AttackClock(4, 42, 1)}, ab = aa;
        std::vector<cf::ContactRelease> ra{cf::ContactRelease(detach_rate, .5, 42, 1)}, rb = ra;
        std::vector<cf::CellTelemetry> sa(1), sb(1);
        for (int step = 0; step < 400; ++step) {
            cf::advance_combat_step(a, ca, aa, 3, .025, sa, 15, true, ra);
            cf::advance_combat_step(b, cb, ab, 3, .025, sb, 15, true, rb);
            EXPECT_DOUBLE_EQ(cf::distance(ca[0].position(), cb[0].position()), 0);
            EXPECT_DOUBLE_EQ(aa[0].time_to_event(), ab[0].time_to_event());
            for (std::size_t j = 0; j < a.size(); ++j)
                EXPECT_EQ(a[j].state(), b[j].state());
        }
        EXPECT_DOUBLE_EQ(sa[0].live_contact_minutes, sb[0].live_contact_minutes);
        EXPECT_EQ(sa[0].detachments, sb[0].detachments);
    }
}

TEST(Recognition, FixedContactSurvivalMatchesScaledHazardAtThreeTimeSteps) {
    constexpr int n = 1000;
    int reference = -1;
    for (double dt : {.25, .125, .0625}) {
        int alive = 0;
        for (int seed = 0; seed < n; ++seed) {
            std::vector<cf::TumorCell> tumor{cf::TumorCell({{}, 5}, {2, 4}, .25)};
            std::vector<cf::MotileCell> cart{cf::MotileCell({-8, 0, 0}, 0, 2, seed, 1)};
            std::vector<cf::AttackClock> attacks{cf::AttackClock(2, seed, 1)};
            for (int step = 0; step < int(std::lround(2 / dt)); ++step)
                cf::advance_combat_step(tumor, cart, attacks, 3, dt);
            if (tumor[0].state() == cf::TumorState::alive)
                ++alive;
        }
        const double expected = std::exp(-1.0);
        EXPECT_NEAR(double(alive) / n, expected, 6 * std::sqrt(expected * (1 - expected) / n));
        if (reference < 0)
            reference = alive;
        EXPECT_EQ(alive, reference);
    }
}

TEST(Recognition, ScaledAttackCompetesWithUnscaledPhysicalReleaseHazard) {
    constexpr int n = 5000;
    int kills = 0, releases = 0, none = 0;
    for (int seed = 0; seed < n; ++seed) {
        cf::AttackClock attack(2, 2026, seed);
        cf::ContactRelease release(1, .5, 2026, seed);
        const auto outcome = cf::compete_contact(attack, release, 2, .25);
        if (outcome.event == cf::ContactEvent::kill)
            ++kills;
        else if (outcome.event == cf::ContactEvent::release)
            ++releases;
        else
            ++none;
    }
    const double survival = std::exp(-3.);
    for (const auto [count, p] : std::array<std::pair<int, double>, 3>{
             {{kills, (1 - survival) / 3}, {releases, 2 * (1 - survival) / 3}, {none, survival}}})
        EXPECT_NEAR(double(count) / n, p, 6 * std::sqrt(p * (1 - p) / n));
}

TEST(Recognition, CliDefaultsToPositiveAndValidatesUniformCoefficient) {
    const std::array defaults{"run"sv};
    EXPECT_DOUBLE_EQ(cf::parse_run_config(defaults).recognition, 1);
    for (auto value : {"0"sv, "0.25"sv, "1"sv}) {
        const std::array args{"run"sv, "--recognition"sv, value};
        EXPECT_NO_THROW(cf::parse_run_config(args));
    }
    const std::array partial{"run"sv, "--recognition"sv, ".25"sv};
    EXPECT_DOUBLE_EQ(cf::parse_run_config(partial).recognition, .25);
    for (auto value : {"-1"sv, "1.001"sv, "nan"sv, "inf"sv}) {
        const std::array args{"run"sv, "--recognition"sv, value};
        EXPECT_THROW(cf::parse_run_config(args), std::invalid_argument);
    }
}
