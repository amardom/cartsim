#include "cartffront/geometry.hpp"

#include <gtest/gtest.h>
#include <limits>
#include <stdexcept>

namespace cf = cartffront;

TEST(Distance, HandlesThreeDimensionsAndCoincidentPoints) {
    EXPECT_DOUBLE_EQ(cf::distance({1, 2, 3}, {4, 6, 15}), 13.0);
    EXPECT_DOUBLE_EQ(cf::distance({1, 2, 3}, {1, 2, 3}), 0.0);
}

TEST(Spheroid, EqualRadiiProduceOneCenteredCell) {
    const auto cells = cf::make_spheroid(5.0, 5.0);
    ASSERT_EQ(cells.size(), 1u);
    EXPECT_DOUBLE_EQ(cf::distance(cells[0].center, {}), 0.0);
    EXPECT_DOUBLE_EQ(cells[0].radius, 5.0);
}

TEST(Spheroid, RetainsTangentBoundaryCells) {
    const auto cells = cf::make_spheroid(15.0, 5.0);
    ASSERT_EQ(cells.size(), 7u);
    for (const auto& cell : cells) {
        EXPECT_LE(cf::distance(cell.center, {}) + cell.radius, 15.0);
    }
}

TEST(Spheroid, FiniteVolumesAreContainedAndDoNotOverlap) {
    const auto cells = cf::make_spheroid(50.0, 5.0);
    ASSERT_GT(cells.size(), 100u);
    for (std::size_t i = 0; i < cells.size(); ++i) {
        EXPECT_LE(cf::distance(cells[i].center, {}) + cells[i].radius, 50.0 + 1e-12);
        for (std::size_t j = i + 1; j < cells.size(); ++j) {
            EXPECT_GE(cf::distance(cells[i].center, cells[j].center),
                      cells[i].radius + cells[j].radius - 1e-12);
        }
    }
}

TEST(Spheroid, GeometryScalesWithLengthUnits) {
    const auto small = cf::make_spheroid(5.0, 0.5);
    const auto large = cf::make_spheroid(50.0, 5.0);
    ASSERT_EQ(small.size(), large.size());
    for (std::size_t i = 0; i < small.size(); ++i) {
        EXPECT_NEAR(large[i].center.x, 10.0 * small[i].center.x, 1e-12);
        EXPECT_NEAR(large[i].center.y, 10.0 * small[i].center.y, 1e-12);
        EXPECT_NEAR(large[i].center.z, 10.0 * small[i].center.z, 1e-12);
    }
}

TEST(Spheroid, RejectsInvalidRadii) {
    const double inf = std::numeric_limits<double>::infinity();
    const double nan = std::numeric_limits<double>::quiet_NaN();
    for (double bad : {0.0, -1.0, inf, nan}) {
        EXPECT_THROW((void)cf::make_spheroid(bad, 1.0), std::invalid_argument);
        EXPECT_THROW((void)cf::make_spheroid(10.0, bad), std::invalid_argument);
    }
    EXPECT_THROW((void)cf::make_spheroid(1.0, 2.0), std::invalid_argument);
}

TEST(Spheroid, RejectsOversizedRequestsBeforeIntegerConversion) {
    EXPECT_THROW((void)cf::make_spheroid(1e300, 1e-300), std::length_error);
}
