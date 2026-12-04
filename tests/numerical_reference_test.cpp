#include "cartffront/spatial_regrowth.hpp"
#include <gtest/gtest.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <vector>

namespace cf = cartffront;
namespace {
constexpr std::array<double, 4> steps{.1, .05, .025, .0125};
constexpr cf::ClearanceLaw clearance{.23, .61};
constexpr double roundoff = 2e-9;

cf::SpatialPatch contact_patch(std::uint64_t seed, double rate = 1., double q = 1.) {
    cf::SpatialPatch p;
    p.targets.emplace_back(cf::Sphere{{0, 0, 0}, 5}, clearance, q);
    p.effectors.emplace_back(cf::Vec3{8, 0, 0}, 0, 2, seed, 200);
    p.attacks.emplace_back(rate, seed, 200);
    p.releases.emplace_back(0, 1, seed, 200);
    return p;
}

// The continuous-time reference avoids endpoint quantization.
double exact_attack(std::uint64_t seed, double rate = 1., double q = 1.) {
    return cf::AttackClock(rate, seed, 200).time_to_event(q);
}

double death_time(const cf::SpatialRegrowth& simulation) {
    for (const auto& event : simulation.events())
        if (event.kind == "death")
            return event.time_min;
    return -1;
}

void until(cf::SpatialRegrowth& simulation, double dt, double horizon) {
    const int count = static_cast<int>(std::lround(horizon / dt));
    for (int i = 0; i < count; ++i)
        simulation.advance(dt);
}

void row(const char* scenario, double dt, double measured, double reference) {
    std::cout << std::setprecision(12) << "REFERENCE," << scenario << ',' << dt << ',' << measured
              << ',' << reference << '\n';
}
}

TEST(NumericalReference, FixedContactHasFirstOrderPathwiseDeathAndBurdenError) {
    // tau <= committed death <= tau+dt; the live-indicator integral equals the death time.
    // For Exp(lambda), mean quantization error = dt/(1-exp(-lambda*dt))-1/lambda.
    constexpr int n = 1024;
    for (double q : {.25, 1.}) {
        double previous = 1;
        for (double dt : steps) {
            double sum = 0;
            for (int seed = 8000; seed < 8000 + n; ++seed) {
                const double exact = exact_attack(seed, 1., q);
                cf::SpatialRegrowth simulation(contact_patch(seed, 1., q), clearance, {}, seed);
                const int limit = static_cast<int>(std::ceil(exact / dt)) + 2;
                for (int i = 0; i < limit && death_time(simulation) < 0; ++i)
                    simulation.advance(dt);
                const double computed = death_time(simulation);
                ASSERT_GE(computed, 0);
                const double error = computed - exact;
                EXPECT_GE(error, -roundoff);
                EXPECT_LE(error, dt + roundoff);
                sum += error;
            }
            const double mean = sum / n;
            const double analytic = dt / (-std::expm1(-q * dt)) - 1 / q;
            // Hoeffding bound for errors in [0,dt], alpha=1e-9 per comparison.
            const double radius = dt * std::sqrt(std::log(2e9) / (2 * n));
            EXPECT_NEAR(mean, analytic, radius + roundoff);
            EXPECT_LE(mean, previous + roundoff);
            previous = mean;
            row(q == 1 ? "fixed_contact_q1" : "fixed_contact_q025", dt, mean, analytic);
        }
    }
}

TEST(NumericalReference, DelayedDeathPropagatesBoundedErrorIntoClearance) {
    // The volume law is 1-Lipschitz/shrink_minutes, including hold/removal corners.
    for (double dt : steps) {
        double largest = 0;
        for (int seed = 9100; seed < 9164; ++seed) {
            const double exact = exact_attack(seed);
            cf::SpatialRegrowth simulation(contact_patch(seed), clearance, {}, seed);
            const int count = static_cast<int>(std::ceil((exact + 1.) / dt));
            for (int i = 0; i < count; ++i) {
                simulation.advance(dt);
                const double age = std::max(0., simulation.time() - exact);
                const double expected = std::clamp(
                    1 - (age - clearance.hold_minutes) / clearance.shrink_minutes, 0., 1.);
                const double error = simulation.patch().targets[0].volume_fraction() - expected;
                EXPECT_GE(error, -roundoff);
                EXPECT_LE(error, dt / clearance.shrink_minutes + roundoff);
                largest = std::max(largest, error);
            }
            EXPECT_EQ(simulation.patch().targets[0].state(), cf::TumorState::removed);
        }
        row("clearance_max_volume_error", dt, largest, dt / clearance.shrink_minutes);
    }
}

