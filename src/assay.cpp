#include "cartffront/assay.hpp"
#include <cmath>
#include <stdexcept>

namespace cartffront {
namespace {
void validate(AssayState s) {
    if (!std::isfinite(s.live) || s.live < 0 || !std::isfinite(s.dead_reporter) ||
        s.dead_reporter < 0)
        throw std::invalid_argument("Require finite nonnegative assay state");
}
}
AssayState advance_assay(AssayState initial, AssayRates rates, double hours) {
    validate(initial);
    const auto [growth, kill, decay] = rates;
    if (!std::isfinite(growth + kill + decay) || growth < 0 || kill < 0 || decay < 0 ||
        !std::isfinite(hours) || hours < 0)
        throw std::invalid_argument("Require finite nonnegative assay rates and hours");
    if (hours == 0)
        return initial;
    const double a = growth - kill;
    const double live_factor = std::exp(a * hours), dead_factor = std::exp(-decay * hours);
    const double z = (a + decay) * hours;
    // exprel avoids cancellation and 0/0 near coincident exponents.
    const double integral = std::abs(z) < 1e-5
                                ? dead_factor * hours * (z == 0 ? 1.0 : std::expm1(z) / z)
                                : (live_factor - dead_factor) / (a + decay);
    AssayState result{initial.live * live_factor,
                      initial.dead_reporter * dead_factor + kill * initial.live * integral};
    if (!std::isfinite(result.live) || !std::isfinite(result.dead_reporter))
        throw std::overflow_error("Assay evolution exceeds finite range");
    return result;
}
double assay_fluorescence(AssayState state, double brightness) {
    validate(state);
    if (!std::isfinite(brightness) || brightness < 0 || brightness > 1)
        throw std::invalid_argument("Require dead brightness in [0,1]");
    const double value = state.live + brightness * state.dead_reporter;
    if (!std::isfinite(value))
        throw std::overflow_error("Assay fluorescence exceeds finite range");
    return value;
}
}
