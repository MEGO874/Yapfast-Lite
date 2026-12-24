## Windows x64

**[Download the installer](https://github.com/MEGO874/Yapfast-Lite/releases/download/v0.5.1-lite.1/YapfastLite-Setup-x64.exe)** · English and Russian · 50.5 MB

Run the EXE and open **Yapfast Lite** from the Start menu. Setup installs for your Windows account without administrator rights. To try it without signing in, choose **Explore local preview**.

Prefer a [portable ZIP](https://github.com/MEGO874/Yapfast-Lite/releases/download/v0.5.1-lite.1/YapfastLite-Windows-x64.zip)? Extract the whole folder, then open **YapfastLite.exe** or **Demo.cmd**. Both editions contain the same client and share your local Lite profile. Quit from the tray before switching editions. Uninstalling keeps your profile and saved login.

This is the first Windows release of this independent fork of [Yapfast 0.5.1](https://github.com/yapfast/yapfast/tree/7ed065263899a044936450da1fbd599f001e0032). The installer and the app are unsigned. Third-party Discord clients can put your account at [risk of suspension](https://github.com/yapfast/yapfast#will-discord-ban-me).

### What changes in Lite

- Smaller channel, image and animation caches. Closing to the tray keeps two recent channels in memory.
- Native Rust interface with iced and software rendering. No Electron or WebView2 installation is needed.
- RNNoise by default, voice calls, a tray memory readout and a local notification check.
- A separate Windows profile and credentials. Upstream automatic updates, Matrix and plugin loading are disabled in this build.

### What was tested

Five launches on one Windows laptop reached a visible window in a median of 115 ms with warm caches. Median private memory was 21.4 MiB in a simulated chat and 14.7 MiB in the tray. Real workloads can exceed 100 MB.

Voice and reconnect tests used a separate build with virtual audio. Live Discord calls and visible notification banners were not verified. See the [measurements and limitations](https://github.com/MEGO874/Yapfast-Lite/blob/v0.5.1-lite.1/docs/lite/benchmarks.md).

The installer was tested on Windows with a Russian installation, an English reinstall, an offline preview and an uninstall. The installed client matched the portable executable byte for byte.

### Files

| File | Purpose |
| --- | --- |
| `YapfastLite-Setup-x64.exe` | Per-user installer with Start menu shortcut, optional desktop shortcut and uninstaller |
| [`YapfastLite-Setup-x64.exe.sha256`](https://github.com/MEGO874/Yapfast-Lite/releases/download/v0.5.1-lite.1/YapfastLite-Setup-x64.exe.sha256) | SHA-256 checksum for the installer |
| `YapfastLite-Windows-x64.zip` | The app, offline demo launcher, English and Russian guides, build details and notices |
| `YapfastLite-source.zip` | Matching client source with the Lite build and test scripts |
| `YapfastLite-tests.html` | Offline report in Russian with an embedded chart and downloadable CSV |
| `SHA256SUMS.txt` | SHA-256 checksums for both ZIPs and the HTML report |

Run `Get-FileHash .\YapfastLite-Setup-x64.exe` in PowerShell and compare the result with `YapfastLite-Setup-x64.exe.sha256`. For the portable ZIP, use its filename and `SHA256SUMS.txt`.

The [installer scripts and quick start](https://github.com/MEGO874/Yapfast-Lite/tree/main/packaging/windows) were added after the client tag. The application is licensed under [GPL-3.0-or-later](https://github.com/MEGO874/Yapfast-Lite/blob/v0.5.1-lite.1/LICENSE). The original Lite release notes and guides are [CC BY 4.0](https://github.com/MEGO874/Yapfast-Lite/blob/v0.5.1-lite.1/LICENSES/README.md).
