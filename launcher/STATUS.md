# State of the launcher

Rust + SDL3 + OpenGL ES 3: a single ARM64 binary of about 1 MB, with the fonts and shaders inside. It only needs
`libSDL3.so.0` (the RP6 already has it). OpenGL ES and not Vulkan because it is enough for the menu and KWin already uses it.

## Done
- **Home**: animated portrait (camera, light, fog, dust, grain), brush-stroke menu, large Start / Resume / Play button.
- **Choosing the copy**: PKG or folder, also from an SD card. Reads the CUSA and the version; refuses updates and other games.
- **Check**: free space, RAM + swap, the disk to install to when there is more than one.
- **Preparation**: percentage, time left, interrupting and resuming, errors with the path of the log.
- **Play**: an animation, then the launcher closes its window, audio and gamepad and comes back when `tlou2-play` ends.
- **Settings**: language, height, fps, power, sounds. Menu in Italian; in English for the other languages.
- **Restoring**: the power profile goes back to what it was, even after a crash of the launcher.
- Without `tlou2-prepare` or `tlou2-play` it shows a clear notice and stays usable.

## Tested
On the laptop, with the fake commands and fake PKGs: the whole flow, interrupting and resuming, an error, missing commands,
simulated touch, a crash during the game, a virtual KDE Wayland session. The aarch64 binary was started with qemu.
**Not tested**: a real RP6, a real gamepad, real touch, listening to the audio, the switch to the real window of the game.

## Contract with the scripts
- They are looked for in `$TLOU2_ARM_BIN`, then next to the launcher, then in `PATH`.
- `tlou2-prepare <pkg|folder>`: before starting it the launcher writes `game_dir` to `settings.json`.
  With a PKG it is the **destination** (e.g. `~/Games/CUSA10249`); with a folder it is the folder itself.
  At the end `eboot.bin` must be there, otherwise Play says so and does not start.
- Interrupting = `SIGTERM` to the whole process group, `SIGKILL` after 20 s. Resuming = same command, same arguments.
- `PROGRESS`: better a single `<total>` for the whole preparation, so that the percentage does not go back.
- `tlou2-play`: it may write `PROGRESS` while it loads. The launcher's window closes when it loses the focus
  for 1.5 s, or after 45 s without `PROGRESS`. The script must stay alive as long as the game is open.
- If the launcher dies, the scripts receive `SIGTERM`: that is where they undo the changes they made.
- `game-session.sh hold` is to be called with the pid of `tlou2-play`.
- `power` is `powersave`, `balanced` or `performance`. **The launcher** applies and restores it with `powerprofilesctl`:
  `tlou2-play` must not touch it.
- stderr ends up in `~/.local/state/tlou2-arm/tlou2-{prepare,play}.log`.

## Building and trying
- `launcher/build.sh aarch64` (needs podman) → `launcher/dist/aarch64/tlou2-arm-launcher`
- Trying it with the fake commands: `TLOU2_ARM_BIN=$PWD/launcher/fake launcher/dist/x86_64/tlou2-arm-launcher`.
  `TLOU2_LAUNCHER_WINDOW=1` to have it in a window.
- On the console itself, without podman: `launcher/build.sh here` (cargo and SDL3-devel).
