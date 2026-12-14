# Toukiden 2 (PS3) on Android: the port code

Real, working-in-progress code from our attempt to run the PlayStation 3 version of *Toukiden 2*
natively on Android (ARM64, Vulkan) through static recompilation, on a Retroid Pocket Flip 2
(Snapdragon 865, Adreno 650). Use it as a starting point for your own PS3 port.

**No game files here**: no EBOOT, ISO, firmware PRX/SPRX, keys, overlays or lifted game code.
You need your own legally dumped copy and you lift it yourself.

## Status (honest)

- Boots, menus and loading run at 30 fps; a mission loads.
- In mission: 2-4.5 fps, white sky, black geometry (lighting/composite pass broken), broken Latin glyphs.
  One build stalls after the collision SPU job chain when entering a mission.
- We stopped on 2026-11-28 and moved to the PS Vita version, which now runs at 60 fps:
  see [PANDnV](https://github.com/juniorllontopdiaz11-dotcom/PANDnV).
- The patch still carries temporary debug markers (`[tk-wd]`, `[tk-interp]`, `[wslot]`, `TEMP Toukiden`).

## What is here

| Path | What it is |
|---|---|
| `patches/ps3recomp-0.18.0-toukiden.patch` | Changes on top of the ps3recomp `v0.18.0` tag (60 files, +6340/-498; it also carries the .hack//Versus port's runtime fixes we started from): SPURS/SPURS2, SPU channels, DMA, interpreter fallback for unlifted SPU code, job lifting, LLE of the real libsre, cellPad/cellAudio (WASAPI + Android), cellSysutil, Vulkan RSX fixes, SJIS-to-UCS2 table, `tools/diff_lift_vs_interp.py` |
| `host/` | Native host for the title: `main.cpp` (boot, VFS root, Android data paths), `stubs.cpp` (game-specific HLE bridges), `isofs.c` (mounts the ISO directly, no extraction), CMake build |
| `apk/` | Android app: `SetupActivity` (pick your ISO with the document picker), `ToukidenActivity`, on-screen `PadView`, SDL3 Java glue |
| `scripts/apply_sdl3.py` | Moves the window/input/audio glue to SDL3 |
| `scripts/apply_shaderc.py` | Wires shaderc for FP/VP to SPIR-V on device |
| `scripts/lift_jobs.py` | Extracts and lifts SPURS job overlays: `lift_jobs.py <jobs_dir> <tools_dir>` |
| `scripts/setup_toukiden.py` | Renames data paths (`/sdcard/PS3` to `/sdcard/<Game>`) in the SDL/glue tree |
| `scripts/build_apk.sh` | Full APK build: NDK cmake+ninja arm64, javac+d8, aapt2, zipalign, apksigner (debug key generated locally) |

## How to use it

1. Get ps3recomp at tag v0.18.0 and apply the patch (checked with `git apply --check`):
   ```
   git clone https://github.com/sp00nznet/ps3recomp && cd ps3recomp && git checkout v0.18.0
   git apply ../toukiden-ps3/patches/ps3recomp-0.18.0-toukiden.patch
   ```
2. Try your game in RPCS3 first. If it is not playable there, do not port it.
3. Decrypt your own EBOOT.BIN to an ELF. Lift the PPU with `ppu_loader.py` + `ppu_lifter.py`;
   read `lift.log` (split functions, jump tables, HLE stubs).
4. Resolve NIDs; every unimplemented import becomes a logged stub that returns 0.
   **Grep the log for `not implemented` before any other theory** (a `GetVcount` stub returning 0 hung the loading screen).
5. SPU: `extract_spu_images.py`, then `lift_jobs.py` for SPURS jobs. Check each lift with
   `python tools/diff_lift_vs_interp.py BLOB --base 0xA00` (0 mismatches = correct translation).
6. If the game uses SPURS heavily, recompile the real libsre/libspurs_jq from your own console firmware (LLE); HLE was not enough for Toukiden.
7. Edit the paths at the top of `scripts/build_apk.sh` (`P`, `RECOMP`, `EBOOT`) and the package name in `apk/`,
   then `TK_JOBS=6 bash build_apk.sh` (use `TK_JOBS=2` with little RAM).
8. Install, pick your ISO in the setup screen. Debug env goes in
   `/sdcard/Android/data/<pkg>/files/PS3/hv_env.txt`, one `VAR=value` per line.

## Lessons that cost us days

- A stub that returns 0 can hang the game forever. Grep `not implemented` first.
- `SPU_DEPTH_RESTART=1` (restart instead of kill on SPU depth overflow) got the mission loading.
- `__thread` inside a dlopen'ed `libmain.so` goes through the dynamic TLS resolver on every access: expensive. Cache it per context.
- The SPURS "Channel Loop Pattern Detected" warning also shows in RPCS3; it is not the bug.
- Games without SPURS or heavy SPU work are far easier: about 80% of our pain was SPU/SPURS.

Renderer debug switches (env): `RTT_DUMP`, `RSX_TRACE`, `TEX_SAVE`, `HV_SHADER_DUMP`, `VP_DUMP`, `FLIP_DBG`, `TEX_REMAP`, `RSX_VALIDATION_DIR`. Grep the name under `libs/video/` to see what each does.

## Credits and licenses

- ps3recomp by sp00nznet and contributors (MIT): https://github.com/sp00nznet/ps3recomp. Our patch is MIT too.
- `host/` started from the .hack//Versus Android port by Jose Flores (MIT):
  https://github.com/joseflores-dev/dot-hack-versus-port-apk. `isofs.c` is unchanged from it.
- SDL Java glue (`apk/java/org/libsdl/app/`) is from SDL (zlib license): https://github.com/libsdl-org/SDL
- Built by one person leading a crew of AI models: [PANDnCrew](https://github.com/juniorllontopdiaz11-dotcom/PANDnCrew).

## Port another PS3 game

1. Start from your own legally decrypted copy of the game; no game files are included here.
2. Lift your decrypted EBOOT with ps3recomp (`ppu_loader.py` + `ppu_lifter.py`) and resolve its NIDs.
3. Create the skeleton: `python3 toukiden-ps3/scripts/new_game.py --name "Game Name" --slug gamename --out mygame`
   (optional `--package`/`--data-dir`; defaults are `com.gamename.port` and `/sdcard/gamename`).
4. In `host/stubs.cpp`, remove or adapt the Toukiden-specific hooks and temporaries marked `Toukiden`/`TEMP`: they are this game's, not yours.
5. Build the host with CMake + NDK (arm64), then edit the paths in `scripts/build_apk.sh` and run `bash scripts/build_apk.sh` to produce `<slug>.apk`.
