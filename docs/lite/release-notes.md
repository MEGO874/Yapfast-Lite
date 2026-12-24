## Windows x64 portable build

**[Download YapfastLite-Windows-x64.zip](https://github.com/MEGO874/Yapfast-Lite/releases/download/v0.5.1-lite.1/YapfastLite-Windows-x64.zip)**, extract the full folder and run **YapfastLite.exe**. To try the interface without an account, run **Demo.cmd**.

This is the first Windows release of this independent fork of [Yapfast 0.5.1](https://github.com/yapfast/yapfast/tree/7ed065263899a044936450da1fbd599f001e0032). The executable is unsigned. Third-party Discord clients can put your account at [risk of suspension](https://github.com/yapfast/yapfast#will-discord-ban-me).

### What changes in Lite

- Smaller channel, image and animation caches. Closing to the tray keeps two recent channels in memory.
- Native Rust interface with iced and software rendering. No Electron or WebView2 installation is needed.
- RNNoise by default, voice calls, a tray memory readout and a local notification check.
- A separate Windows profile and credentials. Upstream automatic updates, Matrix and plugin loading are disabled in this build.

### What was tested

Five launches on one Windows laptop reached a visible window in a median of 115 ms with warm caches. Median private memory was 21.4 MiB in a simulated chat and 14.7 MiB in the tray. Real workloads can exceed 100 MB.

Voice and reconnect tests used a separate build with virtual audio. Live Discord calls and visible notification banners were not verified. See the [measurements and limitations](https://github.com/MEGO874/Yapfast-Lite/blob/v0.5.1-lite.1/docs/lite/benchmarks.md).

### Files

| File | Purpose |
| --- | --- |
| `YapfastLite-Windows-x64.zip` | The app, offline demo launcher, English and Russian guides, build details and notices |
| `YapfastLite-source.zip` | Complete matching source with the Lite build and test scripts |
| `YapfastLite-tests.html` | Offline report in Russian with an embedded chart and downloadable CSV |
| `SHA256SUMS.txt` | SHA-256 checksums for the three downloads above |

Run `Get-FileHash .\YapfastLite-Windows-x64.zip` in PowerShell and compare the value with `SHA256SUMS.txt`. The application is licensed under [GPL-3.0-or-later](https://github.com/MEGO874/Yapfast-Lite/blob/v0.5.1-lite.1/LICENSE). The original Lite release notes and guides are [CC BY 4.0](https://github.com/MEGO874/Yapfast-Lite/blob/v0.5.1-lite.1/LICENSES/README.md).
