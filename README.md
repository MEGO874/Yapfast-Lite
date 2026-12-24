# Yapfast Lite

A lightweight Discord client for **Windows x64**. Chat, join voice calls and receive desktop notifications from a native Rust app. The interface uses [iced](https://iced.rs/) and software rendering. It runs without Electron, Chromium or WebView2.

**[Download for Windows x64](https://github.com/MEGO874/Yapfast-Lite/releases/latest/download/YapfastLite-Windows-x64.zip)** · [Release notes and checksums](https://github.com/MEGO874/Yapfast-Lite/releases/latest) · [Benchmarks](docs/lite/benchmarks.md) · [Build from source](docs/lite/build.md)

> [!WARNING]
> This is an independent, unsigned build based on [Yapfast 0.5.1](https://github.com/yapfast/yapfast/tree/7ed065263899a044936450da1fbd599f001e0032). Discord does not endorse it. Using a third-party client can put your account at [risk of suspension](https://github.com/yapfast/yapfast#will-discord-ban-me). Try the local demo before deciding whether to sign in.

![Yapfast Lite showing a sample conversation in the offline preview, with channels on the left and members on the right](docs/lite/preview.png)

## Get started

1. Download `YapfastLite-Windows-x64.zip` from **Releases**. To verify it, run `Get-FileHash .\YapfastLite-Windows-x64.zip` in PowerShell and compare the result with `SHA256SUMS.txt`.
2. Extract the entire ZIP. Run **Demo.cmd** for a local preview with fictional conversations. The demo uses a separate profile and needs no Discord account.
3. For normal use, open **YapfastLite.exe**. If you decide to connect, choose **Show the code** and follow the [Discord QR sign-in instructions](https://support.discord.com/hc/en-us/articles/360039213771-QR-Code-Login-FAQ). Only approve a request you started. Keep login codes and credentials private.

Lite keeps its own profile in `%LOCALAPPDATA%\YapfastLite` and uses the Windows credential store. It does not import a session from Vesktop. Once signed in, you can fully quit other Discord clients to avoid duplicate notifications and extra memory use.

## Everyday use

| Task | How |
| --- | --- |
| Check memory | Right-click the tray icon. The first line shows the app's current private working set. |
| Test notifications | Choose **Test notification** in the tray menu. If the banner is missing, check Windows notification settings and Do not disturb. |
| Join a call | Open a voice channel or a direct conversation. Check the input and output devices in **Voice & Video**. RNNoise is the default. |
| Keep receiving messages | Close the window to the tray with that option enabled. **Quit** in the tray ends the process and stops notifications. |
| Update | Quit Lite, extract the next release to a fresh folder and run the new EXE. Your profile stays in place. |

This build targets Discord on Windows. It omits Matrix, plugin loading and automatic updates from upstream. Vencord plugins and themes do not carry over.

## Memory and startup

Lite keeps up to eight recent channels in memory, drops to two in the tray and releases unused pictures. When many messages arrive together, it processes up to 32 in one update. A single message still appears immediately.

| Scenario | Median private working set |
| --- | ---: |
| Chat, 20 simulated servers | 21.4 MiB |
| Same profile in the tray | 14.7 MiB |
| Chat, 80 simulated servers at 1920 × 1080 | 32.2 MiB |
| Voice channel with virtual audio¹ | 24.8 MiB |

On one Windows PC with a warm file cache, five launches reached a visible window in **115 ms** and a rendered local conversation in **235 ms** at the median. Internet sign-in time is separate.

¹ Voice tests used a separate build with virtual devices. The standard tests peaked at **65.0 MiB** of sampled private memory and **109.9 MiB** of total resident memory including shared pages. Video, screen sharing, large images and real accounts can use more. There is no hard memory cap. See the [test setup, raw results and limits](docs/lite/benchmarks.md).

## Development

Use [the Windows build guide](docs/lite/build.md) for tools, checks and the `build-lite.cmd` entry point. [Russian build notes](BUILD-LITE.md) are also available. The [upstream README](README.upstream.md) describes the original project and its other platforms.

Report Lite-specific problems in [Issues](https://github.com/MEGO874/Yapfast-Lite/issues). Include your Windows version, Lite version and steps to reproduce. Remove private messages, usernames, login codes and credentials from any screenshots or logs.

## Credits and licenses

Yapfast Lite builds on the work of [Yapfast and its contributors](https://github.com/yapfast/yapfast/graphs/contributors). The application and its modifications are distributed under [GPL-3.0-or-later](LICENSE). Original Lite documentation and benchmark tables by [MEGO874](https://github.com/MEGO874) are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [License details and exclusions](LICENSES/README.md) cover the inherited files, screenshot and third-party assets.