TEST(NumericalReference, BallisticEncounterAddsAtMostOneContactDetectionStep) {
    // Exact entry is (18-(5+3))/6 minutes; each path is checked for absence of tumbling.
    constexpr double entry = 10. / 6.;
    for (double dt : steps) {
        double mean = 0;
        for (int seed = 9200; seed < 9328; ++seed) {
            cf::MotileCell cell({}, 6, 1e12, seed, 200);
            const auto direction = cell.direction();
            const double exact = entry + exact_attack(seed);
            auto free = cell;
            free.advance(exact + .3);
            const cf::Vec3 endpoint{direction.x * 6 * (exact + .3), direction.y * 6 * (exact + .3),
                                    direction.z * 6 * (exact + .3)};
            ASSERT_LT(cf::distance(free.position(), endpoint), 1e-10);
            cf::SpatialPatch patch;
            patch.targets.emplace_back(
                cf::Sphere{{18 * direction.x, 18 * direction.y, 18 * direction.z}, 5}, clearance);
            patch.effectors.push_back(cell);
            patch.attacks.emplace_back(1, seed, 200);
            patch.releases.emplace_back(0, 1, seed, 200);
            cf::SpatialRegrowth simulation(patch, clearance, {}, seed);
            const int limit = static_cast<int>(std::ceil(exact / dt)) + 4;
            for (int i = 0; i < limit && death_time(simulation) < 0; ++i)
                simulation.advance(dt);
            const double computed = death_time(simulation);
            ASSERT_GE(computed, 0);
            EXPECT_GE(computed - exact, -roundoff);
            EXPECT_LE(computed - exact, 2 * dt + roundoff);
            mean += computed - exact;
        }
        row("ballistic_contact_mean_delay", dt, mean / 128, 2 * dt);
    }
}

TEST(NumericalReference, ExponentialLossHasExactPartitionInvariantTimeAndStoppedPosition) {
    constexpr int n = 512;
    constexpr double horizon = 2., rate = 1.3;
    std::vector<double> reference;
    for (double dt : steps) {
        int survivors = 0;
        std::vector<double> times;
        for (int seed = 9400; seed < 9400 + n; ++seed) {
            cf::SpatialPatch p;
            p.effectors.emplace_back(cf::Vec3{}, 6, 1e12, seed, 200);
            const auto direction = p.effectors[0].direction();
            auto free = p.effectors[0];
            free.advance(horizon);
            ASSERT_LT(cf::distance(free.position(),
                                   {12 * direction.x, 12 * direction.y, 12 * direction.z}),
                      1e-10);
            p.attacks.emplace_back(0, seed, 200);
            p.releases.emplace_back(0, 1, seed, 200);
            cf::SpatialRegrowth simulation(p, clearance, {0, rate, 100, 32}, seed);
            until(simulation, dt, horizon);
            double active = horizon;
            if (!simulation.events().empty()) {
                ASSERT_EQ(simulation.events().size(), 1u);
                ASSERT_EQ(simulation.events()[0].kind, "effector_loss");
                active = simulation.events()[0].time_min;
            } else {
                ++survivors;
            }
            times.push_back(active);
            EXPECT_LT(cf::distance(simulation.patch().effectors[0].position(),
                                   {6 * active * direction.x, 6 * active * direction.y,
                                    6 * active * direction.z}),
                      1e-9);
        }
        if (reference.empty())
            reference = times;
        EXPECT_EQ(times, reference);
        const double probability = std::exp(-rate * horizon);
        const double radius = std::sqrt(std::log(2e9) / (2 * n));
        EXPECT_NEAR(double(survivors) / n, probability, radius);
        row("loss_survival", dt, double(survivors) / n, probability);
    }
}

TEST(NumericalReference, LossVersusAttackPreservesContinuousTimeWinner) {
    for (double dt : steps) {
        for (int seed = 10000; seed < 10128; ++seed) {
            auto patch = contact_patch(seed);
            auto loss_only_patch = patch;
            loss_only_patch.targets.clear();
            cf::SpatialRegrowth loss_only(loss_only_patch, clearance, {0, 1, 100, 32}, seed);
            until(loss_only, .1, 30);
            ASSERT_EQ(loss_only.events().size(), 1u);
            const double loss = loss_only.events()[0].time_min;
            const double attack = exact_attack(seed);
            cf::SpatialRegrowth simulation(patch, clearance, {0, 1, 100, 32}, seed);
            until(simulation, dt, 30);
            if (attack < loss) {
                ASSERT_GE(death_time(simulation), 0);
                EXPECT_GE(death_time(simulation), attack - roundoff);
                EXPECT_LE(death_time(simulation), std::min(attack + dt, loss) + roundoff);
            } else {
                EXPECT_LT(death_time(simulation), 0);
                EXPECT_EQ(simulation.patch().targets[0].state(), cf::TumorState::alive);
            }
        }
    }
}

