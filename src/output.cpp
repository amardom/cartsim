#include "cartffront/output.hpp"
#include <cmath>
#include <iomanip>
#include <locale>
#include <ostream>
#include <stdexcept>
#include <unordered_set>

namespace cartffront {
void write_vtp(std::ostream& out, std::span<const VisualCell> cells) {
    std::unordered_set<std::uint64_t> ids;
    for (const auto& c : cells) {
        if (!std::isfinite(c.sphere.center.x) || !std::isfinite(c.sphere.center.y) ||
            !std::isfinite(c.sphere.center.z) || !std::isfinite(c.sphere.radius) ||
            c.sphere.radius <= 0 || (c.state != 0 && c.state != 1) ||
            (c.type != 0 && c.type != 1) || !ids.insert(c.id).second)
            throw std::invalid_argument("Invalid visual cell or duplicate ID");
    }
    out.imbue(std::locale::classic());
    out << std::setprecision(17);
    out << "<?xml version=\"1.0\"?>\n<VTKFile type=\"PolyData\" version=\"0.1\" byte_order=\"LittleEndian\">\n<PolyData>\n<Piece NumberOfPoints=\""
        << cells.size() << "\" NumberOfVerts=\"" << cells.size()
        << "\" NumberOfLines=\"0\" NumberOfStrips=\"0\" NumberOfPolys=\"0\">\n<PointData Scalars=\"cell_type\">\n";
    out << "<DataArray type=\"UInt64\" Name=\"cell_id\" format=\"ascii\">\n";
    for (const auto& c : cells)
        out << c.id << ' ';
    out << "\n</DataArray>\n<DataArray type=\"Float64\" Name=\"radius_um\" format=\"ascii\">\n";
    for (const auto& c : cells)
        out << c.sphere.radius << ' ';
    out << "\n</DataArray>\n<DataArray type=\"Int32\" Name=\"cell_type\" format=\"ascii\">\n";
    for (const auto& c : cells)
        out << c.type << ' ';
    out << "\n</DataArray>\n<DataArray type=\"Int32\" Name=\"cell_state\" format=\"ascii\">\n";
    for (const auto& c : cells)
        out << c.state << ' ';
    out << "\n</DataArray>\n</PointData>\n<Points>\n<DataArray type=\"Float64\" NumberOfComponents=\"3\" format=\"ascii\">\n";
    for (const auto& c : cells)
        out << c.sphere.center.x << ' ' << c.sphere.center.y << ' ' << c.sphere.center.z << '\n';
    out << "</DataArray>\n</Points>\n<Verts>\n<DataArray type=\"Int64\" Name=\"connectivity\" format=\"ascii\">\n";
    for (std::size_t i = 0; i < cells.size(); ++i)
        out << i << ' ';
    out << "\n</DataArray>\n<DataArray type=\"Int64\" Name=\"offsets\" format=\"ascii\">\n";
    for (std::size_t i = 0; i < cells.size(); ++i)
        out << i + 1 << ' ';
    out << "\n</DataArray>\n</Verts>\n</Piece>\n</PolyData>\n</VTKFile>\n";
    if (!out)
        throw std::runtime_error("Failed to write VTP");
}
void write_tumor_endpoints(std::ostream& out, std::span<const TumorCell> tumor) {
    out.imbue(std::locale::classic());
    out << std::setprecision(17) << "cell_id,recognition,state\n";
    for (std::size_t i = 0; i < tumor.size(); ++i) {
        const auto state = tumor[i].state();
        const char* name = state == TumorState::alive  ? "alive"
                           : state == TumorState::dead ? "dead"
                                                       : "removed";
        out << i << ',' << tumor[i].recognition() << ',' << name << '\n';
    }
    if (!out)
        throw std::runtime_error("Failed to write tumor endpoints");
}
void write_pvd(std::ostream& out, std::span<const FrameFile> frames) {
    double previous = -1;
    for (const auto& f : frames) {
        if (!std::isfinite(f.time_minutes) || f.time_minutes < 0 || f.time_minutes <= previous ||
            f.filename.empty() || f.filename == "." || f.filename == ".." ||
            f.filename.find_first_not_of(
                "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-") !=
                std::string::npos)
            throw std::invalid_argument("Invalid frame time or basename");
        previous = f.time_minutes;
    }
    out.imbue(std::locale::classic());
    out << std::setprecision(17)
        << "<?xml version=\"1.0\"?>\n<VTKFile type=\"Collection\" version=\"0.1\" byte_order=\"LittleEndian\">\n<Collection>\n";
    for (const auto& f : frames)
        out << "<DataSet timestep=\"" << f.time_minutes << "\" group=\"\" part=\"0\" file=\""
            << f.filename << "\"/>\n";
    out << "</Collection>\n</VTKFile>\n";
    if (!out)
        throw std::runtime_error("Failed to write PVD");
}
}
