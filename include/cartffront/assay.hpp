#pragma once

namespace cartffront {
// Rates are per hour; L and D are live and retained dead-reporter equivalents.
// dL/dt=(growth-kill)*L; dD/dt=kill*L-reporter_decay*D.
struct AssayRates {
    double growth_per_hour, kill_per_hour, reporter_decay_per_hour;
};
struct AssayState {
    double live{1}, dead_reporter{0};
};
AssayState advance_assay(AssayState initial, AssayRates rates, double hours);
// Assumed dead-reporter brightness relative to live signal, in [0,1].
double assay_fluorescence(AssayState state, double dead_brightness);
}
