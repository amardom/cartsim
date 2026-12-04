#include "cartffront/recognition_map.hpp"
#include "cartffront/run_config.hpp"
#include <gtest/gtest.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <stdexcept>
using namespace std::literals;
namespace cf = cartffront;

TEST(RecognitionMap, ExactlyMatchedCountsAndUnchangedIrregularGeometry) {
    const auto original = cf::make_irregular_spheroid(50, 5, 389, 2026);
    auto geometry = original;
    for (auto layout : {"dispersed", "core", "shell"}) {
        const auto map = cf::make_recognition_map(geometry, layout, 117, .75, 123);
        ASSERT_EQ(map.size(), geometry.size());
        EXPECT_EQ(std::count(map.begin(), map.end(), 0.), 117);
        EXPECT_EQ(std::count(map.begin(), map.end(), .75), 272);
        for (std::size_t i = 0; i < geometry.size(); ++i) {
            EXPECT_DOUBLE_EQ(cf::distance(original[i].center, geometry[i].center), 0);
            EXPECT_DOUBLE_EQ(original[i].radius, geometry[i].radius);
        }
    }
}

TEST(RecognitionMap, CoreAndShellHaveRequiredRadialOrdering) {
    const auto geometry = cf::make_spheroid(25, 5);
    for (auto layout : {"core", "shell"}) {
        const auto map = cf::make_recognition_map(geometry, layout, 13);
        for (std::size_t i = 0; i < map.size(); ++i)
            if (map[i] == 0)
                for (std::size_t j = 0; j < map.size(); ++j)
                    if (map[j] > 0) {
                        const double a = cf::distance(geometry[i].center, {}),
                                     b = cf::distance(geometry[j].center, {});
                        if (std::string_view(layout) == "core")
                            EXPECT_LE(a, b);
                        else
                            EXPECT_GE(a, b);
                    }
    }
}

TEST(RecognitionMap, RadialTiesUseOriginalCellIdAndIgnoreMapSeed) {
    const std::array geometry{cf::Sphere{{-10, 0, 0}, 1}, cf::Sphere{{10, 0, 0}, 1},
                              cf::Sphere{{0, 10, 0}, 1}, cf::Sphere{{0, -10, 0}, 1}};
    for (auto layout : {"core", "shell"}) {
        const auto a = cf::make_recognition_map(geometry, layout, 2, 1, 0);
        EXPECT_EQ(a, (std::vector<double>{0, 0, 1, 1}));
        EXPECT_EQ(a, cf::make_recognition_map(geometry, layout, 2, 1, UINT64_MAX));
    }
}

TEST(RecognitionMap, DispersedSeedReproducesAndSeparatesAssignments) {
    const auto geometry = cf::make_spheroid(50, 5);
    const auto a = cf::make_recognition_map(geometry, "dispersed", 100, 1, 42);
    EXPECT_EQ(a, cf::make_recognition_map(geometry, "dispersed", 100, 1, 42));
    EXPECT_NE(a, cf::make_recognition_map(geometry, "dispersed", 100, 1, 43));
    EXPECT_NE(a, cf::make_recognition_map(geometry, "dispersed", 100, 1, (1ull << 32) + 42));
}

TEST(RecognitionMap, UniformAndExtremeCountsPreserveExistingControls) {
    const auto geometry = cf::make_spheroid(15, 5);
    for (auto layout : {"uniform", "dispersed", "core", "shell"}) {
        const auto positive = cf::make_recognition_map(geometry, layout, 0, .5);
        EXPECT_TRUE(
            std::all_of(positive.begin(), positive.end(), [](double q) { return q == .5; }));
    }
    for (auto layout : {"dispersed", "core", "shell"}) {
        const auto negative = cf::make_recognition_map(geometry, layout, geometry.size());
        EXPECT_TRUE(std::all_of(negative.begin(), negative.end(), [](double q) { return q == 0; }));
    }
    const auto uniform_null = cf::make_recognition_map(geometry, "uniform", 0, 0);
    EXPECT_TRUE(
        std::all_of(uniform_null.begin(), uniform_null.end(), [](double q) { return q == 0; }));
    EXPECT_TRUE(cf::make_recognition_map({}, "core", 0).empty());
}

TEST(RecognitionMap, RejectsInvalidGeometryAndAmbiguousAssignments) {
    const std::array geometry{cf::Sphere{{}, 5}};
    EXPECT_THROW(cf::make_recognition_map(geometry, "unknown", 0), std::invalid_argument);
    EXPECT_THROW(cf::make_recognition_map(geometry, "core", 2), std::invalid_argument);
    EXPECT_THROW(cf::make_recognition_map(geometry, "uniform", 1), std::invalid_argument);
    EXPECT_THROW(cf::make_recognition_map(geometry, "shell", 1, 0), std::invalid_argument);
    for (double q : {-1., 1.01, std::numeric_limits<double>::quiet_NaN()})
        EXPECT_THROW(cf::make_recognition_map(geometry, "core", 0, q), std::invalid_argument);
    const std::array bad{cf::Sphere{{std::numeric_limits<double>::infinity(), 0, 0}, 5}};
    EXPECT_THROW(cf::make_recognition_map(bad, "core", 0), std::invalid_argument);
    const std::array bad_radius{cf::Sphere{{}, 0}};
    EXPECT_THROW(cf::make_recognition_map(bad_radius, "core", 0), std::invalid_argument);
}

TEST(RecognitionMap, CliMapSeedIsIndependentAndInvalidOptionsFail) {
    const std::array defaults{"run"sv};
    EXPECT_EQ(cf::parse_run_config(defaults).recognition_map, "uniform");
    const std::array args{
        "run"sv, "--recognition-map"sv, "dispersed"sv,           "--negative-count"sv,
        "117"sv, "--map-seed"sv,        "18446744073709551615"sv};
    const auto config = cf::parse_run_config(args);
    EXPECT_EQ(config.negative_count, 117u);
    EXPECT_EQ(config.map_seed, UINT64_MAX);
    EXPECT_EQ(config.seed, 42u);
    EXPECT_EQ(config.geometry_seed, 2026u);
    const std::array unknown{"run"sv, "--recognition-map"sv, "unknown"sv};
    EXPECT_THROW(cf::parse_run_config(unknown), std::invalid_argument);
    const std::array ambiguous{"run"sv, "--negative-count"sv, "1"sv};
    EXPECT_THROW(cf::parse_run_config(ambiguous), std::invalid_argument);
    const std::array negative{"run"sv, "--recognition-map"sv, "core"sv, "--negative-count"sv,
                              "-1"sv};
    EXPECT_THROW(cf::parse_run_config(negative), std::invalid_argument);
    const std::array zero{"run"sv, "--recognition-map"sv, "shell"sv, "--recognition"sv, "0"sv};
    EXPECT_THROW(cf::parse_run_config(zero), std::invalid_argument);
}
