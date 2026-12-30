cmake_minimum_required(VERSION 3.20)
project(backgammon C CXX)
add_subdirectory(.build/BitNet)
add_library(opponent SHARED bridge.cpp)
target_link_libraries(opponent PRIVATE llama)
target_link_options(opponent PRIVATE -static)
set_target_properties(opponent PROPERTIES PREFIX "" RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/runtime")