TEST(NumericalReference, IsolatedFirstDivisionMatchesContinuousExponentialCDFAtEveryGridTime) {
    // Before first birth, P(no birth by t)=exp(-g*t) exactly on grid times.
    constexpr int n = 4096;
    constexpr double g = 2., horizon = .8;
    // DKW uniform CDF bound, alpha=1e-9 per timestep.
    const double radius = std::sqrt(std::log(2e9) / (2 * n));
    for (double dt : steps) {
        const int count = static_cast<int>(std::lround(horizon / dt));
        std::vector<int> births(count + 1, 0);
        for (int seed = 11000; seed < 11000 + n; ++seed) {
            cf::SpatialPatch patch;
            patch.targets.emplace_back(cf::Sphere{{}, 5}, clearance);
            cf::SpatialRegrowth simulation(patch, clearance, {g, 0, 2, 32}, seed);
            for (int step = 1; step <= count; ++step) {
                simulation.advance(dt);
                if (simulation.patch().targets.size() > 1) {
                    ASSERT_EQ(simulation.birth_attempts(), 1u);
                    ASSERT_EQ(simulation.blocked_births(), 0u);
                    ++births[step];
                    break;
                }
            }
        }
        int cumulative = 0;
        double mean_censored = 0;
        for (int step = 1; step <= count; ++step) {
            mean_censored += dt * (1 - double(cumulative) / n);
            cumulative += births[step];
            EXPECT_NEAR(double(cumulative) / n, -std::expm1(-g * step * dt), radius);
        }
        // Endpoint-quantized first birth, censored at horizon: exact geometric sum.
        const double continuous = -std::expm1(-g * horizon) / g;
        const double discrete = dt * (-std::expm1(-g * horizon)) / (-std::expm1(-g * dt));
        EXPECT_NEAR(mean_censored, discrete, horizon * radius);
        EXPECT_GE(discrete, continuous);
        EXPECT_LE(discrete - continuous, dt);
        row("first_division_mean_censored", dt, mean_censored, discrete);
        row("first_division_analytic_bias", dt, discrete - continuous, dt);
    }
}

TEST(NumericalReference, BirthAttackSplittingMatchesDiscreteLawAndApproachesContinuousRace) {
    // For g=k=2, the continuous first-event race gives P(birth first)=1/2.
    // Combat-before-birth gives P_dt=1/(1+exp(2*dt)), bias=-tanh(dt)/2.
    // Each daughter-placement direction is blocked with probability at most 3/16;
    // all 32 fail with probability <=(3/16)^32, and any blocked realization fails this test.
    constexpr int n = 16384;
    const double radius = std::sqrt(std::log(2e9) / (2 * n));
    double previous_bias = 1;
    for (double dt : steps) {
        int births = 0;
        for (int seed = 16000; seed < 16000 + n; ++seed) {
            cf::SpatialRegrowth simulation(contact_patch(seed, 2), clearance, {2, 0, 2, 32}, seed);
            bool observed = false;
            for (int step = 0; step < static_cast<int>(std::lround(10 / dt)); ++step) {
                simulation.advance(dt);
                if (!simulation.events().empty()) {
                    ASSERT_EQ(simulation.events().size(), 1u);
                    const auto& event = simulation.events()[0];
                    ASSERT_TRUE(event.kind == "death" || event.kind == "birth");
                    if (event.kind == "birth") {
                        ++births;
                        EXPECT_EQ(simulation.blocked_births(), 0u);
                    }
                    observed = true;
                    break;
                }
            }
            ASSERT_TRUE(observed); // Continuous no-event probability at 10 min is exp(-40).
        }
        const double discrete = 1 / (1 + std::exp(2 * dt));
        const double measured = double(births) / n;
        EXPECT_NEAR(measured, discrete, radius);
        const double bias = .5 - discrete;
        EXPECT_LE(std::abs(measured - .5), bias + radius);
        EXPECT_LT(bias, previous_bias);
        EXPECT_LE(bias, dt / 2);
        previous_bias = bias;
        row("birth_attack_probability", dt, measured, discrete);
        row("birth_attack_analytic_bias", dt, bias, dt / 2);
    }
}
