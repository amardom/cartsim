#include "cartffront/spatial_regrowth.hpp"
#include "cartffront/output.hpp"
#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
using namespace cartffront;
int main(int argc, char** argv) {
    try {
        if (argc != 9 && argc != 10)
            throw std::invalid_argument(
                "Usage: spatial_regrowth_demo NEW_OUTPUT SEED DIVISION LOSS DT DURATION FRAMES_0_OR_1 v1 | ... v2 EFFECTORS");
        const std::filesystem::path out = argv[1];
        const auto seed = std::stoull(argv[2]);
        const double g = std::stod(argv[3]), mu = std::stod(argv[4]), dt = std::stod(argv[5]),
                     duration = std::stod(argv[6]);
        const bool dose_protocol = argc == 10;
        if (std::string(argv[8]) != (dose_protocol ? "v2" : "v1"))
            throw std::invalid_argument("Protocol/argument count mismatch");
        std::size_t initial_effectors = 20;
        if (dose_protocol) {
            const std::string token = argv[9];
            if (token.empty() || token.find_first_not_of("0123456789") != std::string::npos)
                throw std::invalid_argument("Effector dose must be an unsigned integer");
            initial_effectors = std::stoull(token);
            if (initial_effectors > 1000)
                throw std::invalid_argument("Effector dose exceeds resource limit (1000)");
        }
        const std::string flag = argv[7];
        if (!std::isfinite(dt) || dt < .001 || dt > .1 || !std::isfinite(duration) ||
            duration <= 0 || duration > 720 || (flag != "0" && flag != "1"))
            throw std::invalid_argument("Invalid time/output settings");
        const int steps = static_cast<int>(std::round(duration / dt));
        if (std::abs(steps * dt - duration) > 1e-8)
            throw std::invalid_argument("dt must divide duration");
        const bool frames = flag == "1";
        const ClearanceLaw clearance{2, 4};
        SpatialRegrowth simulation(make_spatial_patch(seed, 6, 1, clearance, {}, initial_effectors),
                                   clearance, {g, mu, 10000, 32}, seed);
        if (!std::filesystem::create_directory(out))
            throw std::runtime_error("Output already exists");
        std::ofstream meta(out / "run.txt");
        meta.exceptions(std::ios::failbit | std::ios::badbit);
        meta
            << std::setprecision(17)
            << "schema=" << (dose_protocol ? "spatial_regrowth_v2" : "spatial_regrowth_v1")
            << "\ncalibrated=false\nseed=" << seed << "\ndivision_per_min=" << g
            << "\nloss_per_min=" << mu << "\ndt_min=" << dt << "\nduration_min=" << duration
            << "\ntargets=200\neffectors=" << initial_effectors
            << "\nspeed_um_per_min=6\nkill_per_contact_min=1\nopen_domain=true\neffector_exclusion=false\nmax_targets=10000\nplacement_trials=32\n";
        meta.close();
        if (dose_protocol) {
            std::ofstream initial(out / "initial_effectors.csv");
            initial.exceptions(std::ios::failbit | std::ios::badbit);
            initial << std::setprecision(17) << "effector_id,x,y,z,motion_stream_id\n";
            for (std::size_t j = 0; j < initial_effectors; ++j) {
                const auto v = simulation.patch().effectors[j].position();
                initial << j << ',' << v.x << ',' << v.y << ',' << v.z << ',' << 200 + j << '\n';
            }
            initial.close();
        }
        std::ofstream counts(out / "counts.csv");
        counts.exceptions(std::ios::failbit | std::ios::badbit);
        counts
            << std::setprecision(17)
            << "time_min,alive,dead,removed,births,alive_effectors,lost_effectors,birth_attempts,blocked_births,outside_initial_box\n";
        std::vector<FrameFile> files;
        const int stride = std::max(1, static_cast<int>(std::round(2. / dt)));
        for (int step = 0; step <= steps; ++step) {
            const double t = step * dt;
            const auto& p = simulation.patch();
            std::size_t alive = 0, dead = 0, removed = 0, effectors = 0, outside = 0;
            std::vector<VisualCell> cells;
            for (std::size_t j = 0; j < p.targets.size(); ++j) {
                const auto& c = p.targets[j];
                if (c.state() == TumorState::alive)
                    ++alive;
                else if (c.state() == TumorState::dead)
                    ++dead;
                else
                    ++removed;
                if (frames)
                    if (auto s = c.obstacle())
                        cells.push_back({j, *s, 0, c.state() == TumorState::alive ? 0 : 1});
            }
            for (std::size_t j = 0; j < p.effectors.size(); ++j)
                if (simulation.living_effectors()[j]) {
                    ++effectors;
                    const auto v = p.effectors[j].position();
                    if (std::abs(v.x) > 45 || std::abs(v.y) > 45 || std::abs(v.z) > 69)
                        ++outside;
                    if (frames)
                        cells.push_back({1000000000 + j, {v, 3}, 1, 0});
                }
            counts << t << ',' << alive << ',' << dead << ',' << removed << ','
                   << p.targets.size() - 200 << ',' << effectors << ','
                   << initial_effectors - effectors << ',' << simulation.birth_attempts() << ','
                   << simulation.blocked_births() << ',' << outside << '\n';
            if (frames && (step % stride == 0 || step == steps)) {
                std::ostringstream name;
                name << "frame_" << std::setw(6) << std::setfill('0') << step << ".vtp";
                std::ofstream f(out / name.str());
                write_vtp(f, cells);
                files.push_back({t, name.str()});
            }
            if (step < steps)
                simulation.advance(dt);
        }
        counts.close();
        std::ofstream lineage(out / "lineages.csv");
        lineage.exceptions(std::ios::failbit | std::ios::badbit);
        lineage << std::setprecision(17)
                << "id,parent,founder,birth_min,x,y,z,radius,recognition\n";
        for (std::size_t j = 0; j < simulation.lineages().size(); ++j) {
            const auto& l = simulation.lineages()[j];
            lineage << j << ',';
            if (l.parent != std::numeric_limits<std::size_t>::max())
                lineage << l.parent;
            lineage << ',' << l.founder << ',' << l.birth_min << ',' << l.initial.center.x << ','
                    << l.initial.center.y << ',' << l.initial.center.z << ',' << l.initial.radius
                    << ',' << simulation.patch().targets[j].recognition() << '\n';
        }
        lineage.close();
        std::ofstream events(out / "events.csv");
        events.exceptions(std::ios::failbit | std::ios::badbit);
        events << std::setprecision(17) << "time_min,event,id,parent\n";
        for (const auto& e : simulation.events())
            events << e.time_min << ',' << e.kind << ',' << e.id << ',' << e.parent << '\n';
        events.close();
        std::ofstream endpoints(out / "final_targets.csv");
        write_tumor_endpoints(endpoints, simulation.patch().targets);
        endpoints.close();
        if (!endpoints)
            throw std::runtime_error("Endpoint write failed");
        if (frames) {
            std::ofstream f(out / "cells.pvd");
            write_pvd(f, files);
            f.close();
            if (!f)
                throw std::runtime_error("Index write failed");
        }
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
