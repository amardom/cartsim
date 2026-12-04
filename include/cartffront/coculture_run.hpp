#pragma once
#include "cartffront/coculture.hpp"
#include <string>
#include <optional>
#include <string_view>
namespace cartffront {
struct CocultureRun {
    std::string output, target_table;
    std::uint64_t seed{1900};
    std::size_t targets{200}, effectors{20}, null_count{0}, max_targets{100000},
        max_effectors{100000};
    double recognition{1}, duration_min{120}, sample_min{1};
    CocultureRates rates{1000, 1000000, 1, 1};
    std::optional<double> challenge_at_min;
    std::size_t challenge_targets{0};
    double challenge_recognition{1};
};
struct CocultureInputTarget {
    std::size_t id;
    std::string source_id;
    double recognition;
    std::string cd19_value, cd19_unit;
};
std::vector<CocultureInputTarget> read_coculture_targets(const std::string& path);
CocultureRun parse_coculture_run(const std::vector<std::string_view>& args);
void run_coculture(const CocultureRun& config);
}
