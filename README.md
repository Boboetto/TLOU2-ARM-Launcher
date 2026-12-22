# TLOU2-ARM-Launcher

Run **your own** PS4 copy of *The Last of Us Part II* (CUSA07820 / CUSA10249) on ARM64 Linux
handhelds — developed and tested on a **Retroid Pocket 6** (Snapdragon 8 Gen 2, Adreno 740)
running ArmadaOS (Fedora 44, immutable/bootc).

> **This repository contains no game data, no keys and no copyrighted Sony/Naughty Dog files.**
> You need a PKG or game folder dumped from a console and game you own.

🇮🇹 [Versione italiana più sotto](#italiano)

## How it works

PS4 games are x86-64 programs. [shadPS4](https://github.com/shadps4-emu/shadPS4) runs them on
x86-64 PCs, but it has no x86→ARM CPU recompiler, so a native ARM64 shadPS4 cannot run games.
This project instead:

| Layer | Approach |
|---|---|
| CPU | shadPS4 is cross-compiled for x86-64 and run through [FEX-Emu](https://github.com/FEX-Emu/FEX); FEX's code cache (`FEXOfflineCompiler`) is used as the AOT translation cache |
| GPU | Vulkan on Mesa Turnip (Adreno); shader + pipeline caches pre-built before launch |
| Tools | A native ARM64 shadPS4 build provides the GCN→SPIR-V shader recompiler for host-side tools |

It is still emulation: pre-translation removes stutter and load time, not the runtime cost of
CPU translation, HLE system libraries and GPU command processing.

## Status

| Step | State |
|---|---|
| Native ARM64 shadPS4 build (Linux/AArch64 fixes) | ✅ |
| x86-64 shadPS4 cross-build from ARM64, running under FEX | ✅ (`--help` runs; no game boot tested yet) |
| PKG → game folder install | ✅ via [orbis](https://github.com/videobitva/orbis) |
| First game boot | ✅ boots to the main menu (CUSA10249 v1.00), stability testing in progress |
| AOT CPU cache (FEX code cache) | 🔜 |
| Shader baker + Vulkan pipeline cache | 🔜 |
| Gamepad launcher GUI (game folder/PKG, language, RAM/ZRAM check, one-button start) | 🔜 |

## Requirements

- AArch64 Linux, kernel with ≥ 48-bit VA (39-bit VA kernels are not supported) and 4K pages
- FEX-Emu with an x86-64 RootFS (preinstalled on ArmadaOS)
- `distrobox` + `podman` (all build tools live in a container; the host is not modified)
- Vulkan driver: Mesa Turnip
- ~10 GB free for builds, plus space for your game

## Build

```bash
scripts/setup-container.sh          # Fedora 44 build container + toolchain
scripts/build-shadps4.sh x86_64     # emulator that runs games (under FEX)
scripts/build-fex.sh                # patched FEX into ../opt/fex
scripts/build-shadps4.sh arm64      # optional: native build for host tools
scripts/install-game.sh my-dump.pkg /path/to/Games/CUSAxxxxx
```

Layout (clone the repo inside a project folder):

```
TLOU2-ARM/
├── TLOU2-ARM-Launcher/   this repo
├── work/                 shadPS4, FEX, orbis sources + x86-64 sysroot
└── opt/fex/              patched FEX
```

Paths can be overridden with `PROJECT_DIR`, `WORK_DIR`, `SHADPS4_DIR`, `SYSROOT_X86_64`, `FEX_PREFIX`, `JOBS`.

### Known issue: FEX Vulkan thunk

On this setup FEX's host Vulkan thunk crashes (SIGILL) right after opening the display.
`fex/shadps4.json` disables the Vulkan/GL/DRM thunks for shadPS4 so it uses the guest x86-64
Turnip driver instead, which works (with some extra CPU cost). Install it with:

```bash
mkdir -p ~/.fex-emu/AppConfig && cp fex/shadps4.json ~/.fex-emu/AppConfig/
```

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

### FEX-Emu

`patches/fex-0001-*` backports a signal-return fix ([StonkGuy/FEX#16](https://github.com/StonkGuy/FEX/pull/16))
onto FEX-2610: after a guest `rt_sigreturn` the interrupted JIT code no longer runs with a stale
`InSyscallInfo`, which corrupted callee-saved registers (same symptom as
[FEX-Emu/FEX#6217](https://github.com/FEX-Emu/FEX/issues/6217)). Build it with `scripts/build-fex.sh`.
`fex/shadps4.json` also enables full x86 TSO memory-order emulation (vector, memcpy, no half barriers,
strict split locks), which shadPS4's GPU command processing needs on ARM.

### Memory

`sudo scripts/setup-swapfile.sh 12g` adds a 12 GB swap file below ZRAM and ZRAM-friendly VM settings.
Do not cap the emulator with a hard cgroup memory limit: an OOM kill while the GPU has work in flight
can leave the process stuck in the kernel waiting on a GPU fence.

## ☕ Support

This project is free and made in my spare time. If it helped you, a donation keeps me updating it, fixing it on new ArmadaOS / Proton / FEX / Mesa versions and starting new ports for ARM64 Linux handhelds:

<a href="https://paypal.me/jebbasta/5USD"><img src="https://img.shields.io/badge/Donate-%245-00457C?style=for-the-badge&logo=paypal&logoColor=white" alt="Donate $5"></a> <a href="https://paypal.me/jebbasta/10USD"><img src="https://img.shields.io/badge/Donate-%2410-00457C?style=for-the-badge&logo=paypal&logoColor=white" alt="Donate $10"></a> <a href="https://paypal.me/jebbasta/15USD"><img src="https://img.shields.io/badge/Donate-%2415-00457C?style=for-the-badge&logo=paypal&logoColor=white" alt="Donate $15"></a> <a href="https://paypal.me/jebbasta"><img src="https://img.shields.io/badge/Any%20amount-PayPal-0079C1?style=for-the-badge&logo=paypal&logoColor=white" alt="Donate any amount"></a>

A ⭐ or a bug report with logs helps too. Thank you! 💜

🇮🇹 Ti è stato utile? Puoi supportarmi su [paypal.me/jebbasta](https://paypal.me/jebbasta).

## Legal

Licensed under GPL-2.0-or-later (patches derive from shadPS4). This project does not provide,
link to, or help obtain games, firmware or keys. Use only games you legally own and dumped yourself.
*The Last of Us* is a trademark of Sony Interactive Entertainment; this project is not affiliated
with or endorsed by Sony Interactive Entertainment or Naughty Dog.

---

## Italiano

Launcher e toolchain per giocare la **tua** copia PS4 di *The Last of Us Parte II* su handheld
Linux ARM64 (Retroid Pocket 6, ArmadaOS). **Il repository non contiene dati di gioco né chiavi**:
serve un PKG o una cartella estratta dalla tua console e dal tuo gioco.

shadPS4 viene compilato per x86-64 ed eseguito tramite FEX-Emu (che traduce x86→ARM e mantiene
una cache del codice tradotto); la GPU usa Vulkan su Mesa Turnip con cache di shader e pipeline
preparate prima dell'avvio. Resta un'emulazione: la traduzione anticipata elimina scatti e
attese, non il costo di base.

Stato attuale e istruzioni di build: vedi le sezioni in inglese sopra.
