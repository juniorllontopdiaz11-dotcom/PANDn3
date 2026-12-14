#!/usr/bin/env python3
import sys
from pathlib import Path

EDITS = [
    # libs/audio/cellAudio.c
    ("libs/audio/cellAudio.c",
     rb"""#include <SDL2/SDL.h>""",
     rb"""#define SDL_ENABLE_OLD_NAMES
#include <SDL3/SDL.h>"""),

    ("libs/audio/cellAudio.c",
     rb"""static SDL_AudioDeviceID s_sdl_audio_dev = 0;""",
     rb"""static SDL_AudioStream *s_sdl_audio_dev = NULL;"""),

    ("libs/audio/cellAudio.c",
     rb"""    if (SDL_WasInit(SDL_INIT_AUDIO) == 0) {""",
     rb"""    if (!SDL_WasInit(SDL_INIT_AUDIO)) {"""),

    ("libs/audio/cellAudio.c",
     rb"""        if (SDL_InitSubSystem(SDL_INIT_AUDIO) < 0) {""",
     rb"""        if (!SDL_InitSubSystem(SDL_INIT_AUDIO)) {"""),

    ("libs/audio/cellAudio.c",
     rb"""    SDL_AudioSpec want, have;
    memset(&want, 0, sizeof(want));
    want.freq     = CELL_AUDIO_SAMPLE_RATE;
    want.format   = AUDIO_F32SYS;
    want.channels = 2;""",
     rb"""    SDL_AudioSpec spec;
    memset(&spec, 0, sizeof(spec));
    spec.freq     = CELL_AUDIO_SAMPLE_RATE;
    spec.format   = AUDIO_F32SYS;
    spec.channels = 2;"""),

    ("libs/audio/cellAudio.c",
     rb"""{ const char* e = getenv("HV_AUDIO_DEV_SAMPLES"); want.samples = (Uint16)(e && atoi(e) > 0 ? atoi(e) : 256); }""",
     rb"""{ const char* e = getenv("HV_AUDIO_DEV_SAMPLES"); SDL_SetHint(SDL_HINT_AUDIO_DEVICE_SAMPLE_FRAMES, e && atoi(e) > 0 ? e : "256"); }"""),

    ("libs/audio/cellAudio.c",
     rb"""    want.callback = NULL; /* We'll use SDL_QueueAudio */""",
     rb"""    /* queued through SDL_PutAudioStreamData */"""),

    ("libs/audio/cellAudio.c",
     rb"""    s_sdl_audio_dev = SDL_OpenAudioDevice(NULL, 0, &want, &have, 0);""",
     rb"""    s_sdl_audio_dev = SDL_OpenAudioDeviceStream(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK, &spec, NULL, NULL);"""),

    ("libs/audio/cellAudio.c",
     rb"""    if (s_sdl_audio_dev == 0) {""",
     rb"""    if (!s_sdl_audio_dev) {"""),

    ("libs/audio/cellAudio.c",
     rb"""    printf("[cellAudio] SDL device: %d Hz, %d ch, format 0x%x, %u frames\n", have.freq, have.channels, have.format, have.samples);""",
     rb"""    printf("[cellAudio] SDL device: %d Hz, %d ch, format 0x%x, %u frames\n", spec.freq, spec.channels, spec.format, spec.samples);"""),

    ("libs/audio/cellAudio.c",
     rb"""    SDL_PauseAudioDevice(s_sdl_audio_dev, 0); /* Start playback */""",
     rb"""    SDL_ResumeAudioStreamDevice(s_sdl_audio_dev); /* Start playback */"""),

    ("libs/audio/cellAudio.c",
     rb"""        SDL_CloseAudioDevice(s_sdl_audio_dev);""",
     rb"""        SDL_DestroyAudioStream(s_sdl_audio_dev);"""),

    ("libs/audio/cellAudio.c",
     rb"""        s_sdl_audio_dev = 0;""",
     rb"""        s_sdl_audio_dev = NULL;"""),

    ("libs/audio/cellAudio.c",
     rb"""        SDL_QueueAudio(s_sdl_audio_dev, stereo_samples,
                       num_samples * 2 * sizeof(float));""",
     rb"""        SDL_PutAudioStreamData(s_sdl_audio_dev, stereo_samples,
                               num_samples * 2 * sizeof(float));"""),

    ("libs/audio/cellAudio.c",
     rb"""    return SDL_GetQueuedAudioSize(s_sdl_audio_dev) / (2 * sizeof(float)) <""",
     rb"""    return SDL_GetAudioStreamQueued(s_sdl_audio_dev) / (2 * sizeof(float)) <"""),

    ("libs/audio/cellAudio.c",
     rb"""        return SDL_GetQueuedAudioSize(s_sdl_audio_dev) / (2 * sizeof(float));""",
     rb"""        return SDL_GetAudioStreamQueued(s_sdl_audio_dev) / (2 * sizeof(float));"""),

    # libs/input/cellPad.c
    ("libs/input/cellPad.c",
     rb"""#include <SDL2/SDL.h>""",
     rb"""#define SDL_ENABLE_OLD_NAMES
#include <SDL3/SDL.h>"""),

    ("libs/input/cellPad.c",
     rb"""static SDL_JoystickID      s_sdl_ids[PAD_MAX_HOST_PORTS] = { -1, -1, -1, -1 };""",
     rb"""static SDL_JoystickID      s_sdl_ids[PAD_MAX_HOST_PORTS] = { 0, 0, 0, 0 };"""),

    ("libs/input/cellPad.c",
     rb"""    s_sdl_ids[p] = -1;""",
     rb"""    s_sdl_ids[p] = 0;"""),

    ("libs/input/cellPad.c",
     rb"""/* Open every game controller SDL lists that no port has yet. */
static void pad_sdl_scan(void)
{
    const int n = SDL_NumJoysticks();   /* also refreshes sdl2-compat's index list */
    for (int idx = 0; idx < n; idx++) {
        if (!SDL_IsGameController(idx)) continue;
        const SDL_JoystickID id = SDL_JoystickGetDeviceInstanceID(idx);
        if (id < 0 || pad_sdl_port_of(id) >= 0) continue;
        const SDL_JoystickGUID guid = SDL_JoystickGetDeviceGUID(idx);
        int port = -1, back = 0;
        for (int p = 0; p < PAD_MAX_HOST_PORTS && port < 0; p++)
            if (!s_sdl_controllers[p] && s_sdl_had[p] && !memcmp(&s_sdl_last_guid[p], &guid, sizeof guid)) { port = p; back = 1; }
        for (int p = 0; p < PAD_MAX_HOST_PORTS && port < 0; p++)
            if (!s_sdl_controllers[p]) port = p;
        if (port < 0) return;                 /* every port has a controller */
        SDL_GameController* gc = SDL_GameControllerOpen(idx);
        if (!gc) {
            fprintf(stderr, "[cellPad] SDL controller %d: open failed: %s\n", idx, SDL_GetError());
            continue;
        }
        /* The on-screen pad (an SDL virtual joystick, opened first) holds
         * port 0; a real gamepad arriving later would be player 2. Put the
         * real one on port 0 and move the virtual one to the port it got. */
        const char* name0 = s_sdl_controllers[0] ? SDL_JoystickName(SDL_GameControllerGetJoystick(s_sdl_controllers[0])) : NULL;
        if (port > 0 && name0 && !SDL_JoystickIsVirtual(idx) && strcmp(name0, "Touch Pad") == 0) {
            s_sdl_controllers[port] = s_sdl_controllers[0]; s_sdl_ids[port] = s_sdl_ids[0];
            s_sdl_last_guid[port] = s_sdl_last_guid[0]; s_sdl_had[port] = s_sdl_had[0];
            s_rumble[port] = s_rumble[0];
            fprintf(stderr, "[cellPad] on-screen pad moved to port %d: a real gamepad takes port 0\n", port);
            port = 0;
        }
        s_sdl_controllers[port] = gc;
        s_sdl_ids[port] = id;
        s_sdl_last_guid[port] = guid;
        s_sdl_had[port] = 1;
        memset(&s_rumble[port], 0, sizeof s_rumble[port]);   /* nothing left over from before */
        SDL_GameControllerRumble(gc, 0, 0, 0);
        const char* name = SDL_GameControllerName(gc);
        fprintf(stderr, "[cellPad] SDL controller %s on port %d: %s (instance %d)%s\n",
                back ? "reconnected" : "connected", port, name ? name : "?", (int)id,
                SDL_GameControllerHasRumble(gc) ? "" : " (no rumble)");
    }
}""",
     rb"""/* Open every game controller SDL lists that no port has yet. */
static void pad_sdl_scan(void)
{
    int n = 0;
    SDL_JoystickID *ids = SDL_GetJoysticks(&n);
    if (!ids) return;
    for (int i = 0; i < n; i++) {
        const SDL_JoystickID id = ids[i];
        if (!id || !SDL_IsGamepad(id)) continue;
        if (pad_sdl_port_of(id) >= 0) continue;
        const SDL_GUID guid = SDL_GetJoystickGUIDForID(id);
        int port = -1, back = 0;
        for (int p = 0; p < PAD_MAX_HOST_PORTS && port < 0; p++)
            if (!s_sdl_controllers[p] && s_sdl_had[p] && !memcmp(&s_sdl_last_guid[p], &guid, sizeof guid)) { port = p; back = 1; }
        for (int p = 0; p < PAD_MAX_HOST_PORTS && port < 0; p++)
            if (!s_sdl_controllers[p]) port = p;
        if (port < 0) break;                 /* every port has a controller */
        SDL_GameController* gc = SDL_OpenGamepad(id);
        if (!gc) {
            fprintf(stderr, "[cellPad] SDL controller %u: open failed: %s\n", (unsigned)id, SDL_GetError());
            continue;
        }
        /* The on-screen pad (an SDL virtual joystick, opened first) holds
         * port 0; a real gamepad arriving later would be player 2. Put the
         * real one on port 0 and move the virtual one to the port it got. */
        const char* name0 = s_sdl_controllers[0] ? SDL_JoystickName(SDL_GameControllerGetJoystick(s_sdl_controllers[0])) : NULL;
        if (port > 0 && name0 && !SDL_IsJoystickVirtual(id) && strcmp(name0, "Touch Pad") == 0) {
            s_sdl_controllers[port] = s_sdl_controllers[0]; s_sdl_ids[port] = s_sdl_ids[0];
            s_sdl_last_guid[port] = s_sdl_last_guid[0]; s_sdl_had[port] = s_sdl_had[0];
            s_rumble[port] = s_rumble[0];
            fprintf(stderr, "[cellPad] on-screen pad moved to port %d: a real gamepad takes port 0\n", port);
            port = 0;
        }
        s_sdl_controllers[port] = gc;
        s_sdl_ids[port] = id;
        s_sdl_last_guid[port] = guid;
        s_sdl_had[port] = 1;
        memset(&s_rumble[port], 0, sizeof s_rumble[port]);   /* nothing left over from before */
        SDL_GameControllerRumble(gc, 0, 0, 0);
        const char* name = SDL_GameControllerName(gc);
        fprintf(stderr, "[cellPad] SDL controller %s on port %d: %s (instance %u)%s\n",
                back ? "reconnected" : "connected", port, name ? name : "?", (unsigned)id,
                SDL_GetBooleanProperty(SDL_GetGamepadProperties(gc), SDL_PROP_GAMEPAD_CAP_RUMBLE_BOOLEAN, false) ? "" : " (no rumble)");
    }
    SDL_free(ids);
}"""),

    ("libs/input/cellPad.c",
     rb"""    /* SDL_JOYAXISMOTION (0x600) up to the touch events (0x700): every
     * joystick and game controller event, which only this file uses. */
    while ((got = SDL_PeepEvents(ev, 32, SDL_GETEVENT, SDL_JOYAXISMOTION, SDL_JOYAXISMOTION + 0xFF)) > 0)
        for (int i = 0; i < got; i++)
            if (ev[i].type == SDL_JOYDEVICEADDED || ev[i].type == SDL_JOYDEVICEREMOVED ||
                ev[i].type == SDL_CONTROLLERDEVICEADDED || ev[i].type == SDL_CONTROLLERDEVICEREMOVED)
                changed = 1;""",
     rb"""    /* SDL_EVENT_JOYSTICK_AXIS_MOTION up to SDL_EVENT_GAMEPAD_STEAM_HANDLE_UPDATED:
     * every joystick and game controller event, which only this file uses. */
    while ((got = SDL_PeepEvents(ev, 32, SDL_GETEVENT, SDL_EVENT_JOYSTICK_AXIS_MOTION, SDL_EVENT_GAMEPAD_STEAM_HANDLE_UPDATED)) > 0)
        for (int i = 0; i < got; i++)
            if (ev[i].type == SDL_EVENT_JOYSTICK_ADDED || ev[i].type == SDL_EVENT_JOYSTICK_REMOVED ||
                ev[i].type == SDL_EVENT_GAMEPAD_ADDED || ev[i].type == SDL_EVENT_GAMEPAD_REMOVED)
                changed = 1;"""),

    ("libs/input/cellPad.c",
     rb"""        if (SDL_WasInit(SDL_INIT_GAMECONTROLLER) == 0) {""",
     rb"""        if (!SDL_WasInit(SDL_INIT_GAMECONTROLLER)) {"""),

    # libs/video/rsx_vulkan_backend.c
    ("libs/video/rsx_vulkan_backend.c",
     rb"""#include <SDL2/SDL.h>
#include <SDL2/SDL_vulkan.h>""",
     rb"""#define SDL_ENABLE_OLD_NAMES
#include <SDL3/SDL.h>
#include <SDL3/SDL_vulkan.h>"""),

    ("libs/video/rsx_vulkan_backend.c",
     rb"""    if (SDL_InitSubSystem(SDL_INIT_VIDEO) != 0) {""",
     rb"""    if (!SDL_InitSubSystem(SDL_INIT_VIDEO)) {"""),

    ("libs/video/rsx_vulkan_backend.c",
     rb"""    Uint32 flags = SDL_WINDOW_VULKAN | SDL_WINDOW_SHOWN;
    if (vk_env_on("PS3RECOMP_VK_FULLSCREEN")) flags |= SDL_WINDOW_FULLSCREEN_DESKTOP;
    s_vk.window = SDL_CreateWindow(title && title[0] ? title : "ps3recomp",
                                   SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED,
                                   (int)s_vk.width, (int)s_vk.height, flags);
    s_vk.windowed = 1;          /* so vk_window_drop also shuts SDL video down */
    if (s_vk.window && (flags & SDL_WINDOW_FULLSCREEN_DESKTOP)) SDL_ShowCursor(SDL_DISABLE);""",
     rb"""    Uint32 flags = SDL_WINDOW_VULKAN;
    if (vk_env_on("PS3RECOMP_VK_FULLSCREEN")) flags |= SDL_WINDOW_FULLSCREEN;
    s_vk.window = SDL_CreateWindow(title && title[0] ? title : "ps3recomp",
                                   (int)s_vk.width, (int)s_vk.height, flags);
    s_vk.windowed = 1;          /* so vk_window_drop also shuts SDL video down */
    if (s_vk.window && (flags & SDL_WINDOW_FULLSCREEN)) SDL_HideCursor();"""),

    ("libs/video/rsx_vulkan_backend.c",
     rb"""    unsigned n = 0;
    if (!SDL_Vulkan_GetInstanceExtensions(s_vk.window, &n, NULL) || n == 0 || n > 16 ||
        !SDL_Vulkan_GetInstanceExtensions(s_vk.window, &n, s_vk.inst_exts)) {
        char why[256];
        snprintf(why, sizeof why, "no Vulkan surface extensions (%s)", SDL_GetError());
        vk_window_drop(why);
        return;
    }
    s_vk.inst_ext_count = n;""",
     rb"""    Uint32 n = 0;
    const char *const *exts = SDL_Vulkan_GetInstanceExtensions(&n);
    if (!exts || n == 0 || n > 16) {
        char why[256];
        snprintf(why, sizeof why, "no Vulkan surface extensions (%s)", SDL_GetError());
        vk_window_drop(why);
        return;
    }
    for (Uint32 i = 0; i < n; i++) s_vk.inst_exts[i] = exts[i];
    s_vk.inst_ext_count = n;"""),

    ("libs/video/rsx_vulkan_backend.c",
     rb"""        SDL_Vulkan_GetDrawableSize(s_vk.window, &w, &hh);""",
     rb"""        SDL_GetWindowSizeInPixels(s_vk.window, &w, &hh);"""),

    ("libs/video/rsx_vulkan_backend.c",
     rb"""    if (!s_vk.surface && !SDL_Vulkan_CreateSurface(s_vk.window, s_vk.instance, &s_vk.surface)) {""",
     rb"""    if (!s_vk.surface && !SDL_Vulkan_CreateSurface(s_vk.window, s_vk.instance, NULL, &s_vk.surface)) {"""),

    ("libs/video/rsx_vulkan_backend.c",
     rb"""        } else if (!SDL_Vulkan_CreateSurface(s_vk.window, s_vk.instance, &s_vk.surface)) {""",
     rb"""        } else if (!SDL_Vulkan_CreateSurface(s_vk.window, s_vk.instance, NULL, &s_vk.surface)) {"""),

    ("libs/video/rsx_vulkan_backend.c",
     rb"""    const Uint64 now = SDL_GetTicks64();""",
     rb"""    const Uint64 now = SDL_GetTicks();"""),

    ("libs/video/rsx_vulkan_backend.c",
     rb"""        const Uint32 end = SDL_GetTicks() + (Uint32)(s_vk.hold_seconds * 1000.0);
        while (s_vk.windowed && !SDL_TICKS_PASSED(SDL_GetTicks(), end)) {""",
     rb"""        const Uint64 end = SDL_GetTicks() + (Uint64)(s_vk.hold_seconds * 1000.0);
        while (s_vk.windowed && SDL_GetTicks() < end) {"""),

    ("libs/video/rsx_vulkan_backend.c",
     rb"""            const SDL_Keycode k = e.key.keysym.sym;
            if (k == SDLK_F11 || (k == SDLK_RETURN && (e.key.keysym.mod & KMOD_ALT))) {
                SDL_SetWindowFullscreen(s_vk.window, fs ? 0 : SDL_WINDOW_FULLSCREEN_DESKTOP);
                SDL_ShowCursor(fs ? SDL_ENABLE : SDL_DISABLE);
            } else if (k == SDLK_ESCAPE) {
                if (fs) { SDL_SetWindowFullscreen(s_vk.window, 0); SDL_ShowCursor(SDL_ENABLE); }
                else quit = 1;
            }""",
     rb"""            const SDL_Keycode k = e.key.key;
            if (k == SDLK_F11 || (k == SDLK_RETURN && (e.key.mod & SDL_KMOD_ALT))) {
                SDL_SetWindowFullscreen(s_vk.window, !fs);
                if (fs) SDL_ShowCursor(); else SDL_HideCursor();
            } else if (k == SDLK_ESCAPE) {
                if (fs) { SDL_SetWindowFullscreen(s_vk.window, false); SDL_ShowCursor(); }
                else quit = 1;
            }"""),

]


def apply_edits(root):
    files = []
    for file, _, _ in EDITS:
        if file not in files:
            files.append(file)

    for file in files:
        path = Path(root) / file
        data = path.read_bytes()
        file_edits = [(old, new) for f, old, new in EDITS if f == file]
        CRLF, LF = bytes([13, 10]), bytes([10])
        if CRLF in data:
            file_edits = [(o.replace(LF, CRLF), n.replace(LF, CRLF)) for o, n in file_edits]

        for old, _ in file_edits:
            count = data.count(old)
            assert count == 1, f"{file}: old string count {count} for {old!r}"

        for old, new in file_edits:
            data = data.replace(old, new)

        path.write_bytes(data)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: apply_sdl3.py ROOT", file=sys.stderr)
        sys.exit(2)
    apply_edits(sys.argv[1])
