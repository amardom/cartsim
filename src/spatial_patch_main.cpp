#include "cartffront/spatial_patch.hpp"
#include "cartffront/output.hpp"
#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
using namespace cartffront;
int main(int argc, char** argv) {
    try {
        if (argc != 7 && argc != 9)
            throw std::invalid_argument(
                "Usage: spatial_patch_demo NEW_OUTPUT SEED SPEED KILL DT FRAMES_0_OR_1 [HOLD_MIN SHRINK_MIN]");
        const std::filesystem::path out = argv[1];
        const auto seed = std::stoull(argv[2]);
        const double speed = std::stod(argv[3]), kill = std::stod(argv[4]), dt = std::stod(argv[5]);
        const std::string flag = argv[6];
        if (!std::isfinite(dt) || dt < .001 || dt > .1 || (flag != "0" && flag != "1"))
            throw std::invalid_argument("Require dt in [.001,.1] and frames 0 or 1");
        const int steps = static_cast<int>(std::round(120 / dt));
        if (std::abs(steps * dt - 120) > 1e-9)
            throw std::invalid_argument("dt must divide 120 min");
        const ClearanceLaw clearance =
            argc == 9 ? ClearanceLaw{std::stod(argv[7]), std::stod(argv[8])} : ClearanceLaw{2., 4.};
        const bool frames = flag == "1";
        auto patch = make_spatial_patch(seed, speed, kill, clearance);
        if (!std::filesystem::create_directory(out))
            throw std::runtime_error("Output already exists");
        std::ofstream counts(out / "counts.csv");
        counts.exceptions(std::ios::failbit | std::ios::badbit);
        counts
            << std::setprecision(17)
            << "time_min,alive,dead,removed,live_contact_min,blocked_dead_min,outside_initial_box\n";
        std::vector<CellTelemetry> telemetry(20);
        std::vector<FrameFile> files;
        std::ofstream meta(out / "run.txt");
        meta.exceptions(std::ios::failbit | std::ios::badbit);
        meta
            << std::setprecision(17)
            << "status=running\nmodel=synthetic_static_target_patch_3d\ncalibrated=false\nseed="
            << seed << "\nspeed_um_per_min=" << speed << "\nkill_per_contact_min=" << kill
            << "\ndt_min=" << dt
            << "\nduration_min=120\ntargets=200\neffectors=20\ntarget_radius_um=5\neffector_radius_um=3\npersistence_min=2\ndetach_per_contact_min=1\nrefractory_min=0.1\nhold_min="
            << clearance.hold_minutes << "\nshrink_min=" << clearance.shrink_minutes
            << "\nrecognition=1\nopen_domain=true\neffector_exclusion=false\ntarget_exclusive_binding=false\n";
        meta.close();
        const int stride = std::max(1, static_cast<int>(std::round(.25 / dt)));
        for (int step = 0; step <= steps; ++step) {
            const double t = step * dt;
            int alive = 0, dead = 0, removed = 0, outside = 0;
            std::vector<VisualCell> cells;
            for (std::size_t j = 0; j < patch.targets.size(); ++j) {
                const auto& cell = patch.targets[j];
                if (cell.state() == TumorState::alive)
                    ++alive;
                else if (cell.state() == TumorState::dead)
                    ++dead;
                else
                    ++removed;
                if (frames)
                    if (auto s = cell.obstacle())
                        cells.push_back({j, *s, 0, cell.state() == TumorState::dead ? 1 : 0});
            }
            for (std::size_t j = 0; j < patch.effectors.size(); ++j) {
                const auto p = patch.effectors[j].position();
                if (std::abs(p.x) > 45 || std::abs(p.y) > 45 || std::abs(p.z) > 69)
                    ++outside;
                if (frames)
                    cells.push_back({200 + j, {p, 3.}, 1});
            }
            double contact = 0, blocked = 0;
            for (const auto& s : telemetry) {
                contact += s.live_contact_minutes;
                blocked += s.blocked_dead_minutes;
            }
            counts << t << ',' << alive << ',' << dead << ',' << removed << ',' << contact << ','
                   << blocked << ',' << outside << '\n';
            if (frames && (step % stride == 0 || step == steps)) {
                std::ostringstream name;
                name << "frame_" << std::setw(6) << std::setfill('0') << step << ".vtp";
                std::ofstream f(out / name.str());
                write_vtp(f, cells);
                f.close();
                if (!f)
                    throw std::runtime_error("Frame write failed");
                files.push_back({t, name.str()});
            }
            if (step < steps)
                advance_combat_step(patch.targets, patch.effectors, patch.attacks, 3., dt,
                                    telemetry, 70., true, patch.releases);
        }
        counts.close();
        if (frames) {
            std::ofstream f(out / "cells.pvd");
            write_pvd(f, files);
            f.close();
            if (!f)
                throw std::runtime_error("Index write failed");
        }
        std::ofstream endpoints(out / "final_targets.csv");
        write_tumor_endpoints(endpoints, patch.targets);
        endpoints.close();
        if (!endpoints)
            throw std::runtime_error("Endpoint write failed");
        std::ofstream done(out / "complete.txt");
        done << "status=complete\n";
        done.close();
        if (!done)
            throw std::runtime_error("Completion write failed");
        std::cout << out << '\n';
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
