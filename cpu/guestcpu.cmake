# SPDX-License-Identifier: GPL-2.0-or-later
# libshadguestcpu.so: guest_cpu.h on FEXCore, linked statically against FEX's libraries.
# Adapted from tlou-remastered-android gow3_pc/cpu/gow3cpu.cmake (GPL-2.0-or-later).
set(GUESTCPU_DIR "${CMAKE_CURRENT_LIST_DIR}")
add_library(shadguestcpu SHARED "${GUESTCPU_DIR}/guest_cpu_fex.cpp" "${GUESTCPU_DIR}/host_call_arm64.S")
target_include_directories(shadguestcpu PRIVATE "${GUESTCPU_DIR}" "${GUESTCPU_DIR}/../third_party/rx" "${CMAKE_SOURCE_DIR}/Source" "${CMAKE_BINARY_DIR}/generated")
target_link_libraries(shadguestcpu PRIVATE FEXCore Common JemallocLibs fmt::fmt)
target_link_options(shadguestcpu PRIVATE -Wl,--no-undefined)
target_compile_options(shadguestcpu PRIVATE ${FEX_TUNE_COMPILE_FLAGS})
set_target_properties(shadguestcpu PROPERTIES
  LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}"
  C_VISIBILITY_PRESET hidden
  CXX_VISIBILITY_PRESET hidden
  VISIBILITY_INLINES_HIDDEN TRUE)
