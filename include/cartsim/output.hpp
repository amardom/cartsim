#pragma once
#include "cartsim/geometry.hpp"
#include "cartsim/tumor_cell.hpp"
#include <cstdint>
#include <iosfwd>
#include <span>
#include <string>

namespace cartsim {
struct VisualCell {
    std::uint64_t id;
    Sphere sphere;
    int type;     // 0: tumor, 1: CAR-T
    int state{0}; // 0: alive, 1: dead; removed cells omitted
};
struct FrameFile {
    double time_minutes;
    std::string filename;
};
void write_vtp(std::ostream& out, std::span<const VisualCell> cells);
void write_tumor_endpoints(std::ostream& out, std::span<const TumorCell> tumor);
void write_pvd(std::ostream& out, std::span<const FrameFile> frames);
}
