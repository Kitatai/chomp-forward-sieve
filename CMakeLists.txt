cmake_minimum_required(VERSION 3.15)
project(chomp-forward-sieve CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
option(CHOMP_NATIVE "Optimize for the build machine CPU" OFF)
if(CHOMP_NATIVE)
    add_compile_options(-march=native)
endif()
set(CHOMP_N_GRID_SIZE 10 CACHE STRING "Maximum board height")
set(CHOMP_M_GRID_SIZE 42 CACHE STRING "Maximum board width")

include_directories(${PROJECT_SOURCE_DIR}/include)

add_library(ferrers_key src/ferrers_key.cpp)
add_library(memo_table src/memo_table.cpp)
add_library(row_state src/row_state.cpp)
add_library(search src/search.cpp)
add_library(solve src/solve.cpp)

add_executable(chomp_enum src/main.cpp)
add_library(forward_sieve src/forward_sieve.cpp)
add_library(core_family src/core_family.cpp)
add_executable(chomp_four_research experiments/four_row_rolling.cpp)
add_executable(chomp_durfee_research experiments/durfee_oracle.cpp)
add_executable(chomp_rectangle_research experiments/durfee_rectangle_oracle.cpp)
add_executable(chomp_core experiments/core_main.cpp)
target_link_libraries(chomp_core core_family)
add_executable(chomp_forward experiments/forward_main.cpp)
target_link_libraries(chomp_forward forward_sieve)
add_executable(chomp_segmented experiments/segmented_forward.cpp)
target_link_libraries(chomp_segmented forward_sieve)
find_package(Threads REQUIRED)
add_executable(chomp_parallel_research experiments/parallel_replay.cpp)
target_link_libraries(chomp_parallel_research forward_sieve Threads::Threads)

foreach(target ferrers_key memo_table row_state search solve chomp_enum forward_sieve chomp_forward)
    target_compile_definitions(${target} PRIVATE
        CHOMP_N_GRID_SIZE=${CHOMP_N_GRID_SIZE} CHOMP_M_GRID_SIZE=${CHOMP_M_GRID_SIZE})
endforeach()

target_link_libraries(chomp_enum
ferrers_key memo_table solve search row_state
)

include(CTest)
if(BUILD_TESTING)
    add_executable(chomp_verify tests/verify.cpp src/ferrers_key.cpp src/memo_table.cpp
        src/row_state.cpp src/search.cpp src/solve.cpp src/forward_sieve.cpp src/core_family.cpp)
    target_compile_definitions(chomp_verify PRIVATE CHOMP_N_GRID_SIZE=6 CHOMP_M_GRID_SIZE=7)
    add_test(NAME exhaustive_verification COMMAND chomp_verify)
    find_package(Python3 COMPONENTS Interpreter QUIET)
    if(Python3_Interpreter_FOUND)
        add_test(NAME segmented_exactness COMMAND ${Python3_EXECUTABLE}
            ${PROJECT_SOURCE_DIR}/experiments/verify_segmented_cli.py
            --segmented $<TARGET_FILE:chomp_segmented> --solver $<TARGET_FILE:chomp_forward>)
        add_test(NAME segmented_rank_exactness COMMAND ${Python3_EXECUTABLE}
            ${PROJECT_SOURCE_DIR}/experiments/verify_segmented_cli.py --rank-replay
            --segmented $<TARGET_FILE:chomp_segmented> --solver $<TARGET_FILE:chomp_forward>)
        add_test(NAME segmented_parallel_exactness COMMAND ${Python3_EXECUTABLE}
            ${PROJECT_SOURCE_DIR}/experiments/verify_segmented_cli.py --workers 4
            --segmented $<TARGET_FILE:chomp_parallel_research> --solver $<TARGET_FILE:chomp_forward>)
    endif()
    add_test(NAME rectangle_research_order COMMAND chomp_rectangle_research 6 7 2 1 ${CMAKE_CURRENT_BINARY_DIR}/rectangle-research-small.json)
    add_test(NAME durfee_research_order COMMAND chomp_durfee_research 6 7 3 ${CMAKE_CURRENT_BINARY_DIR}/durfee-research-small.json)
    add_test(NAME four_row_research_oracle COMMAND chomp_four_research 20 ${CMAKE_CURRENT_BINARY_DIR}/four-row-research-20.json)
endif()
