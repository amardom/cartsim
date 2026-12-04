#pragma once
#include <cstdint>
#include <cstddef>
#include <span>
#include <string>
#include <string_view>
namespace cartffront {
struct RunConfig {
    std::string output_directory;
    std::string geometry{"cubic"};
    std::uint64_t geometry_seed{2026};
    std::size_t frame_stride{1};
    double dt_minutes{0.1};
    double duration_minutes{30};
    double hold_minutes{2};
    double shrink_minutes{4};
    double attack_rate_per_min{1};
    double recognition{1};
    std::string recognition_map{"uniform"};
    std::size_t negative_count{0};
    std::uint64_t map_seed{2026};
    double detach_rate_per_min{0};
    double refractory_minutes{0.5};
    std::uint64_t seed{42};
    bool frames{true};
    bool debris_blocks{true};
};
RunConfig parse_run_config(std::span<const std::string_view> args);
}
