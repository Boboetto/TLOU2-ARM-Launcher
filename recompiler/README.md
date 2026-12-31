# Recompiler

Translates the x86-64 code of **your own copy** of the game into C++, which clang then compiles for
ARM64 (Cortex-X3/A715). Derived from [RecompileX](https://github.com/icbto09/RecompileX) (GPL-2.0);
uses [Zydis](https://github.com/zyantific/zydis) to decode instructions.

Nothing the recompiler produces may be shared: it is the game's code in another form. This folder
only holds the tools.

`recompile.sh <folder of your game> <output folder>` does all of it: `librx_game.so` and `libs/`. It works
on the console itself (in a container, see `scripts/tlou2-prepare`) or on a PC with an ARM64 sysroot.

| File | What it does |
|---|---|
| `recompile.sh` | from your copy to the finished libraries; stopped half way it goes on from there |
| `unself.py` | the ELF inside `eboot.bin` or a `.prx` of a dumped copy |
| `x87diff.cpp` | compares translated functions of the C library with the original x86 code, on a PC, with random numbers |
| `tool/` | `rx_hot <game.elf> all <output> <bytes per file>` writes `Part*.cpp` with one function per function of the game |
| `laptop-inner.sh` | translates and compiles the whole executable (about 550 files, `librx_hot.so`) |
| `mod-inner.sh` | the same for a library of the game (`libc`, `libSceFios2`) |
| `fallback_patch.py` | functions with an instruction that cannot be translated yet go to the JIT |
| `idle_patch.py` | idle workers of the job system sleep instead of polling: less heat |
| `check_patch.py` | one check of the game that stops it (a ray hit at no place) reports and goes on instead |
| `cloth_patch.py` | the solver of cloth and hair ends after 1000 rounds; with a value that is not a number it went on for ever, and the picture stood still (open part of Seattle) |
| `sync_log.py` | the clock of the films: catches up at most twice as fast after a stop, instead of leaving scenes out |
| `pause_patch.py` | threads that wait for a spin lock rest until it changes; constants of the game file are written into the code |
| `lib_patch.py` | memory and string functions come from the host; `setjmp` and C++ exceptions stay in the JIT |
| `lod_patch.py` | lighter background models from nearer on (`SHADPS4_LOD_SCALE`), none disappears |
| `icon_patch.py` | pictures of the buttons in texts and menus: the 1440 version when there is no other, instead of "?" |
| `dt_patch.py` | the longest time step of the game: `SHADPS4_MIN_FPS=<n>` replaces its limit of 10 fps, `SHADPS4_TIME_LOG=1` prints its clock |
| `sync_log.py` | `SHADPS4_TIME_LOG=1` prints how far the picture of a film is behind its sound |
| `midjump.py`, `lea.py`, `strfn.py`, `xref.py`, `waits.py` | analysis: jumps into functions, users of a variable or text, waits |

Scalar loads and stores outside the stack are acquire/release, to keep the memory order of x86. The few
that cross 16 bytes raise SIGBUS once; `cpu/guest_cpu_fex.cpp` then makes them plain ones.
The x87 stack (`long double`) is done in software with 80-bit numbers (`tool/include/rx/X87.hpp`). `setjmp`, C++
exceptions, `fxsave`/`fxrstor` and `fxtract` (12 functions of the C library) still run in the JIT.
