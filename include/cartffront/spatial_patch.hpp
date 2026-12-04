#pragma once
#include "cartffront/attack.hpp"
#include <vector>
#include <span>
namespace cartffront {
struct SpatialPatch {
    std::vector<TumorCell> targets;
    std::vector<MotileCell> effectors;
    std::vector<AttackClock> attacks;
    std::vector<ContactRelease> releases;
};
SpatialPatch make_spatial_patch(std::uint64_t seed, double speed_um_per_min = 6.,
                                double kill_per_contact_min = 1., ClearanceLaw clearance = {2., 4.},
                                std::span<const double> recognition = {},
                                std::size_t effector_count = 20);
}
