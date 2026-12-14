# PANDn3

> **Cell processor games, running natively on Android. Here is how.**

Ever wondered how people get full PlayStation 3 games running **natively** on an Android phone, at 60 fps, with no emulator in sight? This repo is the playbook.

We read the best open-source PlayStation 3 recompilation projects line by line and distilled what actually matters into one map you can follow:

- How PPU and SPU code gets lifted to C and compiled for ARM64
- How the HLE/LV2 runtime replaces the console OS
- How RSX graphics map onto Vulkan on Adreno/Mali
- The Android glue: NativeActivity, gamepads, storage, performance tricks

Every claim is cited to `file:line` in the upstream project, so you can check it yourself instead of trusting a blog post.

**Who is this for?** Porters, emulator devs, reverse engineers, handheld/retro fans (Retroid, AYN Odin, Ayaneo...), and anyone curious about how static recompilation really works.

Star it if it saves you a week of reading. PRs with corrections and new findings are welcome.

*ES: El mapa abierto para portar juegos de PlayStation 3 a Android ARM64 de forma nativa, sin emulador. Sin archivos de juegos ni claves: solo la lógica, citada línea por línea.*

## Contents

- [LOGICA_RUNTIME.md](LOGICA_RUNTIME.md): PPU/SPU static recompilation pipeline, HLE/LV2 runtime, SPU regions and native hooks.
- [LOGICA_ANDROID.md](LOGICA_ANDROID.md): Android layer: Vulkan RSX backend, NativeActivity/JNI, gamepads, storage, performance.

- [toukiden-ps3/](toukiden-ps3/): **open code** from our Toukiden 2 PS3 port to Android: a ps3recomp v0.18.0 patch (SPURS, SPU, LLE libsre, Vulkan RSX, audio, pad), the native host, the Android app and build scripts. Work in progress, status written plainly inside.

Built by one person leading a crew of cheap/free AI models: see [PANDnCrew](https://github.com/juniorllontopdiaz11-dotcom/PANDnCrew). Sister repos: [PANDnV](https://github.com/juniorllontopdiaz11-dotcom/PANDnV) (PS Vita, 60 fps), [PANDn2](https://github.com/juniorllontopdiaz11-dotcom/PANDn2) (PS2), [Mitch1](https://github.com/juniorllontopdiaz11-dotcom/Mitch1) (Switch).

Paths like `ref/<project>/file:line` point to the upstream repositories listed below (clone them under `ref/` to follow each citation).

## Sources (credit to their authors)

- PDG3Android / dod3-recomp-android (includes ps3recomp): https://github.com/xGowther2102/PDG3Android

## Similar projects (PS3 static recompilation to Android)

- ps3recomp, the recompiler and runtime everything here builds on: https://github.com/sp00nznet/ps3recomp
- .hack//Versus native port (Android + Windows): https://github.com/joseflores-dev/dot-hack-versus-port
- LEGO Marvel Super Heroes Android port: https://github.com/IkehKimci/lego-marvel-ps3-android-obb
- Sengoku Basara 4 Sumeragi port research: https://github.com/DeZer04/B4S-PS3

## Rules

- This repo contains **no** game binaries, assets, keys, saves or SDK files, and never will. Bring your own legally dumped copy.
- Each upstream project keeps its own license. `toukiden-ps3/` credits ps3recomp (MIT), the .hack//Versus Android port (MIT) and SDL (zlib).

## License

MIT (see `LICENSE`). Contributions welcome: corrections, new findings, translations.
