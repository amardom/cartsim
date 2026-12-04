#include "cartffront/tumor_cell.hpp"
#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace cartffront {
TumorCell::TumorCell(Sphere initial, ClearanceLaw law, double recognition)
    : initial_(initial), law_(law), recognition_(recognition) {
    if (!std::isfinite(recognition) || recognition < 0 || recognition > 1)
        throw std::invalid_argument("Require finite recognition in [0,1]");
    if (!std::isfinite(initial.center.x) || !std::isfinite(initial.center.y) ||
        !std::isfinite(initial.center.z) || !std::isfinite(initial.radius) || initial.radius <= 0 ||
        !std::isfinite(law.hold_minutes) || !std::isfinite(law.shrink_minutes) ||
        law.hold_minutes < 0 || law.shrink_minutes < 0 ||
        !std::isfinite(law.hold_minutes + law.shrink_minutes))
        throw std::invalid_argument("Invalid tumor sphere or clearance durations");
}
bool TumorCell::mark_dead() {
    if (state_ != TumorState::alive)
        return false;
    state_ = law_.hold_minutes + law_.shrink_minutes == 0 ? TumorState::removed : TumorState::dead;
    return true;
}
void TumorCell::advance(double dt) {
    if (!std::isfinite(dt) || dt < 0)
        throw std::invalid_argument("Require finite dt >= 0");
    if (state_ != TumorState::dead)
        return;
    const double total = law_.hold_minutes + law_.shrink_minutes;
    if (dt >= total - dead_age_) {
        dead_age_ = total;
        state_ = TumorState::removed;
    } else {
        dead_age_ += dt;
    }
}
double TumorCell::volume_fraction() const {
    if (state_ == TumorState::alive)
        return 1;
    if (state_ == TumorState::removed)
        return 0;
    if (dead_age_ <= law_.hold_minutes)
        return 1;
    return std::clamp(1 - (dead_age_ - law_.hold_minutes) / law_.shrink_minutes, 0.0, 1.0);
}
std::optional<Sphere> TumorCell::obstacle() const {
    if (state_ == TumorState::removed)
        return std::nullopt;
    return Sphere{initial_.center, initial_.radius * std::cbrt(volume_fraction())};
}
}
