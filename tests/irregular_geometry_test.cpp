#include "cartsim/geometry.hpp"
#include <gtest/gtest.h>
#include <cmath>
#include <limits>
#include <stdexcept>
TEST(IrregularGeometry, PreservesCountRadiusEnvelopeAndExcludedVolumes) {
    const auto cells = cartsim::make_irregular_spheroid(50, 5, 389, 2026);
    ASSERT_EQ(cells.size(), 389u);
    for (std::size_t i = 0; i < cells.size(); ++i) {
        EXPECT_DOUBLE_EQ(cells[i].radius, 5);
        EXPECT_LE(cartsim::distance(cells[i].center, {}) + 5, 50 + 1e-12);
        for (std::size_t j = 0; j < i; ++j)
            EXPECT_GE(cartsim::distance(cells[i].center, cells[j].center), 10 - 1e-12);
    }
}
TEST(IrregularGeometry, SeedReproducesArchitectureAndSeparatesRealizations) {
    const auto a = cartsim::make_irregular_spheroid(50, 5, 100, 1, 30);
    const auto b = cartsim::make_irregular_spheroid(50, 5, 100, 1, 30);
    const auto c = cartsim::make_irregular_spheroid(50, 5, 100, 2, 30);
    double change = 0;
    for (std::size_t i = 0; i < a.size(); ++i) {
        EXPECT_DOUBLE_EQ(cartsim::distance(a[i].center, b[i].center), 0);
        change += cartsim::distance(a[i].center, c[i].center);
    }
    EXPECT_GT(change, 100);
}
TEST(IrregularGeometry, MonteCarloBreaksInitialLatticePositions) {
    const auto lattice = cartsim::make_irregular_spheroid(50, 5, 100, 2026, 0);
    const auto mixed = cartsim::make_irregular_spheroid(50, 5, 100, 2026, 30);
    int moved = 0;
    for (std::size_t i = 0; i < mixed.size(); ++i)
        if (cartsim::distance(lattice[i].center, mixed[i].center) > 1)
            ++moved;
    EXPECT_GT(moved, 80);
}
TEST(IrregularGeometry, LengthScalingPreservesNormalizedGeometry) {
    const auto a = cartsim::make_irregular_spheroid(50, 5, 100, 2026, 30);
    const auto b = cartsim::make_irregular_spheroid(5, .5, 100, 2026, 30);
    ASSERT_EQ(a.size(), b.size());
    for (std::size_t i = 0; i < a.size(); ++i) {
        EXPECT_NEAR(a[i].center.x, 10 * b[i].center.x, 1e-12);
        EXPECT_NEAR(a[i].center.y, 10 * b[i].center.y, 1e-12);
        EXPECT_NEAR(a[i].center.z, 10 * b[i].center.z, 1e-12);
    }
}
TEST(IrregularGeometry, SingleCellAndEmptyRequestAreWellDefined) {
    const auto cell = cartsim::make_irregular_spheroid(5, 5, 1, 42);
    ASSERT_EQ(cell.size(), 1u);
    EXPECT_DOUBLE_EQ(cartsim::distance(cell[0].center, {}), 0);
    EXPECT_TRUE(cartsim::make_irregular_spheroid(50, 5, 0, 42).empty());
}
TEST(IrregularGeometry, RejectsInvalidOrUnsupportedRequests) {
    EXPECT_THROW((void)cartsim::make_irregular_spheroid(5, 6, 1, 42), std::invalid_argument);
    EXPECT_THROW((void)cartsim::make_irregular_spheroid(50, 0, 1, 42), std::invalid_argument);
    EXPECT_THROW((void)cartsim::make_irregular_spheroid(std::numeric_limits<double>::quiet_NaN(),
                                                           5, 1, 42),
                 std::invalid_argument);
    EXPECT_THROW((void)cartsim::make_irregular_spheroid(5, 5, 2, 42), std::length_error);
    EXPECT_THROW((void)cartsim::make_irregular_spheroid(1e300, 1e-300, 1, 42),
                 std::length_error);
}
