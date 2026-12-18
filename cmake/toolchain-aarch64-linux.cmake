# SPDX-License-Identifier: GPL-2.0-or-later
# Cross toolchain: x86_64 Linux host (build laptop) -> aarch64 Linux (the handheld). Native ARM64 shadPS4 with embedded FEX.
# Requires SYSROOT_AARCH64 (env or -D) pointing at a Fedora aarch64 sysroot (scripts/make-sysroot-aarch64.sh).
set(CMAKE_SYSTEM_NAME Linux)
set(CMAKE_SYSTEM_PROCESSOR aarch64)

if(NOT SYSROOT_AARCH64)
  set(SYSROOT_AARCH64 "$ENV{SYSROOT_AARCH64}")
endif()
if(NOT SYSROOT_AARCH64)
  message(FATAL_ERROR "Set SYSROOT_AARCH64 to the aarch64 sysroot path")
endif()
set(CMAKE_SYSROOT ${SYSROOT_AARCH64})
set(TRIPLE aarch64-redhat-linux)

set(CMAKE_C_COMPILER clang)
set(CMAKE_CXX_COMPILER clang++)
set(CMAKE_ASM_COMPILER clang)
set(CMAKE_C_COMPILER_TARGET ${TRIPLE})
set(CMAKE_CXX_COMPILER_TARGET ${TRIPLE})
set(CMAKE_ASM_COMPILER_TARGET ${TRIPLE})
set(CMAKE_AR llvm-ar)
set(CMAKE_RANLIB llvm-ranlib)

set(CMAKE_EXE_LINKER_FLAGS_INIT "-fuse-ld=lld")
set(CMAKE_SHARED_LINKER_FLAGS_INIT "-fuse-ld=lld")
set(CMAKE_MODULE_LINKER_FLAGS_INIT "-fuse-ld=lld")

set(CMAKE_FIND_ROOT_PATH ${SYSROOT_AARCH64})
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)

set(ENV{PKG_CONFIG_DIR} "")
set(ENV{PKG_CONFIG_LIBDIR} "${SYSROOT_AARCH64}/usr/lib64/pkgconfig:${SYSROOT_AARCH64}/usr/share/pkgconfig")
set(ENV{PKG_CONFIG_SYSROOT_DIR} ${SYSROOT_AARCH64})

# Helper tools built during the build (glslang, protoc, font embedder) are aarch64: run them
# through qemu-user on the build host.
set(CMAKE_CROSSCOMPILING_EMULATOR qemu-aarch64-static)
