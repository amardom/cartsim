#include "cartffront/microwell.hpp"
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <string>

int main(int argc, char** argv) {
    try {
        if (argc != 9)
            throw std::invalid_argument(
                "Usage: microwell_demo output.csv seed wells kill detach loss horizon v1");
        const std::filesystem::path output(argv[1]);
        const auto integer = [](const char* text) {
            const std::string s(text);
            if (s.empty() || s.find_first_not_of("0123456789") != std::string::npos)
                throw std::invalid_argument("Require unsigned integer");
            return std::stoull(s);
        };
        const auto real = [](const char* text) {
            std::size_t used = 0;
            const std::string s(text);
            const double x = std::stod(s, &used);
            if (used != s.size())
                throw std::invalid_argument("Invalid numeric suffix");
            return x;
        };
        const auto seed = integer(argv[2]), wells = integer(argv[3]);
        const cartffront::MicrowellRates rates{real(argv[4]), real(argv[5]), real(argv[6])};
        const double horizon = real(argv[7]);
        if (std::string(argv[8]) != "v1" || wells == 0 || wells > 1000000 ||
            seed > std::numeric_limits<std::uint64_t>::max() - (wells - 1))
            throw std::invalid_argument("Invalid schema, well count or seed range");
        (void)cartffront::sample_microwell(rates, horizon, seed);
        if (std::filesystem::exists(output))
            throw std::invalid_argument("Refuse to overwrite existing output");
        std::ofstream stream(output);
        stream.exceptions(std::ios::failbit | std::ios::badbit);
        stream << "well_id,seed,outcome,time_min\n" << std::setprecision(17);
        const char* names[]{"target_death", "detachment", "effector_death", "censored"};
        for (std::uint64_t i = 0; i < wells; ++i) {
            const auto result = cartffront::sample_microwell(rates, horizon, seed + i);
            stream << i << ',' << seed + i << ',' << names[static_cast<int>(result.event)] << ','
                   << result.time_min << '\n';
        }
        stream.close();
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
