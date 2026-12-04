#include "cartffront/output.hpp"
#include <gtest/gtest.h>
#include <sstream>
#include <stdexcept>
#include <vector>
namespace cf = cartffront;
TEST(Output, WritesStableIdsRadiiTypesAndVertices) {
    const std::vector<cf::VisualCell> cells{{42, {{1, 2, 3}, 5}, 0}, {99, {{4, 5, 6}, 3}, 1}};
    std::ostringstream out;
    cf::write_vtp(out, cells);
    const auto xml = out.str();
    EXPECT_NE(xml.find("NumberOfPoints=\"2\" NumberOfVerts=\"2\""), std::string::npos);
    EXPECT_NE(xml.find("42 99"), std::string::npos);
    EXPECT_NE(xml.find("1 2 3\n4 5 6"), std::string::npos);
    EXPECT_NE(xml.find("Name=\"radius_um\""), std::string::npos);
    EXPECT_NE(xml.find("Name=\"cell_type\""), std::string::npos);
}
TEST(Output, SupportsEmptySnapshot) {
    std::ostringstream out;
    EXPECT_NO_THROW(cf::write_vtp(out, {}));
    EXPECT_NE(out.str().find("NumberOfPoints=\"0\""), std::string::npos);
}
TEST(Output, RejectsDuplicateIdsBeforeWriting) {
    const std::vector<cf::VisualCell> cells{{42, {{1, 2, 3}, 5}, 0}, {42, {{4, 5, 6}, 3}, 1}};
    std::ostringstream out;
    EXPECT_THROW(cf::write_vtp(out, cells), std::invalid_argument);
    EXPECT_TRUE(out.str().empty());
}
TEST(Output, RejectsInvalidVisualCell) {
    std::ostringstream out;
    const std::vector<cf::VisualCell> cells{{0, {{}, -1}, 0}};
    EXPECT_THROW(cf::write_vtp(out, cells), std::invalid_argument);
}
TEST(Output, WritesTimedCollection) {
    const std::vector<cf::FrameFile> frames{{0, "frame_0.vtp"}, {0.5, "frame_1.vtp"}};
    std::ostringstream out;
    cf::write_pvd(out, frames);
    EXPECT_NE(out.str().find("timestep=\"0.5\""), std::string::npos);
    EXPECT_NE(out.str().find("file=\"frame_1.vtp\""), std::string::npos);
}
TEST(Output, RejectsUnorderedTimesAndUnsafeFilenames) {
    std::ostringstream out;
    const std::vector<cf::FrameFile> unordered{{1, "a.vtp"}, {1, "b.vtp"}};
    EXPECT_THROW(cf::write_pvd(out, unordered), std::invalid_argument);
    const std::vector<cf::FrameFile> unsafe{{0, "../a.vtp"}};
    EXPECT_THROW(cf::write_pvd(out, unsafe), std::invalid_argument);
}
TEST(Output, ReportsStreamFailure) {
    std::ostringstream out;
    out.setstate(std::ios::badbit);
    EXPECT_THROW(cf::write_vtp(out, {}), std::runtime_error);
    EXPECT_THROW(cf::write_pvd(out, {}), std::runtime_error);
}

TEST(Output, ExportsDeadStateAndRejectsUnknownState) {
    std::vector<cf::VisualCell> cells{{42, {{1, 2, 3}, 5}, 0, 1}};
    std::ostringstream out;
    cf::write_vtp(out, cells);
    EXPECT_NE(out.str().find("Name=\"cell_state\" format=\"ascii\">\n1 "), std::string::npos);
    cells[0].state = 7;
    EXPECT_THROW(cf::write_vtp(out, cells), std::invalid_argument);
}

TEST(Output, TumorEndpointsRetainRemovedCellsAndOriginalIds) {
    std::vector<cf::TumorCell> tumor{cf::TumorCell({{}, 5}, {2, 4}, 0),
                                     cf::TumorCell({{10, 0, 0}, 5}, {2, 4}, .5),
                                     cf::TumorCell({{20, 0, 0}, 5}, {0, 0}, 1)};
    tumor[1].mark_dead();
    tumor[2].mark_dead();
    std::ostringstream out;
    cf::write_tumor_endpoints(out, tumor);
    EXPECT_EQ(out.str(), "cell_id,recognition,state\n0,0,alive\n1,0.5,dead\n2,1,removed\n");
    EXPECT_EQ(tumor[0].state(), cf::TumorState::alive);
    EXPECT_EQ(tumor[1].state(), cf::TumorState::dead);
    EXPECT_DOUBLE_EQ(tumor[1].volume_fraction(), 1);
}
TEST(Output, TumorEndpointsReportStreamFailureAndSupportEmptyTumor) {
    std::ostringstream good;
    cf::write_tumor_endpoints(good, {});
    EXPECT_EQ(good.str(), "cell_id,recognition,state\n");
    std::ostringstream bad;
    bad.setstate(std::ios::badbit);
    EXPECT_THROW(cf::write_tumor_endpoints(bad, {}), std::runtime_error);
}
