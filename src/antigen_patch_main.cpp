#include "cartffront/spatial_patch.hpp"
#include "cartffront/dual_antigen.hpp"
#include "cartffront/output.hpp"
#include <algorithm>
#include <array>
#include <charconv>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
using namespace cartffront;
namespace {
template <class T> T number(std::string_view s) {
    T value{};
    const auto result = std::from_chars(s.data(), s.data() + s.size(), value);
    if (result.ec != std::errc{} || result.ptr != s.data() + s.size())
        throw std::invalid_argument("Invalid numeric argument");
    return value;
}
std::ofstream file(const std::filesystem::path& p) {
    std::ofstream stream(p);
    stream.exceptions(std::ios::badbit | std::ios::failbit);
    stream << std::setprecision(17);
    return stream;
}
}
int main(int argc, char** argv) {
    try {
        if (argc != 8 && argc != 12)
            throw std::invalid_argument(
                "Usage: antigen_patch_demo NEW_OUTPUT A|B|OR SEED MAP_SEED DT DURATION FRAMES_0_OR_1 [A_ONLY B_ONLY BOTH NEITHER]");
        const std::filesystem::path out = argv[1];
        const auto strategy = parse_antigen_strategy(argv[2]);
        const auto seed = number<std::uint64_t>(argv[3]), map_seed = number<std::uint64_t>(argv[4]);
        const double dt = number<double>(argv[5]), duration = number<double>(argv[6]);
        const std::string flag = argv[7];
        if (!std::isfinite(dt) || dt < .001 || dt > .1 || !std::isfinite(duration) ||
            duration <= 0 || duration > 120 || (flag != "0" && flag != "1"))
            throw std::invalid_argument("Require dt [.001,.1], duration (0,120], frames 0 or 1");
        const int steps = static_cast<int>(std::round(duration / dt));
        if (std::abs(steps * dt - duration) > 1e-9)
            throw std::invalid_argument("dt must divide duration");
        std::array<std::size_t, 4> counts{50, 50, 50, 50};
        if (argc == 12)
            for (int j = 0; j < 4; ++j)
                counts[j] = number<std::size_t>(argv[8 + j]);
        std::size_t total = 0;
        for (auto n : counts) {
            if (n > 200 - total)
                throw std::invalid_argument("Class counts must sum to 200");
            total += n;
        }
        if (total != 200)
            throw std::invalid_argument("Class counts must sum to 200");
        const auto profiles = make_antigen_profiles(counts, map_seed);
        std::vector<double> q;
        for (auto p : profiles)
            q.push_back(antigen_recognition(p, strategy));
        auto patch = make_spatial_patch(seed, 6., 1., {2., 4.}, q);
        if (!std::filesystem::create_directory(out))
            throw std::runtime_error("Output already exists");
        const bool frames = flag == "1";
        auto map = file(out / "antigen_map.csv");
        map << "target_id,antigen_a,antigen_b,profile,effective_recognition\n";
        constexpr std::array<const char*, 4> labels{"A_only", "B_only", "both", "neither"};
        for (std::size_t i = 0; i < 200; ++i)
            map << i << ',' << profiles[i].a << ',' << profiles[i].b << ','
                << labels[antigen_class(profiles[i])] << ',' << q[i] << '\n';
        map.close();
        auto meta = file(out / "run.txt");
        meta
            << "schema=antigen_patch_v1\nstatus=configured\nmodel=synthetic_static_target_patch_3d\ncalibrated=false\nstrategy="
            << argv[2] << "\nseed=" << seed << "\nmap_seed=" << map_seed << "\ndt_min=" << dt
            << "\nduration_min=" << duration
            << "\ntargets=200\neffectors=20\nspeed_um_per_min=6\nkill_per_contact_min=1\nrecognition_rule=ideal_binary_single_or_max\npersistence_min=2\ndetach_per_contact_min=1\nrefractory_min=0.1\nhold_min=2\nshrink_min=4\nopen_domain=true\neffector_exclusion=false\ntarget_exclusive_binding=false\nantigen_evolution=false\n";
        meta.close();
        auto series = file(out / "counts.csv");
        series
            << "time_min,alive,dead,removed,live_contact_min,blocked_dead_min,outside_initial_box,alive_A_only,alive_B_only,alive_both,alive_neither\n";
        std::vector<CellTelemetry> telemetry(20);
        std::vector<FrameFile> files;
        const int stride = std::max(1, static_cast<int>(std::round(.25 / dt)));
        for (int step = 0; step <= steps; ++step) {
            const double t = step * dt;
            int alive = 0, dead = 0, removed = 0, outside = 0;
            std::array<int, 4> class_alive{};
            std::vector<VisualCell> visual;
            for (std::size_t i = 0; i < 200; ++i) {
                const auto& cell = patch.targets[i];
                if (cell.state() == TumorState::alive) {
                    ++alive;
                    ++class_alive[antigen_class(profiles[i])];
                } else if (cell.state() == TumorState::dead)
                    ++dead;
                else
                    ++removed;
                if (frames)
                    if (auto s = cell.obstacle())
                        visual.push_back({i, *s, 0, cell.state() == TumorState::dead ? 1 : 0});
            }
            for (std::size_t i = 0; i < 20; ++i) {
                const auto p = patch.effectors[i].position();
                if (std::abs(p.x) > 45 || std::abs(p.y) > 45 || std::abs(p.z) > 69)
                    ++outside;
                if (frames)
                    visual.push_back({200 + i, {p, 3.}, 1});
            }
            double contact = 0, blocked = 0;
            for (const auto& s : telemetry) {
                contact += s.live_contact_minutes;
                blocked += s.blocked_dead_minutes;
            }
            series << t << ',' << alive << ',' << dead << ',' << removed << ',' << contact << ','
                   << blocked << ',' << outside;
            for (auto n : class_alive)
                series << ',' << n;
            series << '\n';
            if (frames && (step % stride == 0 || step == steps)) {
                std::ostringstream name;
                name << "frame_" << std::setw(6) << std::setfill('0') << step << ".vtp";
                auto f = file(out / name.str());
                write_vtp(f, visual);
                f.close();
                files.push_back({t, name.str()});
            }
            if (step < steps)
                advance_combat_step(patch.targets, patch.effectors, patch.attacks, 3., dt,
                                    telemetry, 70., true, patch.releases);
        }
        series.close();
        if (frames) {
            auto index = file(out / "cells.pvd");
            write_pvd(index, files);
            index.close();
        }
        auto endpoints = file(out / "final_targets.csv");
        write_tumor_endpoints(endpoints, patch.targets);
        endpoints.close();
        auto done = file(out / "complete.txt");
        done << "status=complete\n";
        done.close();
        std::cout << out << '\n';
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
