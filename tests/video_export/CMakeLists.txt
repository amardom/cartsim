cmake_minimum_required(VERSION 3.20)

# Standalone builds remain available for historical export verification.
# The parent build already configures CTest and provides GoogleTest.
if(CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR)
    project(cartffront_video_export_tests LANGUAGES CXX)
    find_package(GTest CONFIG REQUIRED)
    include(CTest)
endif()

if(BUILD_TESTING)
    add_executable(video_export_tests ../video_export_cadence_test.cpp)
    target_compile_features(video_export_tests PRIVATE cxx_std_20)
    target_include_directories(video_export_tests PRIVATE ../../include)
    target_link_libraries(video_export_tests PRIVATE GTest::gtest_main)
    if(TARGET cartffront_core)
        # Inherit the main build's sanitizer/coverage flags and C++ requirements.
        target_link_libraries(video_export_tests PRIVATE cartffront_core)
    endif()
    include(GoogleTest)
    gtest_discover_tests(video_export_tests PROPERTIES LABELS "export")
endif()
