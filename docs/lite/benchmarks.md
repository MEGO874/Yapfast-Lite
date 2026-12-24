# Windows memory and startup measurements

These measurements describe **v0.5.1-lite.1** on one Windows x64 laptop. All conversations and user profiles came from the local test server or the offline preview. The results describe a controlled workload. Real Discord startup, media, screen sharing and large communities can behave differently.

[16 successful runs in CSV](runs.csv) · [Detailed offline report in Russian, including a time series](https://github.com/MEGO874/Yapfast-Lite/releases/download/v0.5.1-lite.1/YapfastLite-tests.html) · [Measurement script](../../testing/lite_windows.py)

## Portable executable

| Workload | Private working set | Runs |
| --- | ---: | ---: |
| Sign-in screen | 7.76 MiB | 1 |
| Local preview | 8.57 MiB | 1 |
| Chat with 20 servers and 60 extra direct conversations | 21.37 MiB | 5 |
| Same profile after closing to the tray | 14.69 MiB | 5 |
| Chat with 80 servers and 350 extra direct conversations at 1920 × 1080 | 32.21 MiB | 3 |

Each result is the median of the per-run phase medians. The three additional burst runs sent 1,000 message events each. The maximum sampled private working set across the 13 portable runs was **65.031 MiB**. Windows reported a **109.949 MiB** peak total working set, which includes shared pages. Those metrics answer different questions. The **100 MB target** is a design goal. Windows can allocate more.

Five runs at 1120 × 760 produced the following startup measurements, starting from process launch. The test hashed the EXE first, so the OS file cache was warm.

| First observed event | Median | Range |
| --- | ---: | ---: |
| Window appeared | 115 ms | 110–140 ms |
| Local conversation rendered | 235 ms | 223–275 ms |

## Voice, notifications and reconnects

Three more runs used a separate executable compiled with `lite-fixture`. It uses the same client code with a synthetic audio source and sink. The portable EXE does not include this test mode.

| Phase | Median private working set |
| --- | ---: |
| Direct call, RNNoise | 25.52 MiB |
| Voice channel, RNNoise | 24.78 MiB |
| Same voice channel in the tray | 19.15 MiB |
| Voice channel, DeepFilterNet | 37.71 MiB |
| Large profile, voice channel at 1440 × 900 | 40.98 MiB |
| Five minutes in the tray after reconnecting | 32.29 MiB |

The stress run switched through 60 channels, verified the order of 1,000 events and checked that the last message appeared. The test server dropped a voice connection. The client resumed it and exchanged audio after five more minutes in the tray. All 27 stress checks passed.

Windows accepted local, message and incoming-call notifications. The test suppressed the visible banners. A separate two-peer test sent 50 Opus frames in each direction through DAVE. The local voice server did not negotiate DAVE. These checks do not establish live Discord call quality, microphone performance or banner visibility on another PC.

The optional DeepFilterNet scenario needed two retries. The first capture missed the restored window and the next saw a minimized window. At a fixed 1120 × 760 the test saw it reopen. The cause of the earlier window states is unknown. The CSV records the completed runs.

## How to reproduce

Follow the [build guide](build.md). Run one trial at a time with Bun and Python on PATH. The harness uses `127.0.0.1:18400`, a separate test profile and a window that moves outside the visible desktop after startup. Give each invocation a fresh output directory. Only the local test client and its children count toward the memory figures. The server and the Python runner are excluded.

```bat
python testing\lite_windows.py --exe YapfastLite.exe --out bench-chat --scenario desktop --repeat 5 --tray --settle 4
python testing\lite_windows.py --exe YapfastLite.exe --out bench-wide --scenario desktop --size large --window-size 1920x1080 --repeat 3 --settle 4
python testing\lite_windows.py --exe YapfastLite.exe --out bench-burst --scenario burst --size large --window-size 1920x1080
build-lite.cmd fixture
python testing\lite_windows.py --exe YapfastLite-fixture.exe --out bench-calls --scenario calls
python testing\lite_windows.py --exe YapfastLite-fixture.exe --out bench-deep --scenario calls --suppressor deepfilternet --window-size 1120x760
python testing\lite_windows.py --exe YapfastLite-fixture.exe --out bench-load --scenario load --size large --window-size 1440x900 --rooms 60 --resume --soak 300
```

Use `--scenario login` and `--scenario demo` for the two small runs. To repeat the burst test, use a different `--out` folder each time. The CSV leaves fields blank when a phase does not apply.

Windows reports private pages through [PROCESS_MEMORY_COUNTERS_EX2](https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-process_memory_counters_ex2). A MiB is 1,048,576 bytes. A brief private allocation can fall between samples. The process peak for all resident pages is a separate high-water mark.
