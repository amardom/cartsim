#include "cartffront/video_export.hpp"
#include <gtest/gtest.h>
using namespace cartffront;
TEST(VideoExport, EveryEarlySolverStateIsAvailable) {
    for (std::size_t step = 0; step <= 1200; ++step)
        EXPECT_TRUE(dense_video_frame_due(step, 14400, .05, 5));
}
TEST(VideoExport, LaterGridRetainsRealQuarterMinuteStates) {
    EXPECT_FALSE(dense_video_frame_due(1201, 14400, .05, 5));
    EXPECT_TRUE(dense_video_frame_due(1205, 14400, .05, 5));
}
TEST(VideoExport, FinalFrameIncludedOffRegularStride) {
    EXPECT_TRUE(dense_video_frame_due(14401, 14401, .05, 5));
}
TEST(VideoExport, NoExtraLaterStatesAreInvented) {
    for (std::size_t step = 1201; step < 14400; ++step)
        if (step % 5 != 0)
            EXPECT_FALSE(dense_video_frame_due(step, 14400, .05, 5));
}
TEST(VideoExport, InvalidGridRejected) {
    EXPECT_THROW(dense_video_frame_due(2, 1, .05, 5), std::invalid_argument);
    EXPECT_THROW(dense_video_frame_due(0, 1, 0, 5), std::invalid_argument);
    EXPECT_THROW(dense_video_frame_due(0, 1, .05, 0), std::invalid_argument);
}
