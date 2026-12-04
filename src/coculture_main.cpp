#include "cartffront/coculture_run.hpp"
#include <exception>
#include <iostream>
int main(int argc, char** argv) {
    try {
        std::vector<std::string_view> args;
        for (int i = 1; i < argc; ++i)
            args.emplace_back(argv[i]);
        cartffront::run_coculture(cartffront::parse_coculture_run(args));
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
