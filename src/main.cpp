#include "cartffront/geometry.hpp"
#include "cartffront/motility.hpp"
#include "cartffront/output.hpp"
#include "cartffront/attack.hpp"
#include "cartffront/run_config.hpp"
#include "cartffront/recognition_map.hpp"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numbers>
#include <sstream>
#include <stdexcept>
#include <vector>

int main(int argc, char** argv) {
    try {
        std::vector<std::string_view> arguments;
        for (int i = 1; i < argc; ++i)
            arguments.emplace_back(argv[i]);
        const auto config = cartffront::parse_run_config(arguments);
        const auto started = std::chrono::steady_clock::now();
        const std::filesystem::path output = config.output_directory;
        if (!std::filesystem::create_directory(output))
            throw std::runtime_error("Output directory already exists; choose a new path");
        auto initial_tumor = cartffront::make_spheroid(50.0, 5.0);
        if (config.geometry == "irregular")
            initial_tumor = cartffront::make_irregular_spheroid(50.0, 5.0, initial_tumor.size(),
                                                                config.geometry_seed);
        const auto recognition = cartffront::make_recognition_map(
            initial_tumor, config.recognition_map, config.negative_count, config.recognition,
            config.map_seed);
        const auto negative_count = std::count(recognition.begin(), recognition.end(), 0.0);
        std::ofstream map_file(output / "recognition_map.csv");
        map_file << std::setprecision(17) << "cell_id,x_um,y_um,z_um,radius_um,recognition\n";
        for (std::size_t i = 0; i < initial_tumor.size(); ++i) {
            const auto& s = initial_tumor[i];
            map_file << i << ',' << s.center.x << ',' << s.center.y << ',' << s.center.z << ','
                     << s.radius << ',' << recognition[i] << '\n';
        }
        map_file.close();
        if (!map_file)
            throw std::runtime_error("Failed to write recognition map");
        std::vector<cartffront::VisualCell> initial_visual;
        for (std::size_t i = 0; i < initial_tumor.size(); ++i)
            initial_visual.push_back({i, initial_tumor[i], 0});
        std::ofstream geometry_file(output / "initial_tumor.vtp");
        cartffront::write_vtp(geometry_file, initial_visual);
        geometry_file.close();
        if (!geometry_file)
            throw std::runtime_error("Failed to write initial geometry");
        std::vector<cartffront::TumorCell> tumor;
        for (std::size_t i = 0; i < initial_tumor.size(); ++i)
            tumor.emplace_back(initial_tumor[i],
                               cartffront::ClearanceLaw{config.hold_minutes, config.shrink_minutes},
                               recognition[i]);
        constexpr int n_cart = 24;
        constexpr double cart_radius = 3.0;
        std::vector<cartffront::MotileCell> cart;
        std::vector<cartffront::AttackClock> attacks;
        std::vector<cartffront::ContactRelease> releases;
        for (int i = 0; i < n_cart; ++i) {
            const double z = 1.0 - 2.0 * (i + .5) / n_cart;
            const double phi = i * std::numbers::pi * (3 - std::sqrt(5.0));
            const double radial = std::sqrt(1 - z * z);
            cart.emplace_back(
                cartffront::Vec3{60 * radial * std::cos(phi), 60 * radial * std::sin(phi), 60 * z},
                6, 2, config.seed, tumor.size() + i);
            attacks.emplace_back(config.attack_rate_per_min, config.seed, tumor.size() + i);
            releases.emplace_back(config.detach_rate_per_min, config.refractory_minutes,
                                  config.seed, tumor.size() + i);
        }
        std::vector<cartffront::CellTelemetry> telemetry(cart.size());
        std::vector<cartffront::FrameFile> frames;
        std::ofstream metrics(output / "counts.csv");
        metrics
            << std::setprecision(17)
            << "time_min,alive,dead,removed,dead_volume_um3,mean_center_depth_um,max_center_depth_um,max_center_depth_ever_um,live_contact_min,moving_min,blocked_live_min,blocked_dead_min,idle_min,resident_min,depth_time_um_min,entries,exits,detachments\n";
        const double initial_volume = 4.0 / 3 * std::numbers::pi * 125;
        double deepest_ever = 0;
        const auto steps =
            static_cast<std::size_t>(std::ceil(config.duration_minutes / config.dt_minutes));
        for (std::size_t step = 0; step <= steps; ++step) {
            const double time = std::min(step * config.dt_minutes, config.duration_minutes);
            std::vector<cartffront::VisualCell> cells;
            std::size_t alive = 0, dead = 0, removed = 0;
            double dead_volume = 0;
            for (std::size_t i = 0; i < tumor.size(); ++i) {
                const auto state = tumor[i].state();
                if (state == cartffront::TumorState::alive)
                    ++alive;
                else if (state == cartffront::TumorState::dead) {
                    ++dead;
                    dead_volume += initial_volume * tumor[i].volume_fraction();
                } else
                    ++removed;
                if (config.frames)
                    if (auto sphere = tumor[i].obstacle())
                        cells.push_back(
                            {i, *sphere, 0, state == cartffront::TumorState::dead ? 1 : 0});
            }
            double depth_sum = 0, depth_max = 0;
            for (std::size_t i = 0; i < cart.size(); ++i) {
                const double depth =
                    std::max(0.0, 50 - cartffront::distance(cart[i].position(), {}));
                depth_sum += depth;
                depth_max = std::max(depth_max, depth);
                if (config.frames)
                    cells.push_back({tumor.size() + i, {cart[i].position(), cart_radius}, 1});
            }
            deepest_ever = std::max(deepest_ever, depth_max);
            cartffront::CellTelemetry total;
            for (const auto& stats : telemetry) {
                total.live_contact_minutes += stats.live_contact_minutes;
                total.moving_minutes += stats.moving_minutes;
                total.blocked_live_minutes += stats.blocked_live_minutes;
                total.blocked_dead_minutes += stats.blocked_dead_minutes;
                total.idle_minutes += stats.idle_minutes;
                total.resident_minutes += stats.resident_minutes;
                total.depth_time_um_min += stats.depth_time_um_min;
                total.entries += stats.entries;
                total.exits += stats.exits;
                total.detachments += stats.detachments;
            }
            metrics << time << ',' << alive << ',' << dead << ',' << removed << ',' << dead_volume
                    << ',' << depth_sum / cart.size() << ',' << depth_max << ',' << deepest_ever
                    << ',' << total.live_contact_minutes << ',' << total.moving_minutes << ','
                    << total.blocked_live_minutes << ',' << total.blocked_dead_minutes << ','
                    << total.idle_minutes << ',' << total.resident_minutes << ','
                    << total.depth_time_um_min << ',' << total.entries << ',' << total.exits << ','
                    << total.detachments << '\n';
            if (config.frames && (step % config.frame_stride == 0 || step == steps)) {
                std::ostringstream name;
                name << "frame_" << std::setw(6) << std::setfill('0') << step << ".vtp";
                std::ofstream file(output / name.str());
                cartffront::write_vtp(file, cells);
                file.close();
                if (!file)
                    throw std::runtime_error("Failed to close frame file");
                frames.push_back({time, name.str()});
            }
            if (step < steps) {
                const double next =
                    std::min((step + 1) * config.dt_minutes, config.duration_minutes);
                cartffront::advance_combat_step(tumor, cart, attacks, cart_radius, next - time,
                                                telemetry, 50, config.debris_blocks, releases);
            }
        }
        std::ofstream endpoints(output / "final_tumor.csv");
        cartffront::write_tumor_endpoints(endpoints, tumor);
        endpoints.close();
        if (!endpoints)
            throw std::runtime_error("Failed to close tumor endpoints");
        metrics.close();
        if (!metrics)
            throw std::runtime_error("Failed to write metrics");
        if (config.frames) {
            std::ofstream index(output / "cells.pvd");
            cartffront::write_pvd(index, frames);
            index.close();
            if (!index)
                throw std::runtime_error("Failed to close collection file");
        }
        std::ofstream individual(output / "cart_telemetry.csv");
        individual
            << std::setprecision(17)
            << "cell_id,live_contact_min,moving_min,blocked_live_min,blocked_dead_min,idle_min,resident_min,depth_time_um_min,entries,exits,detachments\n";
        for (std::size_t i = 0; i < telemetry.size(); ++i) {
            const auto& s = telemetry[i];
            individual << tumor.size() + i << ',' << s.live_contact_minutes << ','
                       << s.moving_minutes << ',' << s.blocked_live_minutes << ','
                       << s.blocked_dead_minutes << ',' << s.idle_minutes << ','
                       << s.resident_minutes << ',' << s.depth_time_um_min << ',' << s.entries
                       << ',' << s.exits << ',' << s.detachments << '\n';
        }
        individual.close();
        if (!individual)
            throw std::runtime_error("Failed to write individual telemetry");
        const double elapsed =
            std::chrono::duration<double>(std::chrono::steady_clock::now() - started).count();
        std::ofstream metadata(output / "run.txt");
        metadata
            << std::setprecision(17) << "prototype=contact_killing_demo\nseed=" << config.seed
            << "\ndt_min=" << config.dt_minutes << "\nduration_min=" << config.duration_minutes
            << "\ngeometry=" << config.geometry << "\ngeometry_seed=" << config.geometry_seed
            << "\ngeometry_mc_sweeps=" << (config.geometry == "irregular" ? 200 : 0)
            << "\nframe_stride=" << config.frame_stride << "\nframes=" << config.frames
            << "\nruntime_seconds=" << elapsed
            << "\ntumor_radius_um=50\ntumor_cell_radius_um=5\ncart_radius_um=3\ncart_count=24\nspeed_um_per_min=6\npersistence_min=2\nattack_rate_per_min="
            << config.attack_rate_per_min << "\nhold_min=" << config.hold_minutes
            << "\nshrink_min=" << config.shrink_minutes
            << "\ndebris_blocks=" << config.debris_blocks
            << "\ndetach_rate_per_min=" << config.detach_rate_per_min
            << "\nrecognition_map=" << config.recognition_map << "\nmap_seed=" << config.map_seed
            << "\nnegative_count_requested=" << config.negative_count
            << "\nnegative_count=" << negative_count
            << "\npositive_count=" << recognition.size() - negative_count
            << "\nrecognition=" << config.recognition
            << "\nrecognition_model=effective_contact_hazard_multiplier"
            << "\nrefractory_min=" << config.refractory_minutes << "\ncalibrated=false\n";
        metadata.close();
        if (!metadata)
            throw std::runtime_error("Failed to write run metadata");
        std::cout << "Completed " << steps << " steps in " << elapsed << " s: " << output << '\n';
    } catch (const std::exception& e) {
        std::cerr
            << "Error: " << e.what()
            << "\nUsage: cartffront NEW_OUTPUT_DIRECTORY [--geometry cubic|irregular] [--geometry-seed UINT64] [--frame-stride N] [--dt MIN] [--duration MIN] [--seed UINT64] [--hold MIN] [--shrink MIN] [--attack-rate PER_MIN] [--recognition Q_IN_0_1] [--recognition-map uniform|dispersed|core|shell] [--negative-count N] [--map-seed UINT64] [--detach-rate PER_MIN] [--refractory MIN] [--no-frames] [--pass-through-debris]\n";
        return 1;
    }
}
