#include "cartffront/run_config.hpp"
#include <charconv>
#include <cmath>
#include <stdexcept>
#include <unordered_set>
namespace cartffront {
namespace {
template <class T> T parse_number(std::string_view text) {
    T value{};
    const auto [end, error] = std::from_chars(text.data(), text.data() + text.size(), value);
    if (error != std::errc{} || end != text.data() + text.size() || text.empty())
        throw std::invalid_argument("Invalid numeric option");
    return value;
}
}
RunConfig parse_run_config(std::span<const std::string_view> args) {
    if (args.empty() || args[0].empty() || args[0].starts_with("--"))
        throw std::invalid_argument("A new output directory is required");
    RunConfig config;
    config.output_directory = args[0];
    std::unordered_set<std::string_view> seen;
    for (std::size_t i = 1; i < args.size(); ++i) {
        const auto key = args[i];
        if (!seen.insert(key).second)
            throw std::invalid_argument("Duplicate option");
        if (key == "--no-frames") {
            config.frames = false;
            continue;
        }
        if (key == "--pass-through-debris") {
            config.debris_blocks = false;
            continue;
        }
        if (key != "--dt" && key != "--duration" && key != "--seed" && key != "--hold" &&
            key != "--shrink" && key != "--attack-rate" && key != "--recognition" &&
            key != "--recognition-map" && key != "--negative-count" && key != "--map-seed" &&
            key != "--detach-rate" && key != "--refractory" && key != "--geometry" &&
            key != "--geometry-seed" && key != "--frame-stride")
            throw std::invalid_argument("Unknown option");
        if (++i == args.size())
            throw std::invalid_argument("Missing option value");
        if (key == "--geometry")
            config.geometry = std::string(args[i]);
        else if (key == "--geometry-seed")
            config.geometry_seed = parse_number<std::uint64_t>(args[i]);
        else if (key == "--frame-stride")
            config.frame_stride = parse_number<std::size_t>(args[i]);
        else if (key == "--seed")
            config.seed = parse_number<std::uint64_t>(args[i]);
        else if (key == "--dt")
            config.dt_minutes = parse_number<double>(args[i]);
        else if (key == "--duration")
            config.duration_minutes = parse_number<double>(args[i]);
        else if (key == "--hold")
            config.hold_minutes = parse_number<double>(args[i]);
        else if (key == "--shrink")
            config.shrink_minutes = parse_number<double>(args[i]);
        else if (key == "--attack-rate")
            config.attack_rate_per_min = parse_number<double>(args[i]);
        else if (key == "--recognition-map")
            config.recognition_map = std::string(args[i]);
        else if (key == "--negative-count")
            config.negative_count = parse_number<std::size_t>(args[i]);
        else if (key == "--map-seed")
            config.map_seed = parse_number<std::uint64_t>(args[i]);
        else if (key == "--recognition")
            config.recognition = parse_number<double>(args[i]);
        else if (key == "--detach-rate")
            config.detach_rate_per_min = parse_number<double>(args[i]);
        else
            config.refractory_minutes = parse_number<double>(args[i]);
    }
    if (!std::isfinite(config.dt_minutes) || config.dt_minutes <= 0 ||
        !std::isfinite(config.duration_minutes) || config.duration_minutes <= 0 ||
        config.duration_minutes / config.dt_minutes > 10000000)
        throw std::invalid_argument(
            "Require finite positive dt/duration and at most 10 million steps");
    if (!std::isfinite(config.hold_minutes) || config.hold_minutes < 0 ||
        !std::isfinite(config.shrink_minutes) || config.shrink_minutes < 0 ||
        !std::isfinite(config.hold_minutes + config.shrink_minutes))
        throw std::invalid_argument("Clearance durations must be finite and nonnegative");
    if (!std::isfinite(config.attack_rate_per_min) || config.attack_rate_per_min < 0)
        throw std::invalid_argument("Attack rate must be finite and nonnegative");
    if (!std::isfinite(config.recognition) || config.recognition < 0 || config.recognition > 1)
        throw std::invalid_argument("Require finite recognition in [0,1]");
    if (config.recognition_map != "uniform" && config.recognition_map != "dispersed" &&
        config.recognition_map != "core" && config.recognition_map != "shell")
        throw std::invalid_argument("Unknown recognition map");
    if ((config.recognition_map == "uniform" && config.negative_count != 0) ||
        (config.recognition_map != "uniform" && config.recognition == 0))
        throw std::invalid_argument(
            "Uniform map requires zero negative-count; spatial maps require positive recognition");
    if (!std::isfinite(config.detach_rate_per_min) || config.detach_rate_per_min < 0 ||
        !std::isfinite(config.refractory_minutes) || config.refractory_minutes <= 0)
        throw std::invalid_argument("Require finite detach rate >= 0 and refractory duration > 0");
    if ((config.geometry != "cubic" && config.geometry != "irregular") || config.frame_stride == 0)
        throw std::invalid_argument("Require geometry cubic/irregular and frame stride >= 1");
    return config;
}
}
