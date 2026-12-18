# Guest CPU layer (native ARM64 shadPS4)

Runs the game's x86-64 code inside FEXCore's JIT while shadPS4 itself runs natively on ARM64,
the same split Proton ARM64 uses. Built as `libshadguestcpu.so` inside FEX's own build
(`scripts/build-guestcpu.sh`).

- `guest_cpu.h`: the boundary. Host functions handed to the guest go through
  `guest_cpu_host_function` (an x86 stub ending in `syscall`, dispatched to the host with the SysV
  registers mapped onto AAPCS64); guest functions called by the host go through `guest_cpu_call`.
- `guest_cpu_fex.cpp`, `host_call_arm64.S`, `fiber_registers.h`: the FEXCore implementation.

These files are adapted from the TLOU Remastered Android port by erickmendes22 and contributors
(<https://github.com/erickmendes22/tlou-remastered-android>, `gow3_pc/src/guest_cpu.h` and
`gow3_pc/cpu/`, commit 95e1333), GPL-2.0-or-later, which in turn credits Bloodborne-Android's
embedded FEX integration.
