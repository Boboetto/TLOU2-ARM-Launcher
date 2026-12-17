# SPDX-License-Identifier: GPL-2.0-or-later
# Cross toolchain: aarch64 Linux host -> x86_64 Linux. The resulting binary runs under FEX-Emu.
# Requires SYSROOT_X86_64 (env or -D) pointing at a Fedora x86_64 sysroot (scripts/make-sysroot-x86_64.sh).
set(CMAKE_SYSTEM_NAME Linux)
set(CMAKE_SYSTEM_PROCESSOR x86_64)

if(NOT SYSROOT_X86_64)
  set(SYSROOT_X86_64 "$ENV{SYSROOT_X86_64}")
endif()
if(NOT SYSROOT_X86_64)
  message(FATAL_ERROR "Set SYSROOT_X86_64 to the x86_64 sysroot path")
endif()
set(CMAKE_SYSROOT ${SYSROOT_X86_64})
set(TRIPLE x86_64-redhat-linux)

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

set(CMAKE_FIND_ROOT_PATH ${SYSROOT_X86_64})
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)

set(ENV{PKG_CONFIG_DIR} "")
set(ENV{PKG_CONFIG_LIBDIR} "${SYSROOT_X86_64}/usr/lib64/pkgconfig:${SYSROOT_X86_64}/usr/share/pkgconfig")
set(ENV{PKG_CONFIG_SYSROOT_DIR} ${SYSROOT_X86_64})

# x86_64 helper tools produced during the build (glslang, protoc, font embedder) run through FEX.
set(CMAKE_CROSSCOMPILING_EMULATOR /usr/bin/FEX)
