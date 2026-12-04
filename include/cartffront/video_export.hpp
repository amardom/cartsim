#pragma once
#include <cmath>
#include <cstddef>
#include <stdexcept>
namespace cartffront {
inline bool dense_video_frame_due(std::size_t step, std::size_t steps, double dt,
                                  std::size_t stride) {
    if (step > steps || !std::isfinite(dt) || dt <= 0 || stride == 0 || !std::isfinite(step * dt))
        throw std::invalid_argument("Invalid video export grid");
    return step * dt <= 60. + 1e-9 || step % stride == 0 || step == steps;
}
}
