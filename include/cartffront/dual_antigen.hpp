#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <string_view>
#include <vector>
namespace cartffront {
struct AntigenProfile {
    bool a;
    bool b;
};
enum class AntigenStrategy { a, b, either };
AntigenStrategy parse_antigen_strategy(std::string_view name);
std::size_t antigen_class(AntigenProfile profile);
// Ideal OR recognition gives double-positive targets no additional hazard.
double antigen_recognition(AntigenProfile profile, AntigenStrategy strategy);
std::vector<AntigenProfile> make_antigen_profiles(std::array<std::size_t, 4> counts,
                                                  std::uint64_t map_seed);
}
