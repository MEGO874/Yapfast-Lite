# Build Yapfast Lite on Windows

Use this guide for the Windows x64 package. The root workspace still contains other upstream targets. The Lite build selects `desktop,discord` with default features disabled.

## Tools

Use a short checkout path to leave room for generated C++ filenames. You need Git, Visual Studio 2022 Build Tools with the Desktop development with C++ workload, the Windows SDK, CMake, rustup and the MSVC x64 Rust toolchain. The [toolchain file](../../rust-toolchain.toml) pins Rust 1.100.1. Keep [Cargo.lock](../../Cargo.lock) intact.

The following downloads were used for this release. Check the SHA-256 of the original archive or installer before use. Bun is needed for the test server. Python 3.10 or later is needed for the measurement script.

| Tool | SHA-256 |
| --- | --- |
| [LLVM 21.1.8](https://github.com/llvm/llvm-project/releases/download/llvmorg-21.1.8/LLVM-21.1.8-win64.exe) | `7a5386c26497db1691f320121e5b113364dd0274b98e55f15f4dbc00c0450113` |
| [NASM 3.02](https://www.nasm.us/pub/nasm/releasebuilds/3.02/win64/nasm-3.02-installer-x64.exe) | `0ddb40310861eb29f4d649feb9466779982a2d251c0db2b9cf0d21cf591171f3` |
| [WebRTC 51ef663](https://github.com/livekit/rust-sdks/releases/download/webrtc-51ef663/webrtc-win-x64-release.zip) | `0a56a5c91b3b7b4222082b8a09388d16a802cde22d67295beb24c55700755b30` |
| [protoc 37.1](https://github.com/protocolbuffers/protobuf/releases/download/v37.1/protoc-37.1-win64.zip) | `45c8ba4bd45cee831504da9a1bd410e5c50e3a48bf658553de5586071e7640c0` |
| [Bun 1.5.0 (tests)](https://github.com/oven-sh/bun/releases/download/bun-v1.5.0/bun-windows-x64.zip) | `a0d14cdac6a3b97cb232fa0786fd371f2634241067e3e6b7f0ed73dcb3054511` |

## Compile the desktop app

Open **x64 Native Tools Command Prompt for VS 2022**. If you already have the source, start in the folder containing `build-lite.cmd`. To check out this release from scratch, use the commands below.

```bat
git clone --branch v0.5.1-lite.1 --depth 1 https://github.com/MEGO874/Yapfast-Lite.git C:\src\lite
cd /d C:\src\lite
```

Extract WebRTC and point `LK_CUSTOM_WEBRTC` at the directory containing `include` and `lib\webrtc.lib`. Adjust these example paths to match your installation. LLVM must supply `libclang.dll`, `clang-cl.exe`, `lld-link.exe` and `llvm-rc.exe`.

```bat
set "LIBCLANG_PATH=C:\tools\llvm\bin"
set "PROTOC=C:\tools\protobuf\bin\protoc.exe"
set "LK_CUSTOM_WEBRTC=C:\tools\win-x64-release"
set "PATH=%LIBCLANG_PATH%;C:\tools\nasm;C:\tools\protobuf\bin;%PATH%"
build-lite.cmd
```

The [build script](../../build-lite.cmd) runs Cargo with the locked dependency graph and copies `YapfastLite.exe` to the checkout root. It uses the optimized `fast` profile, static CRT and up to three Cargo jobs by default. To reduce CPU load on a laptop, set `CARGO_BUILD_JOBS=1` before the build. A cold build needs several gigabytes of disk space.

If you get a compiler error during native dependency setup, check the tool paths above, clear inherited `CC` and `CXX` overrides in this terminal and confirm that `ml64.exe` is on the developer prompt's PATH. For path remapping during packaging, use a Windows user profile path without spaces. Build metadata can change the file hash across machines.

## Verify without signing in

Run `YapfastLite.exe --preview` to open local sample conversations. The smoke check and automated suites below also work without signing in to Discord. Put Bun on PATH before starting the suites.

```bat
YapfastLite.exe --smoke-test
build-lite.cmd check
build-lite.cmd extended
```

The suites cover selected audio, encryption, cache, user interface, notification and recovery paths. For the 23 additional service checks, keep `YapfastLite.exe` at the checkout root and replace the example file below with the absolute path to the `yapfast_core-*.exe` test binary printed by `build-lite.cmd check`.

```bat
python testing\lite_windows.py --scenario services --exe "C:\path\to\yapfast_core-0123456789abcdef.exe" --out bench-services
```

See [the measurement guide](benchmarks.md) for the desktop and voice scenarios. Keep the `lite-fixture` build separate. It uses virtual audio and is only for the local test server.

## Packaging

The [release page](https://github.com/MEGO874/Yapfast-Lite/releases/tag/v0.5.1-lite.1) includes the installer, portable ZIP, matching client source, test report and checksums. The ZIP contains build metadata, both language guides and the dependency license bundle. Run the included `Demo.cmd` for an isolated preview.

Upstream CI, release workflows and templates are preserved under [`.github/upstream`](../../.github/upstream). They describe upstream targets and are inactive here. The Windows package does not update from upstream nightlies.

### Build the installer for 0.5.1-lite.1

The installer packs the same client as the published ZIP. The [packaging scripts](../../packaging/windows/build-lite-setup.ps1) were added on `main` after the client tag. Use a checkout of `main` for this step. You only need PowerShell on Windows and [Inno Setup](https://jrsoftware.org/isdl.php) 7.1.1 x64. Put `ISCC.exe` on PATH or pass the full path with `-Compiler`.

From the root of that checkout, run these commands in PowerShell with a fresh download directory.

```powershell
$zip = Join-Path $env:TEMP 'YapfastLite-Windows-x64.zip'
Invoke-WebRequest -Uri 'https://github.com/MEGO874/Yapfast-Lite/releases/download/v0.5.1-lite.1/YapfastLite-Windows-x64.zip' -OutFile $zip
.\packaging\windows\build-lite-setup.ps1 -Archive $zip
```

The build verifies the ZIP, its extracted files, the app icon and the executable before compiling [the Inno Setup script](../../packaging/windows/yapfast-lite.iss). It writes `dist\YapfastLite-Setup-x64.exe` and its `.sha256` file. The installer has its own timestamps, so a rebuild can produce a different installer hash.

For a manual check on a clean Windows account, install to a folder with spaces, open the offline demo, quit from the tray and rerun setup. Check the Start menu shortcut, then uninstall from Windows Settings. The installer does not copy or remove a user's profile.
