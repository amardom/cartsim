#pragma once
#include <cstdint>
#include <optional>
#include <random>
#include <span>
#include "cartffront/motility.hpp"
#include "cartffront/tumor_cell.hpp"
#include "cartffront/telemetry.hpp"

namespace cartffront {
// Constant hazard per accumulated contact minute, with an independent random stream.
class AttackClock {
  public:
    AttackClock(double rate, std::uint64_t seed, std::uint64_t cell_id,
                std::uint32_t stream_tag = 0x4154544bu);
    // Effective hazard is rate*q; q=0 pauses exposure and random-number consumption.
    [[nodiscard]] double time_to_event(double recognition = 1.0) const;
    std::optional<double> expose(double contact_minutes, double recognition = 1.0);

  private:
    double sample_wait();
    double rate_;
    double remaining_;
    std::mt19937_64 rng_;
};

// Release accumulates live-contact time; refractory recovery uses physical time.
// Residual exponential waits carry across contacts.
struct ContactOutcome;
class ContactRelease {
  public:
    ContactRelease(double rate_per_min, double refractory_minutes, std::uint64_t seed,
                   std::uint64_t cell_id);
    [[nodiscard]] bool enabled() const {
        return enabled_;
    }
    [[nodiscard]] double cooldown() const {
        return cooldown_;
    }
    void elapse_cooldown(double minutes);

  private:
    AttackClock clock_;
    double refractory_;
    double cooldown_{};
    bool enabled_;
    friend struct ContactOutcome;
    friend ContactOutcome compete_contact(AttackClock&, ContactRelease&, double, double);
};
enum class ContactEvent { none, kill, release };
struct ContactOutcome {
    ContactEvent event;
    double elapsed_minutes;
};
ContactOutcome compete_contact(AttackClock& attack, ContactRelease& release, double minutes,
                               double recognition = 1.0);

// First-order split: start-of-step contacts and geometry; deaths commit at step end.
// Unrecognized targets remain obstacles. debris_blocks=false removes only dead-cell collisions.
void advance_combat_step(std::span<TumorCell> tumor, std::span<MotileCell> cart,
                         std::span<AttackClock> attacks, double cart_radius, double dt_minutes,
                         std::span<CellTelemetry> telemetry = {},
                         double initial_tumor_radius = 50.0, bool debris_blocks = true,
                         std::span<ContactRelease> releases = {});
}
