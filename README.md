# TLOU2-ARM-Launcher

Run **your own** PS4 copy of *The Last of Us Part II* (CUSA07820 / CUSA10249) on ARM64 Linux
handhelds — developed and tested on a **Retroid Pocket 6** (Snapdragon 8 Gen 2, Adreno 740)
running ArmadaOS (Fedora 44, immutable/bootc).

> **This repository contains no game data, no keys and no copyrighted Sony/Naughty Dog files.**
> You need a PKG or game folder dumped from a console and game you own.

🇮🇹 [Versione italiana più sotto](#italiano)

## How it works

The game's x86-64 code is **recompiled ahead of time** into native ARM64 code. The system it expects
around itself comes from a native ARM64 build of [shadPS4](https://github.com/shadps4-emu/shadPS4).

| Layer | Approach |
|---|---|
| Game code | Translated to C++ and compiled for the handheld's CPU ([`recompiler/`](recompiler/), derived from [RecompileX](https://github.com/icbto09/RecompileX)); the game's own `libc` and `libSceFios2` too |
| What cannot be translated yet | About 150 functions run in an embedded [FEX](https://github.com/FEX-Emu/FEX) JIT ([`cpu/`](cpu/)) |
| System libraries, GPU commands | shadPS4, built for ARM64 with the changes in [`patches/`](patches/) |
| GPU | Vulkan on Mesa Turnip (Adreno); shaders are recompiled from the PS4's and kept between runs |
| Memory | The game's memory is shared with the GPU without copies (cache-coherent buffers of the `msm` driver) |

You recompile **your own** copy. The result is the game's code in another form and must not be shared.

## Status

Work in progress: it starts and can be played, but it is not fast enough yet.

| Part | State |
|---|---|
| Whole executable, `libc` and `libSceFios2` recompiled for ARM64 | ✅ |
| Title screen, menus, intro, first playable scenes | ✅ they run and look right, some defects are left |
| Speed in heavy scenes (Snapdragon 8 Gen 2, 960x540 drawn, 1280x720 shown) | 🚧 about 29 fps in Ellie's room, 25-26 in the main street of Jackson, 19-24 in the thick green of later chapters; the goal is a steady 30; it was 3.7 at first |
| Sound in step with the picture | 🚧 needs the full speed |
| Button icons (shown as "?") | 🚧 |
| Rest of the story | 🚧 being checked chapter by chapter: the first places tried in Seattle and Santa Barbara load and look right |
| Launcher: takes your PKG, recompiles it, play button, settings | 🚧 every step works on its own, the whole way from a PKG in one go is still to be tried |

## Requirements

- AArch64 Linux, kernel with 48-bit addresses and 4K pages, `msm` GPU driver with cache-coherent buffers
- Adreno 7xx with Mesa Turnip, 12 GB of RAM
- `distrobox` + `podman` (all build tools live in a container; the host is not modified)
- For the recompilation: nothing else, the console does it itself in about 25 minutes (once); a PC works too

## Build

There is no one-button build yet. These are the pieces:

```bash
scripts/setup-container.sh          # Fedora build container + toolchain
scripts/build-shadps4.sh arm64      # native shadPS4
scripts/build-guestcpu.sh           # JIT for what is not recompiled
scripts/build-turnip.sh             # private copy of the Turnip driver (optional)
scripts/install-game.sh my-dump.pkg /path/to/Games/CUSAxxxxx
recompiler/recompile.sh <game> <out> # your copy -> ARM64 code, on the console or on a PC
scripts/tlou2-prepare <pkg|folder>   # unpacks and checks your copy (called by the launcher)
scripts/tlou2-play                  # starts the game (called by the launcher)
scripts/tlou2-art fetch             # fetches the official pictures for the launcher and makes the Steam banners
```

In the game: hold View and Menu together for two seconds to close it. The gamepad you use is the first
player's; with several connected, press a button on the one you want.

Tests and builds run with memory caps (`scripts/safe-run.sh`, `scripts/safe-build.sh`), so that a
failure cannot take the whole handheld down.

## Patches

`patches/` applies on top of shadPS4 commit in `patches/SHADPS4_BASE_COMMIT`:

- Linux/AArch64 signal context (PC, ESR-based write/exec fault detection)
- Portable spin-pause in `sx_lock`
- AArch64 trampolines for unimplemented HLE function stubs
- `ucontext` conversion on Linux/AArch64
- Guest TSC scaling available on non-x86 hosts
- libpng: pass `--target` when cross-compiling (`genout.cmake`)
- Shader recompiler: `ReadFirstLane` in SRT offset computation
- Adreno/Turnip: shader recompiler assumes the subgroup size compute pipelines actually request (64, not the
  device default 128), and a required subgroup size is only set on stages that allow it
- Shared memory: fallback LDS segment when a dispatch allocates none; diagnostic for undefined aliases
- Debug aid: host backtrace on unhandled fatal signals

### Turnip

`patches/turnip-0001-*`: keeps early depth rejection for passes whose shaders write depth, which is
safe when the GPU draws in order (`TU_DEBUG=sysmem`).
`patches/turnip-0003-*`: no base group for compute shaders, so that an indirect dispatch does not
wait for an idle GPU (nobody here calls `vkCmdDispatchBase`).
`patches/turnip-0004-*`: with a marker value of its own, `vkCmdWriteBufferMarker2AMD` writes the number
of samples drawn so far, as the console's pixel counters do. The game leaves hidden meshes out with it.
`patches/turnip-0005-*`: tells where the machine code of a shader is; only the measuring tools use it.
`patches/turnip-0006-*`: guest memory as private buffers of the game's own GPU context (`TU_DRM_FD`, a GEM
handle as negative fd on import). The kernel locks every buffer that could be shared one by one for each
submission: 0.42 ms with 800 of them, 0.07 without. Submissions also stop waiting for memory that is only
being unmapped.
`patches/turnip-0007-*`: shaders compile faster (optimizer passes with nothing left to do are left out, no
binning variant when nothing is binned) and `TU_MAP_LOG=<file>` keeps the last maps and unmaps for a GPU fault.

### Keeping the GPU at work

A GPU that waits is lost time; these three took Ellie's room from 19.7 to 22 fps with the same picture.
- `SHADPS4_GPU_PRIORITY=0` switches off: the game asks for high GPU priority. Without it the hidden desktop goes first.
- `SHADPS4_PRIVATE_MEMORY=0` switches off: private guest memory, see `turnip-0006`. Only with a driver whose
  `icd.json` says `takes_msm_handles`.
- `SHADPS4_WORKER_SLICE_MS=0` switches off: the workers of the game get time slices of 20 ms, so that the kernel
  thread which feeds the GPU gets a core at once.

### Shaders changed when they are loaded

The shader cache keeps the plain translation; these changes are made when a shader goes to the driver:
- `SHADPS4_SUN_SHADOW=<pixels>`: side of the shadow map of the sun (the game draws 1536 to 2048;
  `tlou2-play` sets 1024).
- `SHADPS4_EXPANDED_HTILE=0` switches off: a fill of depth metadata that says "all of the depth is
  in memory" does not clear the depth (the sun shone through a roof for single frames).
- `SHADPS4_LIGHT_REACH=0` switches off: pixel shaders that walk through all lights of the view test the
  reach of eight lights at a time first and visit only those that are left.
- `SHADPS4_SIMPLE_CLAMPS=0` switches off: the median of a value and two constants becomes one clamp.
- `SHADPS4_PRIVATE_WORDS=0` switches off: barriers of shared memory are left out of shaders in which every access is a row of 64 words indexed by the lane, because then no thread ever sees a word of another one. A light shader with 24 of them became 18 % faster.

- `SHADPS4_REWRITTEN_SHADERS=0` switches off: a few full-screen shaders are replaced by versions of our own for a mobile GPU, with the same result.

### Less work per frame

- `SHADPS4_JOIN_INDIRECT=0` switches off: hundreds of indirect dispatches of a few groups each, in the ray jobs of the game, are gathered and run fourteen at a time.
- `SHADPS4_STILL_SHADOWS=0` switches off (`=2` logs): every lamp keeps a map of what stands still. Its shadow map starts as a copy of it and only what moves is drawn. A draw counts as still when all words that its shaders really read are those of the last frames and nothing of it was written by the GPU.

- Walks through tables of addresses that need a result of the GPU are put off until it is there, instead of being
  done twice. `SHADPS4_DEFER_WORDS=0` and `SHADPS4_EXPECT_WORDS=0` switch it off.

### A picture between every two of the game

Heavy places are bound by the work of the processor, while the GPU has some 14 ms to spare in each frame. With
`SHADPS4_BETWEEN=1` (off by default; "Pictures in between" in the launcher) it works out one more picture halfway between
two of the game, from the motion vectors and the depth that the game's own temporal filter reads. The picture of the game
is then shown half a frame later. These are calculated pictures: the game itself does not run faster, and the controls
answer a little later. In open Seattle 15.9 pictures a second become 15.4 real ones and as many calculated ones.
Where the camera jumps nothing is worked out. `between=0` in the live settings switches it off in the running game;
`SHADPS4_BETWEEN_SHOTS=<folder>` keeps examples with every automatic screenshot.

### Locks and rests

Spin locks and mutexes of the system libraries sleep in the kernel after a short rest, and small system calls of the
recompiled game (locks, clock, `memcpy`) go to the host without saving all registers. Before, up to a third of the
cores' time went into waiting.

### Trying things while the game runs

`SHADPS4_LIVE=<file>` with lines like `cloth_apart=0` changes some settings four times a second, and
`tools/dev/liveab.py` compares two of them in turns in the same picture: two runs of the game differ more than most
changes do. `SHADPS4_TIMELINE=<file>` writes a timeline of the last seconds when that file appears, and
`SHADPS4_TRANSLATE_ALL=<programs>` translates a list of shader programs without the game.
`SHADPS4_FILM_PIPE=<named pipe>` gives every frame of the game, at the size it was drawn, to whoever reads the pipe, with
the clock time of each in `<pipe>.times`: a film shows the real speed, and the encoder of the chip costs the game little.

### Sound without gaps

`SHADPS4_AUDIO_WAIT=0` switches off: the output thread waits for a buffer that the game brings late and then catches
up. Before, it went on without it and lost that time for good (411 gaps in one test run, 20 now).

### Shaders of the game on the CPU

A few shaders of the game (cloth, hair, ropes) are single groups that keep a mobile GPU almost idle. They can
run on the CPU: `tools/dev/gcn/gdis.py` and `gcn2cpp.py` turn the machine code of your own copy
(`SHADPS4_DUMP_GCN=<folder>`) into C++ for `src/video_core/cpu_shaders/generated/`. That code belongs
to the game and is not part of this repository; without it everything stays on the GPU.

`gcn2cpp.py` joins operations that follow each other into loops over four lanes whose values stay in NEON
registers, writes back only what is read later (it follows one lane through all ways of the program), and
turns loops inside out that every lane leaves at its own time. `snap` runs calls saved with
`SHADPS4_CPU_SNAPSHOT=<folder>` outside of the game and compares them with the GPU's results: 1.7 to 2.7
times as fast as one function per operation. The emulator uses the CPU for them only while the GPU has no
time left; otherwise their calls and the signals behind them are held back and recorded together.

### One call of a shader again and again

`SHADPS4_CPU_SHADERS=check SHADPS4_CPU_CHECK_ONLY=<hash>` compares every call of one shader on the CPU and the GPU.
With the saved call, `tools/dev/replay/` repeats just that one on the GPU, in a second and without the game, with other
constants or changed SPIR-V. That is how the ropes in the open part of Seattle were found: the translator let the lanes
of a loop that serves them one value at a time skip the instruction that counts who is left.

### Memory

`sudo scripts/setup-swapfile.sh 12g` adds a 12 GB swap file below ZRAM and the `tlou2-memory` service,
which sets ZRAM-friendly VM settings (swappiness 150, a 256 MB free-memory reserve, an earlier kswapd)
only while shadPS4 runs and puts the previous values back when it exits. The rest of the system keeps
the distro's values. `sudo scripts/revert-system.sh` undoes all of it.
Do not cap the emulator with a hard cgroup memory limit: an OOM kill while the GPU has work in flight
can leave the process stuck in the kernel waiting on a GPU fence.

## ☕ Support

This project is free and made in my spare time. If it helped you, a donation keeps me updating it, fixing it on new ArmadaOS / Proton / FEX / Mesa versions and starting new ports for ARM64 Linux handhelds:

<a href="https://paypal.me/jebbasta/5USD"><img src="https://img.shields.io/badge/Donate-%245-00457C?style=for-the-badge&logo=paypal&logoColor=white" alt="Donate $5"></a> <a href="https://paypal.me/jebbasta/10USD"><img src="https://img.shields.io/badge/Donate-%2410-00457C?style=for-the-badge&logo=paypal&logoColor=white" alt="Donate $10"></a> <a href="https://paypal.me/jebbasta/15USD"><img src="https://img.shields.io/badge/Donate-%2415-00457C?style=for-the-badge&logo=paypal&logoColor=white" alt="Donate $15"></a> <a href="https://paypal.me/jebbasta"><img src="https://img.shields.io/badge/Any%20amount-PayPal-0079C1?style=for-the-badge&logo=paypal&logoColor=white" alt="Donate any amount"></a>

A ⭐ or a bug report with logs helps too. Thank you! 💜

🇮🇹 Ti è stato utile? Puoi supportarmi su [paypal.me/jebbasta](https://paypal.me/jebbasta).

## Credits

Built on [shadPS4](https://github.com/shadps4-emu/shadPS4), [FEX](https://github.com/FEX-Emu/FEX) and
[RecompileX](https://github.com/icbto09/RecompileX). Developed with the help of [Claude Code](https://claude.com/claude-code).

## Legal

Licensed under GPL-2.0-or-later (patches derive from shadPS4). This project does not provide,
link to, or help obtain games, firmware or keys. Use only games you legally own and dumped yourself.
*The Last of Us* is a trademark of Sony Interactive Entertainment; this project is not affiliated
with or endorsed by Sony Interactive Entertainment or Naughty Dog.

---

## Italiano

Port per handheld Linux ARM64 (Retroid Pocket 6, ArmadaOS) della **tua** copia PS4 di *The Last of
Us Parte II*. **Il repository non contiene dati di gioco né chiavi**: serve un PKG o una cartella
estratta dalla tua console e dal tuo gioco.

Il codice del gioco viene ricompilato in anticipo in codice ARM64 nativo, sul tuo computer e dalla
tua copia. Il resto (librerie di sistema, grafica) è shadPS4 compilato per ARM64, con Vulkan su Mesa
Turnip.

A che punto siamo: menu, introduzione e prime scene giocabili funzionano e si vedono bene, ma le scene
pesanti girano a 19-29 fps. I capitoli successivi si caricano: li stiamo controllando uno a uno. L'obiettivo è 30 fps stabili. Istruzioni e dettagli nelle sezioni in
inglese qui sopra.
