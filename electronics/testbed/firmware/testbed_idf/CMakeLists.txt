# Test board firmware, ESP-IDF 6.1 (electronics/testbed/PROCEDURES.md).
#   . ~/git/esp-idf/export.sh && idf.py set-target esp32c6 build
cmake_minimum_required(VERSION 3.22)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
idf_build_set_property(MINIMAL_BUILD ON)
project(testbed)
