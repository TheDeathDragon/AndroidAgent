# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions
are `YYMM.NNNN` (year-month + zero-padded `git rev-list --count HEAD`).

## [Unreleased]

## [2612.0033] - 2026-12-10

### Added
- `/hierarchy?windows=true` dumps every interactive window (app, keyboard, status and navigation bars, notification shade, system dialogs, overlays), top-most first, each tree inside a `<window>` element with its type, layer, title, package and bounds. The default response is unchanged. `/info` `features` gains `hierarchy-windows`.
- CLI: `--window active|all|app|ime|system|overlay` on `ui`, `tap`, `type` and `wait` (default `active`). `ui` prints a `windows` table and a `win` column; ambiguous `tap` / `type` candidates name their window; an agent without the feature is reported instead of being read as "all windows".

### Fixed
- `/hierarchy` keeps the UiAutomation service flags fixed and applies `compressed` while walking, the way the framework does (unimportant views skipped, their children promoted). Switching `compressed` used to call `setServiceInfo`, which empties the node cache: alternating requests cost 122 ms instead of 37 ms for the active window and 202 ms instead of 41 ms for all windows (medians, Display settings, Android 17). Output is unchanged on every screen compared, except that an empty Compose host with no content is left out of compressed dumps.
- CLI: stdout and stderr are UTF-8 whatever the pipe's encoding; on a Windows ANSI code page, device text such as the U+2011 in "Wi‑Fi" failed the command or reached the reader as mojibake.

## [2611.0025] - 2026-11-21

### Added
- HTTP/1.1 Keep-Alive transport with clean shutdown.
- `/input/tap`, `/input/swipe`, `/input/key`, `/input/text`, `/input/global`, `/input/batch` with a direct `InputManager` fast path and `UiAutomation` fallback.
- `/screenshot` formats (PNG, JPEG, RGBA), `scale`, `crop` and a `fast=true` VirtualDisplay mirror (SurfaceControl on Android 10-13; minSdk 29).
- `/input/swipe` `easing=linear` (constant velocity like `adb shell input swipe`, so lists fling); the default `ease` slows to a stop.
- `/info` reports the current-rotation `width` / `height` / `rotation`, `jarSha256` of the loaded jar and a `features` list (`swipe-easing`).
- `/locales` and `/set-locale` (from `agent-fixes`); `/set-locale` rejects languages missing from the device's assets.
- One atrace section per request (`agent /path`), visible with `atrace_apps: "app_process"`.
- Python AXI CLI (`cli/`) and the generated `android-agent` skill.

### Changed
- PNG screenshots use a fast lossless encoder (~200 ms instead of 430-640 ms per 720x1640 frame), always RGB.
- The `fast` mirror is released 5 s after the last fast capture; a live mirror doubled SurfaceFlinger CPU and raised visible jank 5 -> 52 frames while scrolling.
- CLI: each device is reached through its own adb-assigned forward (never a fixed host port); `status` and the session hook report per device; `--host` connects directly; `swipe` defaults to `--easing linear`; `screen` defaults to `--no-fast`; `launch` resolves the launcher activity on the device; an `ok: false` injection exits 1; gesture timeouts follow the gesture length.

### Fixed
- `/signature` returns 404 for a package that is not installed instead of an empty 200.
- One malformed package no longer empties the whole `/packages` list.
- `/hierarchy` keeps emoji and other surrogate pairs instead of replacing each half with `.`.
- Mirror teardown runs on the mirror thread, so closing the `ImageReader` cannot race a frame read.
- CLI `launch` validates package and component names (`com.x;reboot` reached the shell), quotes components containing `$`, and no longer misreads a component named like `.ExceptionViewer` as a failure.

## [2605.0001] - 2026-05-13

### Added
- Initial release.
