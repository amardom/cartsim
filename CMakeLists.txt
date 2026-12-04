cmake_minimum_required(VERSION 3.20)
project(cartffront_sucio VERSION 0.1.0 LANGUAGES CXX)

add_library(cartffront_core
    # Geometry, cell state and local interactions.
    src/geometry.cpp
    src/motility.cpp
    src/contact.cpp
    src/tumor_cell.cpp
    src/attack.cpp
    src/recognition_map.cpp
    src/dual_antigen.cpp
    # Well-mixed and spatial models.
    src/assay.cpp
    src/coculture_pair.cpp
    src/coculture.cpp
    src/coculture_run.cpp
    src/spatial_patch.cpp
    src/spatial_regrowth.cpp
    # Configuration, output and diagnostics.
    src/run_config.cpp
    src/output.cpp
    src/telemetry.cpp
)
target_compile_features(cartffront_core PUBLIC cxx_std_20)
target_include_directories(cartffront_core PUBLIC include)

option(CARTFFRONT_ENABLE_COVERAGE "Instrument project C++ targets with GCC gcov" OFF)
option(CARTFFRONT_ENABLE_SANITIZERS "Enable AddressSanitizer and UndefinedBehaviorSanitizer" OFF)
if(CARTFFRONT_ENABLE_COVERAGE AND CARTFFRONT_ENABLE_SANITIZERS)
    message(FATAL_ERROR "Use separate coverage and sanitizer builds")
endif()
if(CARTFFRONT_ENABLE_COVERAGE)
    if(NOT CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
        message(FATAL_ERROR "Coverage configuration requires GCC/gcov")
    endif()
    target_compile_options(cartffront_core PUBLIC --coverage -O0 -g)
    target_link_options(cartffront_core PUBLIC --coverage)
endif()
if(CARTFFRONT_ENABLE_SANITIZERS)
    if(NOT CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
        message(FATAL_ERROR "Sanitizers require GCC or Clang")
    endif()
    target_compile_options(cartffront_core PUBLIC -fsanitize=address,undefined -fno-omit-frame-pointer)
    target_link_options(cartffront_core PUBLIC -fsanitize=address,undefined)
endif()
if(CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
    target_compile_options(cartffront_core PRIVATE -Wall -Wextra -Wpedantic)
endif()

add_executable(cartffront src/main.cpp)
target_link_libraries(cartffront PRIVATE cartffront_core)

add_executable(coculture_demo src/coculture_main.cpp)
target_link_libraries(coculture_demo PRIVATE cartffront_core)

add_executable(spatial_patch_demo src/spatial_patch_main.cpp)
target_link_libraries(spatial_patch_demo PRIVATE cartffront_core)

add_executable(antigen_patch_demo src/antigen_patch_main.cpp)
target_link_libraries(antigen_patch_demo PRIVATE cartffront_core)

add_executable(spatial_regrowth_demo src/spatial_regrowth_main.cpp)
target_link_libraries(spatial_regrowth_demo PRIVATE cartffront_core)

add_executable(microwell_demo src/microwell_main.cpp)
target_link_libraries(microwell_demo PRIVATE cartffront_core)

include(CTest)
if(BUILD_TESTING)
    find_package(GTest CONFIG QUIET)
    if(NOT GTest_FOUND)
        set(CARTFFRONT_GTEST_SOURCE_DIR "" CACHE PATH "Local GoogleTest source directory")
        if(NOT CARTFFRONT_GTEST_SOURCE_DIR AND EXISTS "/usr/src/googletest/CMakeLists.txt")
            set(CARTFFRONT_GTEST_SOURCE_DIR "/usr/src/googletest")
        endif()
        if(NOT EXISTS "${CARTFFRONT_GTEST_SOURCE_DIR}/CMakeLists.txt")
            message(FATAL_ERROR "GoogleTest required. Install it or set CARTFFRONT_GTEST_SOURCE_DIR.")
        endif()
        add_subdirectory("${CARTFFRONT_GTEST_SOURCE_DIR}" "${CMAKE_BINARY_DIR}/googletest" EXCLUDE_FROM_ALL)
    endif()
    add_executable(cartffront_tests
        # Geometry, cell state and local interactions.
        tests/geometry_test.cpp
        tests/motility_test.cpp
        tests/contact_test.cpp
        tests/contact_release_test.cpp
        tests/tumor_cell_test.cpp
        tests/attack_test.cpp
        tests/recognition_test.cpp
        tests/recognition_map_test.cpp
        tests/dual_antigen_test.cpp
        tests/debris_ablation_test.cpp
        tests/irregular_geometry_test.cpp
        # Well-mixed and spatial models.
        tests/assay_test.cpp
        tests/coculture_pair_test.cpp
        tests/microwell_test.cpp
        tests/coculture_test.cpp
        tests/coculture_run_test.cpp
        tests/coculture_growth_test.cpp
        tests/coculture_loss_test.cpp
        tests/effector_expansion_test.cpp
        tests/target_challenge_test.cpp
        tests/spatial_patch_test.cpp
        tests/spatial_regrowth_test.cpp
        tests/spatial_dose_test.cpp
        # Configuration, output and numerical invariants.
        tests/run_config_test.cpp
        tests/output_test.cpp
        tests/telemetry_test.cpp
        tests/numerical_robustness_test.cpp
        tests/numerical_reference_test.cpp
    )
    target_link_libraries(cartffront_tests PRIVATE cartffront_core GTest::gtest_main)
    include(GoogleTest)
    gtest_discover_tests(cartffront_tests PROPERTIES LABELS "core")

    # Share the same export-test target with its standalone configuration.
    add_subdirectory(tests/video_export)
endif()
