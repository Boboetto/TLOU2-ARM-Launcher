# SPDX-License-Identifier: GPL-2.0-or-later
# Passed as CMAKE_PROJECT_FEX_INCLUDE: FEX's CMake files expect to be the top-level project, so
# libshadguestcpu is added to FEX's build once all of its targets exist.
cmake_language(EVAL CODE "cmake_language(DEFER DIRECTORY \"${CMAKE_SOURCE_DIR}\" CALL include \"${CMAKE_CURRENT_LIST_DIR}/guestcpu.cmake\")")
