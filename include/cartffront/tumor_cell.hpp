#pragma once
#include "cartffront/geometry.hpp"
#include <optional>

namespace cartffront {
enum class TumorState { alive, dead, removed };

// Time is in minutes. Excluded volume is held constant, then decreases linearly during shrink.
struct ClearanceLaw {
    double hold_minutes;
    double shrink_minutes;
};

class TumorCell {
  public:
    TumorCell(Sphere initial, ClearanceLaw law, double recognition = 1.0);
    [[nodiscard]] double recognition() const {
        return recognition_;
    }
    bool mark_dead();
    void advance(double dt_minutes);
    [[nodiscard]] TumorState state() const {
        return state_;
    }
    [[nodiscard]] double volume_fraction() const;
    [[nodiscard]] std::optional<Sphere> obstacle() const;

  private:
    Sphere initial_;
    ClearanceLaw law_;
    double recognition_;
    TumorState state_{TumorState::alive};
    double dead_age_{};
};
}
