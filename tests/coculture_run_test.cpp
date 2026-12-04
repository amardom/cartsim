#include "cartffront/coculture_run.hpp"
#include <gtest/gtest.h>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <stdexcept>
namespace cf = cartffront;
TEST(CocultureRun, ParsesUnitsPopulationAndEffectiveRecognition) {
    auto c = cf::parse_coculture_run(
        {"out", "--seed",        "1901", "--targets",  "10", "--effectors", "2",  "--null-count",
         "3",   "--recognition", ".25",  "--beta",     "12", "--volume",    "50", "--kill",
         "4",   "--detach",      "2",    "--duration", "3",  "--sample",    ".7"});
    EXPECT_EQ(c.targets, 10u);
    EXPECT_EQ(c.effectors, 2u);
    EXPECT_EQ(c.null_count, 3u);
    EXPECT_EQ(c.seed, 1901u);
    EXPECT_DOUBLE_EQ(c.recognition, .25);
    EXPECT_DOUBLE_EQ(c.rates.beta_volume_per_min, 12);
    EXPECT_DOUBLE_EQ(c.rates.volume, 50);
    EXPECT_DOUBLE_EQ(c.rates.kill_per_contact_min, 4);
}
TEST(CocultureRun, RejectsAmbiguousOrInvalidConfigurationBeforeWriting) {
    for (auto args :
         std::vector<std::vector<std::string_view>>{{},
                                                    {"out", "--seed"},
                                                    {"out", "--seed", "-1"},
                                                    {"out", "--targets", "2x"},
                                                    {"out", "--kill", "1", "--kill", "2"},
                                                    {"out", "--unknown", "1"},
                                                    {"out", "--volume", "0"},
                                                    {"out", "--duration", "nan"},
                                                    {"out", "--sample", "0"},
                                                    {"out", "--recognition", "1.1"},
                                                    {"out", "--targets", "2", "--null-count", "3"}})
        EXPECT_THROW(cf::parse_coculture_run(args), std::invalid_argument);
}
TEST(CocultureRun, WritesCompleteEmptyAssayAndRefusesOverwrite) {
    const auto dir = std::filesystem::temp_directory_path() / "cartffront_coculture_empty_test";
    ASSERT_FALSE(std::filesystem::exists(dir));
    auto c = cf::parse_coculture_run(
        {dir.string(), "--targets", "0", "--effectors", "0", "--duration", "0"});
    cf::run_coculture(c);
    for (const auto name : {"counts.csv", "events.csv", "targets.csv", "effectors.csv", "run.txt"})
        EXPECT_TRUE(std::filesystem::exists(dir / name));
    std::ifstream f(dir / "run.txt");
    std::string text((std::istreambuf_iterator<char>(f)), {});
    EXPECT_NE(text.find("status=complete"), std::string::npos);
    EXPECT_THROW(cf::run_coculture(c), std::runtime_error);
    std::filesystem::remove_all(dir);
}

TEST(CocultureRun, TableConflictsAreRejectedInsteadOfIgnoringPopulationOptions) {
    EXPECT_THROW(cf::parse_coculture_run({"out", "--target-table", ""}), std::invalid_argument);
    for (auto option : {"--targets", "--null-count", "--recognition"})
        EXPECT_THROW(cf::parse_coculture_run({"out", "--target-table", "cells.csv", option, "1"}),
                     std::invalid_argument);
}
TEST(CocultureRun, TargetTableCanonicalizesIdsAndKeepsMeasurementsSeparate) {
    const auto path = std::filesystem::temp_directory_path() / "cartffront_input_table_test.csv";
    ASSERT_FALSE(std::filesystem::exists(path));
    {
        std::ofstream f(path);
        f << "target_id,source_id,recognition,cd19_value,cd19_unit\n1,cell_B,0,100,relative_MFI\n0,cell_A,1,,\n";
    }
    const auto rows = cf::read_coculture_targets(path.string());
    ASSERT_EQ(rows.size(), 2u);
    EXPECT_EQ(rows[0].source_id, "cell_A");
    EXPECT_DOUBLE_EQ(rows[1].recognition, 0);
    EXPECT_EQ(rows[1].cd19_value, "100");
    std::filesystem::remove(path);
}
TEST(CocultureRun, RejectsMalformedAndAmbiguousTargetTables) {
    const auto path = std::filesystem::temp_directory_path() / "cartffront_invalid_table_test.csv";
    ASSERT_FALSE(std::filesystem::exists(path));
    for (const auto body : {"0,A,1,,\n0,B,1,,\n", "1,A,1,,\n", "0,A,nan,,\n", "0,A,.5,2,\n",
                            "0,A,.5,-2,MFI\n", "0,A,1,,\n1,A,0,,\n", "0,A,1.1,,\n"}) {
        {
            std::ofstream f(path);
            f << "target_id,source_id,recognition,cd19_value,cd19_unit\n" << body;
        }
        EXPECT_THROW(cf::read_coculture_targets(path.string()), std::invalid_argument);
    }
    std::filesystem::remove(path);
}
