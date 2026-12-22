# Recompiling the game to ARM64

`recompilex.patch` changes the translator of [RecompileX](https://github.com/icbto09/RecompileX) (commit b6360ba,
GPL-2.0): flags and registers stay in local variables, known jump tables become `switch`, direct calls between
translated functions, SSE/AVX code written for the compiler's vector types.

- `hot_main.cpp`: command line tool `rx_hot <eboot.elf> <list of functions | all> <output folder> <bytes per file>`
- `hot_init.cpp`: entry of the resulting library (whole game, or only the functions that cost the most time)
- `build-tool.sh`, `CMakeLists.txt`: build the tool; `build-game.sh all 2800000 7 game`: whole game (25 minutes on an
  8 core laptop, 144 MB); `build-hot.sh`: only the listed functions (2 minutes on the RP6)
- `idle_patch.py`: idle job workers sleep instead of spinning; `fallback_patch.py`: functions with an instruction
  that has no translation run on the JIT
- `build_hot.sh`, `link_hot.sh`, `split3.awk`, `extract_hot.py`, `hot-functions.txt`: older way, with the original translator

The eboot comes from your own copy of the game. Nothing here contains game code.
