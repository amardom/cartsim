#include "cartffront/run_config.hpp"
#include <gtest/gtest.h>
#include <array>
#include <stdexcept>
using namespace std::literals;
TEST(RunConfig, PreservesDemoDefaults) {
    const std::array args{"run"sv};
    const auto c = cartffront::parse_run_config(args);
    EXPECT_EQ(c.seed, 42u);
    EXPECT_DOUBLE_EQ(c.dt_minutes, .1);
    EXPECT_DOUBLE_EQ(c.duration_minutes, 30);
    EXPECT_TRUE(c.frames);
}
TEST(RunConfig, ParsesOptionsAndFullWidthSeed) {
    const std::array args{"run"sv,        "--seed"sv, "18446744073709551615"sv, "--dt"sv, "0.025"sv,
                          "--duration"sv, "1.03"sv,   "--no-frames"sv};
    const auto c = cartffront::parse_run_config(args);
    EXPECT_EQ(c.seed, UINT64_MAX);
    EXPECT_DOUBLE_EQ(c.dt_minutes, .025);
    EXPECT_DOUBLE_EQ(c.duration_minutes, 1.03);
    EXPECT_FALSE(c.frames);
}
TEST(RunConfig, RejectsMalformedOrAmbiguousOptions) {
    for (auto value : {"0"sv, "-1"sv, "nan"sv, "inf"sv, ".1garbage"sv, "1e-100"sv}) {
        const std::array args{"run"sv, "--dt"sv, value};
        EXPECT_THROW(cartffront::parse_run_config(args), std::invalid_argument);
    }
    const std::array missing{"run"sv, "--seed"sv};
    EXPECT_THROW(cartffront::parse_run_config(missing), std::invalid_argument);
    const std::array negative_seed{"run"sv, "--seed"sv, "-1"sv};
    EXPECT_THROW(cartffront::parse_run_config(negative_seed), std::invalid_argument);
    const std::array duplicate{"run"sv, "--dt"sv, ".1"sv, "--dt"sv, ".2"sv};
    EXPECT_THROW(cartffront::parse_run_config(duplicate), std::invalid_argument);
    const std::array unknown{"run"sv, "--oops"sv};
    EXPECT_THROW(cartffront::parse_run_config(unknown), std::invalid_argument);
}

TEST(RunConfig, ParsesImmediateAndDelayedClearance) {
    const std::array immediate{"run"sv, "--hold"sv, "0"sv, "--shrink"sv, "0"sv};
    const auto a = cartffront::parse_run_config(immediate);
    EXPECT_DOUBLE_EQ(a.hold_minutes, 0);
    EXPECT_DOUBLE_EQ(a.shrink_minutes, 0);
    const std::array delayed{"run"sv, "--hold"sv, "2.5"sv, "--shrink"sv, "4.5"sv};
    const auto b = cartffront::parse_run_config(delayed);
    EXPECT_DOUBLE_EQ(b.hold_minutes, 2.5);
    EXPECT_DOUBLE_EQ(b.shrink_minutes, 4.5);
}
TEST(RunConfig, RejectsInvalidClearanceBeforeSimulation) {
    for (auto key : {"--hold"sv, "--shrink"sv}) {
        for (auto value : {"-1"sv, "nan"sv, "inf"sv}) {
            const std::array args{"run"sv, key, value};
            EXPECT_THROW(cartffront::parse_run_config(args), std::invalid_argument);
        }
    }
    const std::array overflow{"run"sv, "--hold"sv, "1e308"sv, "--shrink"sv, "1e308"sv};
    EXPECT_THROW(cartffront::parse_run_config(overflow), std::invalid_argument);
}

TEST(RunConfig, AcceptsZeroAndPositiveAttackRates) {
    for (auto value : {"0"sv, "0.25"sv, "1"sv, "4"sv}) {
        const std::array args{"run"sv, "--attack-rate"sv, value};
        EXPECT_NO_THROW(cartffront::parse_run_config(args));
    }
    const std::array args{"run"sv, "--attack-rate"sv, "4"sv};
    EXPECT_DOUBLE_EQ(cartffront::parse_run_config(args).attack_rate_per_min, 4);
}
TEST(RunConfig, RejectsInvalidAttackRate) {
    for (auto value : {"-1"sv, "nan"sv, "inf"sv, "4junk"sv}) {
        const std::array args{"run"sv, "--attack-rate"sv, value};
        EXPECT_THROW(cartffront::parse_run_config(args), std::invalid_argument);
    }
}

TEST(RunConfig, DebrisBlockingDefaultsOnAndAblationIsExplicit) {
    const std::array normal{"run"sv};
    EXPECT_TRUE(cartffront::parse_run_config(normal).debris_blocks);
    const std::array ablation{"run"sv, "--pass-through-debris"sv};
    EXPECT_FALSE(cartffront::parse_run_config(ablation).debris_blocks);
    const std::array duplicate{"run"sv, "--pass-through-debris"sv, "--pass-through-debris"sv};
    EXPECT_THROW(cartffront::parse_run_config(duplicate), std::invalid_argument);
}

TEST(RunConfig, ConfiguresOptionalContactRelease) {
    const std::array defaults{"run"sv};
    EXPECT_DOUBLE_EQ(cartffront::parse_run_config(defaults).detach_rate_per_min, 0);
    const std::array args{"run"sv, "--detach-rate"sv, "1"sv, "--refractory"sv, "0.5"sv};
    const auto c = cartffront::parse_run_config(args);
    EXPECT_DOUBLE_EQ(c.detach_rate_per_min, 1);
    EXPECT_DOUBLE_EQ(c.refractory_minutes, .5);
}
TEST(RunConfig, RejectsInvalidContactRelease) {
    for (auto value : {"-1"sv, "nan"sv, "inf"sv}) {
        const std::array args{"run"sv, "--detach-rate"sv, value};
        EXPECT_THROW(cartffront::parse_run_config(args), std::invalid_argument);
    }
    const std::array zero{"run"sv, "--refractory"sv, "0"sv};
    EXPECT_THROW(cartffront::parse_run_config(zero), std::invalid_argument);
}

TEST(RunConfig, SelectsGeometryAndIndependentGeometrySeed) {
    const std::array args{"run"sv, "--geometry"sv,     "irregular"sv, "--geometry-seed"sv,
                          "123"sv, "--frame-stride"sv, "16"sv};
    const auto c = cartffront::parse_run_config(args);
    EXPECT_EQ(c.geometry, "irregular");
    EXPECT_EQ(c.geometry_seed, 123u);
    EXPECT_EQ(c.seed, 42u);
    EXPECT_EQ(c.frame_stride, 16u);
}
TEST(RunConfig, RejectsUnknownGeometryAndZeroFrameStride) {
    const std::array geometry{"run"sv, "--geometry"sv, "unknown"sv};
    EXPECT_THROW(cartffront::parse_run_config(geometry), std::invalid_argument);
    const std::array stride{"run"sv, "--frame-stride"sv, "0"sv};
    EXPECT_THROW(cartffront::parse_run_config(stride), std::invalid_argument);
}
