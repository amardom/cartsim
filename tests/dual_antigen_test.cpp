#include "cartffront/dual_antigen.hpp"
#include "cartffront/spatial_patch.hpp"
#include <gtest/gtest.h>
#include <limits>
using namespace cartffront;
TEST(DualAntigen, CompleteTruthTableAndNoDoublePositiveBoost) {
    constexpr std::array<AntigenProfile, 4> p{
        {{true, false}, {false, true}, {true, true}, {false, false}}};
    for (std::size_t i = 0; i < 4; ++i) {
        EXPECT_EQ(antigen_class(p[i]), i);
        EXPECT_DOUBLE_EQ(antigen_recognition(p[i], AntigenStrategy::a), p[i].a ? 1. : 0.);
        EXPECT_DOUBLE_EQ(antigen_recognition(p[i], AntigenStrategy::b), p[i].b ? 1. : 0.);
        EXPECT_DOUBLE_EQ(antigen_recognition(p[i], AntigenStrategy::either),
                         (p[i].a || p[i].b) ? 1. : 0.);
    }
    EXPECT_DOUBLE_EQ(antigen_recognition({true, true}, AntigenStrategy::either), 1.);
    EXPECT_THROW(parse_antigen_strategy("AND"), std::invalid_argument);
    EXPECT_THROW(antigen_recognition({true, false}, static_cast<AntigenStrategy>(99)),
                 std::invalid_argument);
}
TEST(DualAntigen, AssignmentPreservesCountsAndIsReproducible) {
    auto p = make_antigen_profiles({25, 50, 75, 50}, 21),
         q = make_antigen_profiles({25, 50, 75, 50}, 21);
    std::array<std::size_t, 4> counts{};
    ASSERT_EQ(p.size(), 200);
    for (std::size_t i = 0; i < 200; ++i) {
        ++counts[antigen_class(p[i])];
        EXPECT_EQ(antigen_class(p[i]), antigen_class(q[i]));
    }
    EXPECT_EQ(counts, (std::array<std::size_t, 4>{25, 50, 75, 50}));
    EXPECT_THROW(make_antigen_profiles({1000001, 0, 0, 0}, 1), std::length_error);
}
TEST(DualAntigen, RecognitionInputPreservesGeometryAndDefaultBehavior) {
    std::vector<double> q(200, 1.);
    auto a = make_spatial_patch(42), b = make_spatial_patch(42, 6., 1., {2., 4.}, q);
    for (int step = 0; step < 40; ++step) {
        advance_combat_step(a.targets, a.effectors, a.attacks, 3., .05, {}, 70., true, a.releases);
        advance_combat_step(b.targets, b.effectors, b.attacks, 3., .05, {}, 70., true, b.releases);
    }
    for (std::size_t i = 0; i < 200; ++i) {
        EXPECT_EQ(a.targets[i].state(), b.targets[i].state());
        EXPECT_DOUBLE_EQ(a.targets[i].volume_fraction(), b.targets[i].volume_fraction());
    }
    for (std::size_t i = 0; i < 20; ++i)
        EXPECT_DOUBLE_EQ(distance(a.effectors[i].position(), b.effectors[i].position()), 0.);
    q.assign(200, 0.);
    auto c = make_spatial_patch(42, 6., 1., {2., 4.}, q), d = make_spatial_patch(42);
    for (std::size_t i = 0; i < 200; ++i)
        EXPECT_DOUBLE_EQ(distance(c.targets[i].obstacle()->center, d.targets[i].obstacle()->center),
                         0.);
    for (std::size_t i = 0; i < 20; ++i)
        EXPECT_DOUBLE_EQ(distance(c.effectors[i].position(), d.effectors[i].position()), 0.);
}
TEST(DualAntigen, InvalidRecognitionTableRejected) {
    std::vector<double> q(199, 1.);
    EXPECT_THROW(make_spatial_patch(1, 6., 1., {2., 4.}, q), std::invalid_argument);
    q.resize(200);
    q[0] = std::numeric_limits<double>::quiet_NaN();
    EXPECT_THROW(make_spatial_patch(1, 6., 1., {2., 4.}, q), std::invalid_argument);
    q[0] = 1.1;
    EXPECT_THROW(make_spatial_patch(1, 6., 1., {2., 4.}, q), std::invalid_argument);
}
TEST(DualAntigen, DoubleNegativeTargetsCannotBeKilled) {
    auto profiles = make_antigen_profiles({50, 50, 50, 50}, 11);
    std::vector<double> q;
    for (auto p : profiles)
        q.push_back(antigen_recognition(p, AntigenStrategy::either));
    auto patch = make_spatial_patch(7300, 6., 1., {2., 4.}, q);
    for (int i = 0; i < 200; ++i)
        advance_combat_step(patch.targets, patch.effectors, patch.attacks, 3., .05, {}, 70., true,
                            patch.releases);
    int eliminated = 0;
    for (std::size_t i = 0; i < 200; ++i) {
        if (patch.targets[i].state() != TumorState::alive)
            ++eliminated;
        if (antigen_class(profiles[i]) == 3)
            EXPECT_EQ(patch.targets[i].state(), TumorState::alive);
    }
    EXPECT_GT(eliminated, 0);
}
TEST(DualAntigen, NoBAntigenMakesAAndOrIdentical) {
    auto profiles = make_antigen_profiles({100, 0, 0, 100}, 11);
    std::vector<double> a, b;
    for (auto p : profiles) {
        a.push_back(antigen_recognition(p, AntigenStrategy::a));
        b.push_back(antigen_recognition(p, AntigenStrategy::either));
    }
    EXPECT_EQ(a, b);
    auto p = make_spatial_patch(7300, 6., 1., {2., 4.}, a),
         q = make_spatial_patch(7300, 6., 1., {2., 4.}, b);
    for (int i = 0; i < 100; ++i) {
        advance_combat_step(p.targets, p.effectors, p.attacks, 3., .05, {}, 70., true, p.releases);
        advance_combat_step(q.targets, q.effectors, q.attacks, 3., .05, {}, 70., true, q.releases);
    }
    for (std::size_t i = 0; i < 200; ++i)
        EXPECT_EQ(p.targets[i].state(), q.targets[i].state());
    for (std::size_t i = 0; i < 20; ++i)
        EXPECT_DOUBLE_EQ(distance(p.effectors[i].position(), q.effectors[i].position()), 0.);
}
