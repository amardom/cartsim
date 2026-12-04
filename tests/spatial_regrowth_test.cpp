#include "cartffront/spatial_regrowth.hpp"
#include <gtest/gtest.h>
#include <cmath>
using namespace cartffront;
static SpatialPatch single(double recognition = 1) {
    SpatialPatch p;
    p.targets.emplace_back(Sphere{{0, 0, 0}, 5}, ClearanceLaw{2, 4}, recognition);
    return p;
}
TEST(SpatialRegrowth, ZeroRatesPreserveLegacyMotionAndDeaths) {
    auto p = make_spatial_patch(7300);
    SpatialRegrowth s(p, {2, 4}, {}, 7300);
    for (int i = 0; i < 100; ++i) {
        s.advance(.05);
        advance_combat_step(p.targets, p.effectors, p.attacks, 3, .05, {}, 70, true, p.releases);
    }
    for (std::size_t j = 0; j < 200; ++j)
        EXPECT_EQ(s.patch().targets[j].state(), p.targets[j].state());
    for (std::size_t j = 0; j < 20; ++j)
        EXPECT_DOUBLE_EQ(distance(s.patch().effectors[j].position(), p.effectors[j].position()), 0);
    EXPECT_EQ(s.patch().targets.size(), 200);
}
TEST(SpatialRegrowth, DaughtersInheritRecognitionAndFounderWithoutSameStepCascade) {
    SpatialRegrowth s(single(.37), {2, 4}, {1e9, 0, 100, 32}, 4);
    s.advance(.1);
    ASSERT_EQ(s.patch().targets.size(), 2);
    EXPECT_EQ(s.lineages()[1].parent, 0);
    EXPECT_EQ(s.lineages()[1].founder, 0);
    EXPECT_DOUBLE_EQ(s.lineages()[1].birth_min, .1);
    EXPECT_DOUBLE_EQ(s.patch().targets[1].recognition(), .37);
    EXPECT_GE(distance(s.lineages()[0].initial.center, s.lineages()[1].initial.center), 10.);
    s.advance(.1);
    EXPECT_LE(s.patch().targets.size(), 4);
}
TEST(SpatialRegrowth, DeadTargetsCannotDivideOrResurrect) {
    auto p = single();
    p.effectors.emplace_back(Vec3{8, 0, 0}, 0, 2, 4, 200);
    p.attacks.emplace_back(1e9, 4, 200);
    p.releases.emplace_back(0, .1, 4, 200);
    SpatialRegrowth s(p, {2, 4}, {1e9, 0, 100, 32}, 4);
    s.advance(.1);
    ASSERT_EQ(s.patch().targets.size(), 1);
    EXPECT_EQ(s.patch().targets[0].state(), TumorState::dead);
    for (int i = 0; i < 70; ++i)
        s.advance(.1);
    EXPECT_EQ(s.patch().targets.size(), 1);
    EXPECT_EQ(s.patch().targets[0].state(), TumorState::removed);
}
TEST(SpatialRegrowth, NewCellsNeverOverlapExistingGeometryOrLivingEffectors) {
    SpatialRegrowth s(make_spatial_patch(11, 0, 0), {2, 4}, {.4, 0, 10000, 32}, 11);
    for (int k = 0; k < 100; ++k)
        s.advance(.1);
    const auto& p = s.patch();
    EXPECT_GT(p.targets.size(), 200);
    for (std::size_t j = 0; j < p.targets.size(); ++j) {
        auto a = *p.targets[j].obstacle();
        for (std::size_t i = 0; i < j; ++i) {
            auto b = *p.targets[i].obstacle();
            EXPECT_GE(distance(a.center, b.center), a.radius + b.radius - 1e-9);
        }
        for (const auto& e : p.effectors)
            EXPECT_GE(distance(a.center, e.position()), a.radius + 3 - 1e-9);
    }
    EXPECT_EQ(s.birth_attempts(), p.targets.size() - 200 + s.blocked_births());
    EXPECT_GT(s.blocked_births(), 0);
}
TEST(SpatialRegrowth, CrowdingCanBlockParentWithoutMovingIt) {
    auto p = single();
    for (auto v : std::vector<Vec3>{{10.0001, 0, 0},
                                    {-10.0001, 0, 0},
                                    {0, 10.0001, 0},
                                    {0, -10.0001, 0},
                                    {0, 0, 10.0001},
                                    {0, 0, -10.0001}})
        p.targets.emplace_back(Sphere{v, 5}, ClearanceLaw{2, 4});
    SpatialRegrowth s(p, {2, 4}, {1e9, 0, 100, 32}, 9);
    s.advance(.1);
    bool blocked = false;
    for (auto& e : s.events())
        if (e.kind == "birth_blocked" && e.id == 0)
            blocked = true;
    EXPECT_TRUE(blocked);
    EXPECT_DOUBLE_EQ(distance(s.lineages()[0].initial.center, {0, 0, 0}), 0);
}
TEST(SpatialRegrowth, LossIsIrreversibleAndStopsMotionAndAttack) {
    auto p = single();
    p.effectors.emplace_back(Vec3{30, 0, 0}, 6, 2, 6, 200);
    p.attacks.emplace_back(0, 6, 200);
    p.releases.emplace_back(1, .1, 6, 200);
    SpatialRegrowth s(p, {2, 4}, {0, 1e6, 100, 32}, 6);
    s.advance(.1);
    ASSERT_FALSE(s.living_effectors()[0]);
    auto v = s.patch().effectors[0].position();
    s.advance(.1);
    EXPECT_DOUBLE_EQ(distance(v, s.patch().effectors[0].position()), 0);
    EXPECT_EQ(s.events().size(), 1);
    EXPECT_LT(s.events()[0].time_min, .1);
    EXPECT_EQ(s.patch().targets[0].state(), TumorState::alive);
}
TEST(SpatialRegrowth, EmptyPopulationCannotReappear) {
    SpatialRegrowth s({}, {2, 4}, {100, 1, 100, 32}, 7);
    s.advance(.1);
    EXPECT_TRUE(s.patch().targets.empty());
    EXPECT_TRUE(s.events().empty());
}
TEST(SpatialRegrowth, ResourceCapFailsExplicitly) {
    SpatialRegrowth s(single(), {2, 4}, {1e9, 0, 1, 32}, 1);
    EXPECT_THROW(s.advance(.1), std::length_error);
}
TEST(SpatialRegrowth, InvalidParametersAndStepsRejected) {
    EXPECT_THROW(SpatialRegrowth(single(), {2, 4}, {-1, 0, 100, 32}, 1), std::invalid_argument);
    EXPECT_THROW(SpatialRegrowth(single(), {2, 4}, {0, 0, 100, 0}, 1), std::invalid_argument);
    SpatialRegrowth s(single(), {2, 4}, {}, 1);
    EXPECT_THROW(s.advance(-.1), std::invalid_argument);
    EXPECT_THROW(s.advance(.11), std::invalid_argument);
    EXPECT_THROW(s.advance(NAN), std::invalid_argument);
    s.advance(0);
    EXPECT_EQ(s.time(), 0);
}
TEST(SpatialRegrowth, OneStepBirthFrequencyMatchesBernoulliLaw) {
    int born = 0;
    for (int seed = 0; seed < 2000; ++seed) {
        SpatialRegrowth s(single(), {2, 4}, {2, 0, 100, 32}, seed);
        s.advance(.1);
        born += s.patch().targets.size() - 1;
    }
    const double prob = -std::expm1(-.2);
    EXPECT_NEAR(born, 2000 * prob, 5 * std::sqrt(2000 * prob * (1 - prob)));
}
TEST(SpatialRegrowth, LossFrequencyMatchesExponentialLaw) {
    int lost = 0;
    for (int seed = 0; seed < 2000; ++seed) {
        SpatialPatch p;
        p.effectors.emplace_back(Vec3{}, 0, 2, seed, 200);
        p.attacks.emplace_back(0, seed, 200);
        p.releases.emplace_back(0, .1, seed, 200);
        SpatialRegrowth s(p, {2, 4}, {0, 2, 100, 32}, seed);
        s.advance(.1);
        lost += !s.living_effectors()[0];
    }
    const double prob = -std::expm1(-.2);
    EXPECT_NEAR(lost, 2000 * prob, 5 * std::sqrt(2000 * prob * (1 - prob)));
}
TEST(SpatialRegrowth, SameSeedReproducesEventsAndDaughterCoordinates) {
    SpatialRegrowth a(single(), {2, 4}, {.4, 0, 1000, 32}, 99),
        b(single(), {2, 4}, {.4, 0, 1000, 32}, 99);
    for (int i = 0; i < 100; ++i) {
        a.advance(.1);
        b.advance(.1);
    }
    ASSERT_EQ(a.lineages().size(), b.lineages().size());
    for (std::size_t j = 0; j < a.lineages().size(); ++j)
        EXPECT_DOUBLE_EQ(distance(a.lineages()[j].initial.center, b.lineages()[j].initial.center),
                         0);
}
