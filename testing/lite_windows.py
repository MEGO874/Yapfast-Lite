"""Measure a Windows build on the bundled loopback-only fake Discord.

Run from the source tree with Python 3.10+ and Bun. No third-party Python
modules, real account, microphone, or changes to the system volume.
Use calls and load only with the separate lite-fixture build. The burst
scenario exercises the ordinary EXE without any virtual audio.
"""
from __future__ import annotations

import argparse
import contextlib
import ctypes as c
from ctypes import wintypes as w
from datetime import datetime, timezone
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import socket
import statistics
import subprocess
import time
import winreg


ROOT = Path(__file__).resolve().parents[1]
MIB = 1024**2
HOST, PORT = "127.0.0.1", 18400
TOAST_REGISTRATION = r"Software\Classes\AppUserModelId\local.YapfastLite.Fixture"
K = c.WinDLL("kernel32", use_last_error=True)
U = c.WinDLL("user32", use_last_error=True)


class Memory(c.Structure):
    _fields_ = [("cb", w.DWORD), ("faults", w.DWORD)] + [
        (key, c.c_size_t) for key in
        "peakws ws pagedpeak paged nonpagedpeak nonpaged page peakpage commit privatews".split()
    ] + [("shared", c.c_uint64)]


class ProcessEntry(c.Structure):
    _fields_ = [
        ("size", w.DWORD), ("usage", w.DWORD), ("pid", w.DWORD),
        ("heap", c.c_size_t), ("module", w.DWORD), ("threads", w.DWORD),
        ("parent", w.DWORD), ("priority", w.LONG), ("flags", w.DWORD),
        ("name", w.WCHAR * 260),
    ]


def api(dll, name, result, *parameters):
    fn = getattr(dll, name)
    fn.argtypes, fn.restype = parameters, result
    return fn


get_info = api(K, "K32GetProcessMemoryInfo", w.BOOL, w.HANDLE, c.POINTER(Memory), w.DWORD)
snapshot = api(K, "CreateToolhelp32Snapshot", w.HANDLE, w.DWORD, w.DWORD)
first = api(K, "Process32FirstW", w.BOOL, w.HANDLE, c.POINTER(ProcessEntry))
next_entry = api(K, "Process32NextW", w.BOOL, w.HANDLE, c.POINTER(ProcessEntry))
open_process = api(K, "OpenProcess", w.HANDLE, w.DWORD, w.BOOL, w.DWORD)
close = api(K, "CloseHandle", w.BOOL, w.HANDLE)
callback = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
windows = api(U, "EnumWindows", w.BOOL, callback, w.LPARAM)
get_pid = api(U, "GetWindowThreadProcessId", w.DWORD, w.HWND, c.POINTER(w.DWORD))
visible = api(U, "IsWindowVisible", w.BOOL, w.HWND)
rectangle = api(U, "GetClientRect", w.BOOL, w.HWND, c.POINTER(w.RECT))
position = api(U, "SetWindowPos", w.BOOL, w.HWND, w.HWND, c.c_int, c.c_int, c.c_int, c.c_int, w.UINT)
metric = api(U, "GetSystemMetrics", c.c_int, c.c_int)
iconic = api(U, "IsIconic", w.BOOL, w.HWND)
placed = set()


def client_window(pid):
    dimensions = []

    @callback
    def visit(hwnd, _):
        who, rect = w.DWORD(), w.RECT()
        if (get_pid(hwnd, c.byref(who)) and who.value == pid and visible(hwnd) and not iconic(hwnd)
                and rectangle(hwnd, c.byref(rect)) and rect.right > 300 and rect.bottom > 200):
            dimensions.append((rect.right, rect.bottom))
            # Some window backends explicitly show their main window even
            # when started with SW_HIDE. After timing it, park only the new
            # test window to the left of the virtual screen without focus,
            # resizing or minimizing. Its render surface stays allocated.
            if (pid, hwnd) not in placed:
                # HWND_BOTTOM, NOACTIVATE | NOSIZE | ASYNCWINDOWPOS.
                x = metric(76) - rect.right - 128  # SM_XVIRTUALSCREEN
                if position(hwnd, 1, x, 0, 0, 0, 0x4011):
                    placed.add((pid, hwnd))
            return False
        return True

    windows(visit, 0)
    return dimensions[0] if dimensions else None


def process_tree(pid):
    """Only the test client's descendant PIDs. The server is its sibling."""
    handle = snapshot(2, 0)
    if handle == c.c_void_p(-1).value:
        raise c.WinError(c.get_last_error())
    try:
        proc = ProcessEntry()
        proc.size = c.sizeof(proc)
        parents = {}
        if not first(handle, c.byref(proc)):
            raise c.WinError(c.get_last_error())
        while True:
            parents[proc.pid] = proc.parent
            if not next_entry(handle, c.byref(proc)):
                break
        group = {pid}
        while True:
            extra = {child for child, parent in parents.items() if parent in group} - group
            if not extra:
                return group
            group.update(extra)
    finally:
        close(handle)


def measure(pid):
    private = commit = working = 0
    peak_working = peak_commit = 0
    tree = process_tree(pid)
    for child in tree:
        handle = open_process(0x0400 | 0x0010, False, child)
        if not handle:
            raise c.WinError(c.get_last_error())
        try:
            info = Memory()
            info.cb = c.sizeof(info)
            if not get_info(handle, c.byref(info), info.cb) or info.privatews == 0:
                raise RuntimeError("Cannot measure PROCESS_MEMORY_COUNTERS_EX2 for the full client")
            private += info.privatews
            commit += info.commit
            working += info.ws
            # Windows keeps the high-water marks from process creation.
            # They catch brief allocations between samples. Per-process
            # peaks cannot be summed into a true simultaneous group peak.
            if child == pid:
                peak_working = info.peakws
                peak_commit = info.peakpage
        finally:
            close(handle)
    return dict(n=len(tree), private=round(private/MIB, 3), commit=round(commit/MIB, 3),
                ws=round(working/MIB, 3), process_peak_ws=round(peak_working/MIB, 3),
                process_peak_commit=round(peak_commit/MIB, 3))


def control(route, post=False):
    connection = http.client.HTTPConnection(HOST, PORT, timeout=5)
    try:
        connection.request("POST" if post else "GET", "/_control/" + route, body=b"" if post else None)
        resp = connection.getresponse()
        payload = resp.read().decode()
        if resp.status != 200:
            raise RuntimeError(f"Fixture {route} HTTP {resp.status}: {payload[:120]}")
        return payload.strip() if post else json.loads(payload)
    finally:
        connection.close()


def voice_stats():
    keep = ("packets", "voiced", "silent", "undecryptable", "spoke", "resumed", "lost")
    return {k: {s: v[s] for s in keep} for k, v in control("voice-audio").items()}


def painted_chat(log, launched):
    """Time both from main() and from the runner's start, including the Windows loader."""
    origin = None
    for line in log.splitlines():
        if "Lite chat view" in line:
            marker = re.search(r"chat_ms=(\d+)", line)
            if marker:
                origin = datetime.fromisoformat(line[:26])
                model_ms = int(marker[1])
        elif origin and "yapfast::frames: presented" in line and re.search(r"\bkpx=[1-9]", line):
            presented = datetime.fromisoformat(line[:26])
            since_main = model_ms + round((presented-origin).total_seconds() * 1000)
            since_launch = round((presented.replace(tzinfo=timezone.utc).timestamp() - launched) * 1000)
            return since_main, since_launch
    return None, None


def start(argv, out, env):
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0
    with out.open("ab") as log:
        return subprocess.Popen(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, env=env, startupinfo=si,
                                creationflags=subprocess.CREATE_NO_WINDOW)


@contextlib.contextmanager
def disposable_toasts(folder):
    """Remove only a new fixture key still pointing into this specific trial."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, TOAST_REGISTRATION):
            raise RuntimeError("Test notification identity already in use")
    except FileNotFoundError:
        pass
    try:
        yield
    finally:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, TOAST_REGISTRATION) as key:
                icon = Path(winreg.QueryValueEx(key, "IconUri")[0]).resolve()
                name = winreg.QueryValueEx(key, "DisplayName")[0]
                owned = (icon.is_relative_to(folder.resolve()) and name == "Yapfast Lite"
                         and winreg.QueryInfoKey(key)[:2] == (0, 2))
            if owned:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, TOAST_REGISTRATION)
        except FileNotFoundError:
            pass


@contextlib.contextmanager
def fixture(args):
    with socket.socket() as check:
        check.bind((HOST, PORT))
    options = ["--host", HOST, "--port", str(PORT)]
    if args.size != "small":
        counts = (20, 60, 15, 90, 200, 20, 3) if args.size == "normal" else (80, 350, 60, 250, 500, 80, 8)
        for name, count in zip(("servers", "dms", "channels", "members", "extra", "authors", "images"), counts):
            options.extend(["--" + name, str(count)])
    proc = start([args.bun, "testing/fake_discord.ts", *options], args.out / "server.log", os.environ)
    try:
        for _ in range(120):
            if proc.poll() is not None:
                raise RuntimeError("Cannot start the loopback server. See server.log")
            try:
                control("history")
                break
            except OSError:
                time.sleep(0.1)
        else:
            raise TimeoutError("Server unavailable")
        yield options
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=8)


class Trial:
    def __init__(self, args, number):
        self.args = args
        self.number = number
        self.root = args.out / ("profile" if not args.fresh else f"profile-{number}")
        self.root.mkdir(exist_ok=True)
        if args.suppressor and not (self.root / "layout.json").exists():
            (self.root / "layout.json").write_text(json.dumps({
                "animate": "hover", "moving_cosmetics": False, "noise_suppression": args.suppressor,
            }), encoding="ascii")
        self.log = self.root / "yapfast.log"
        self.offset = self.log.stat().st_size if self.log.exists() else 0
        self.commands = args.out / f"ui-{number}.txt"
        self.commands.write_text("", encoding="ascii")
        self.samples = []
        self.result = {"run": number, "phases": {}, "events": []}
        self.started = 0
        self.proc = None

    def elapsed(self):
        return int(1000 * (time.perf_counter() - self.started))

    def record(self, detail):
        event = [self.elapsed(), detail]
        print(*event, flush=True)
        self.result["events"].append(event)

    def act(self, line):
        self.record("app " + line)
        if line == "open":
            placed.clear()
        with self.commands.open("a", encoding="ascii") as out:
            out.write(line + "\n")

    def post(self, route):
        self.record("server " + route)
        control(route, post=True)

    def log_text(self):
        # The desktop log rotates after 2,000 lines. The per-run console
        # mirror retains both startup markers and voice events under load.
        console = self.args.out / f"client-{self.number}.log"
        if console.is_file():
            text = console.read_text(encoding="utf8", errors="replace")
            if "starting the iced window" in text or "Lite fixture with virtual devices" in text:
                return text
        if not self.log.is_file():
            return ""
        with self.log.open("rb") as inp:
            inp.seek(self.offset)
            return inp.read().decode("utf8", "replace")

    def sample(self, stage):
        if self.proc.poll() is not None:
            raise RuntimeError(f"Client exited during {stage}, code {self.proc.returncode}")
        data = measure(self.proc.pid)
        data.update(ms=self.elapsed(), stage=stage)
        self.samples.append(data)
        return data

    def phase(self, name, seconds):
        data = []
        visible_samples = []
        end = time.perf_counter() + seconds
        while True:
            data.append(self.sample(name))
            if name in {"reopen", "dm_voice"}:
                dims = client_window(self.proc.pid)
                if dims:
                    visible_samples.append((data[-1]["ms"], dims))
            delay = end - time.perf_counter()
            if delay <= 0:
                break
            time.sleep(min(0.05 if name == "burst" else 0.2, delay))
        result = dict(median=round(statistics.median(s["private"] for s in data), 2),
                      peak=max(s["private"] for s in data),
                      commit=round(statistics.median(s["commit"] for s in data), 2),
                      working=round(statistics.median(s["ws"] for s in data), 2),
                      peak_total=max(s["ws"] for s in data),
                      processes=max(s["n"] for s in data), window=client_window(self.proc.pid))
        if name in {"reopen", "dm_voice"}:
            result["observations"] = len(data)
            result["visible_observations"] = len(visible_samples)
            if visible_samples:
                result["first_visible"] = visible_samples[0]
                result["last_visible"] = visible_samples[-1]
        self.result["phases"][name] = result
        self.record([name, result])

    def run(self):
        env = {k:v for k,v in os.environ.items() if not k.startswith("YAPFAST_")}
        env.update(YAPFAST_DISCORD_TEST_SERVER=f"http://{HOST}:{PORT}",
                   YAPFAST_FRAMEWORK_ISOLATED_DISPLAY="1", YAPFAST_UI_TEST_CONTROL=str(self.commands),
                   YAPFAST_LOG="debug")
        if self.args.scenario == "login":
            env["YAPFAST_DISCORD_TEST_UNLINKED"] = "1"
        control("history", post=True)
        argv = [self.args.exe, "--data-dir", self.root]
        if self.args.scenario == "demo":
            argv.insert(1, "--preview")
        elif self.args.scenario != "login":
            argv.append("discord://-/channels/1400000000000000100/1400000000000000102")
        if self.args.window_size:
            env["YAPFAST_UI_TEST_SIZE"] = self.args.window_size
        if self.args.renderer:
            argv[1:1] = ["--renderer", self.args.renderer]
        self.started = time.perf_counter()
        launched = time.time()
        self.proc = start(argv, self.args.out / f"client-{self.number}.log", env)
        try:
            last_sample = -100
            placed.clear()
            while self.elapsed() < 30000:
                if self.elapsed() - last_sample >= 75:
                    last_sample = self.sample("start")["ms"]
                dimensions = client_window(self.proc.pid)
                if dimensions:
                    self.result["visible_ms"] = self.elapsed()
                    self.record(["first visible window", dimensions])
                    break
                time.sleep(.01)
            else:
                raise RuntimeError("No visible window in 30 s")
            self.phase("settle", self.args.settle)
            log = self.log_text()
            match = re.search(r"window_ms: Some\((\d+)\), ready_ms: Some\((\d+)\)", log)
            if match:
                self.result.update(window_model_ms=int(match[1]), account_ms=int(match[2]))
            self.result["requests"] = len(control("history"))
            if self.args.scenario in {"calls", "load"}:
                if "Lite fixture with virtual devices" not in log:
                    raise RuntimeError("A separate lite-fixture build is required for voice tests")
                self.act("general")
                self.phase("chat_load", 4)
                self.result["general_requests"] = len(control("history"))
                self.phase("chat", 8)
                self.post("gallery")
                self.post("busy-start")
                self.phase("traffic", 8)
                self.post("busy-stop")
                if self.args.scenario == "load":
                    if self.args.rooms:
                        # Exercise both channel caches past their limit. Opening
                        # a room loads its history and a new group of previews.
                        start_requests = len(control("history"))
                        for number in range(1, self.args.rooms + 1):
                            self.act(f"room-{number}")
                            self.phase(f"room_{number}", 1.5)
                        self.result["rooms"] = self.args.rooms
                        self.result["room_requests"] = len(control("history")) - start_requests
                        self.result["room_actions"] = sum(
                            'command="room-' in line and "Lite fixture action" in line
                            for line in self.log_text().splitlines())
                        self.act("general")
                        self.phase("back_to_chat", 5)
                    self.post("burst?count=1000")
                    self.phase("burst", 15)
                    self.result["burst"] = control("burst")
                    self.phase("recovery", 40)
                    log = self.log_text()
                    burst = self.result["burst"]
                    stream = re.search(r"Lite burst stream.*?received=(\d+).*?ordered=(true|false)", log)
                    burst["received"] = int(stream[1]) if stream else 0
                    burst["ordered"] = bool(stream and stream[2] == "true")
                    burst["tail_in_chat"] = "Lite burst tail present in timeline" in log
                self.act("close")
                self.phase("close", 3)
                self.phase("tray", 5)
                self.act("toast")
                self.phase("local_toast", 2)
                self.post("dm")
                self.phase("notification", 4)
                self.post("call")
                self.phase("ring", 4)
                self.act("answer")
                self.phase("answer", 5)
                self.post("bob-speak")
                self.phase("dm_voice_tray", 8)
                self.result["direct"] = voice_stats()
                self.result["direct_decoded"] = self.log_text().count("Lite test mixed voice frames") * 25
                self.act("open")
                self.phase("dm_voice", 6)
                self.act("leave")
                self.post("hang-up")
                self.phase("left", 3)
                self.act("voice")
                self.phase("join", 5)
                self.post("bob-speak")
                self.phase("guild_voice", 8)
                self.result["guild"] = voice_stats()
                self.result["guild_decoded"] = (self.log_text().count("Lite test mixed voice frames") * 25
                                                - self.result["direct_decoded"])
                self.act("close")
                self.phase("guild_voice_tray", 6)
                self.result["tray_call"] = voice_stats()
                if self.args.resume:
                    self.post("voice-drop")
                    self.phase("reconnect", 8)
                    self.result["reconnect"] = control("voice-drop")
                if self.args.soak:
                    before = self.log_text().count("Lite test mixed voice frames")
                    self.post("dm")
                    self.phase("soak", self.args.soak)
                    self.post("bob-speak")
                    self.phase("soak_end", 4)
                    self.result["soak_call"] = voice_stats()
                    self.result["soak_decoded"] = (
                        self.log_text().count("Lite test mixed voice frames") - before
                    ) * 25
                self.act("leave")
                self.phase("idle_tray", 6)
                self.act("open")
                self.phase("reopen", 5)
                self.result["changes"] = control("voice-changes")
                self.result["media"] = control("media-requests")
            else:
                self.phase("idle", self.args.idle)
                if self.args.scenario == "burst":
                    before = control("media-requests")
                    self.post("burst?count=1000")
                    self.phase("burst", 10)
                    self.result["burst"] = control("burst")
                    self.phase("recovery", 8)
                    after = control("media-requests")
                    self.result["new_previews"] = after["previews"] - before["previews"]
                if self.args.tray:
                    self.act("close")
                    self.phase("close", 2)
                    self.phase("tray", 6)
                    self.act("open")
                    self.phase("reopen", 3)
        finally:
            if self.proc.poll() is None:
                self.act("quit")
                try:
                    self.proc.wait(12)
                except subprocess.TimeoutExpired:
                    self.proc.terminate()
                    self.proc.wait(5)
                    self.result["forced_exit"] = True
            self.result["exit"] = self.proc.returncode
            log = self.log_text()
            self.result["toast_events"] = [line for line in log.splitlines() if "Lite test toast" in line]
            self.result["audio_events"] = [line for line in log.splitlines() if "Lite test audible" in line]
            chat = re.search(r"chat_ms=(\d+)", log)
            if chat:
                self.result["chat_model_ms"] = int(chat[1])
                self.result["chat_painted_ms"], self.result["launch_to_chat_ms"] = painted_chat(log, launched)
            self.result["peak"] = max((s["private"] for s in self.samples), default=None)
            self.result["peak_total"] = max((s["ws"] for s in self.samples), default=None)
            for name in ("process_peak_ws", "process_peak_commit", "n"):
                self.result[name] = max((s[name] for s in self.samples), default=None)
            for name, value in [("samples", self.samples), ("result", self.result)]:
                (self.args.out / f"{name}-{self.number}.json").write_text(
                    json.dumps(value, indent=2), encoding="utf-8")
        if self.result["exit"]:
            raise RuntimeError("Unclean shutdown")
        return self.result


def check_run(trial, scenario):
    """Separate a failure to exercise the scenario from its measured RAM."""
    checks = {
        "clean_exit": trial["exit"] == 0 and not trial.get("forced_exit"),
        "visible": trial.get("visible_ms") is not None,
        "measured": trial.get("peak", 0) > 0,
        "open_during_measurement": all(
            phase["window"] is not None for name, phase in trial["phases"].items()
            if name in {"settle", "idle", "burst", "recovery", "chat", "dm_voice", "guild_voice"}
        ),
    }
    if scenario in {"desktop", "burst", "calls", "load"}:
        checks["connected"] = trial.get("account_ms") is not None
        checks["chat"] = trial.get("chat_painted_ms") is not None
        checks["startup_clock"] = (trial.get("launch_to_chat_ms") or 0) >= (trial.get("chat_painted_ms") or 1) - 20
    if "tray" in trial["phases"]:
        checks["tray"] = trial["phases"]["tray"]["window"] is None
        checks["reopen"] = trial["phases"]["reopen"]["window"] is not None
        checks["reopen_observed"] = trial["phases"]["reopen"]["visible_observations"] >= 1
    if scenario == "burst":
        checks["burst"] = trial["burst"]["posted"] == 1000 and trial["burst"]["done"]
        checks["loaded_new_previews"] = trial["new_previews"] > 0
    if scenario in {"calls", "load"}:
        if scenario == "load":
            checks["burst"] = trial["burst"]["posted"] == 1000 and trial["burst"]["done"]
            checks["burst_in_order"] = trial["burst"]["received"] == 1000 and trial["burst"]["ordered"]
            checks["latest_post_visible"] = trial["burst"]["tail_in_chat"]
            if "rooms" in trial:
                checks["visited_rooms"] = (trial["room_actions"] >= trial["rooms"]
                                           and trial["room_requests"] >= trial["rooms"])
        direct = trial["direct"]
        guild = trial["guild"]
        later = trial.get("soak_call", trial["tray_call"])
        checks["incoming_decoded"] = trial["direct_decoded"] >= 25
        checks["channel_decoded"] = trial["guild_decoded"] >= 25
        checks["dm_tx"] = any(s["voiced"] and s["spoke"] for s in direct.values())
        checks["channel_tx"] = any(s["voiced"] and s["spoke"]
                                   for k, s in guild.items() if k not in direct)
        checks["tray_tx"] = any(later[k]["voiced"] > s["voiced"] for k, s in guild.items()
                                if k not in direct and k in later)
        checks["voice_valid"] = bool(later) and all(not s["undecryptable"] for s in later.values())
        checks["voice_output"] = bool(trial["audio_events"])
        checks["message_and_probe"] = sum("call=false" in line for line in trial["toast_events"]) >= 2
        checks["call_toast"] = any("call=true" in line for line in trial["toast_events"])
        checks["allowed_by_windows"] = bool(trial["toast_events"]) and all(
            "setting=Ok(NotificationSetting(0))" in line for line in trial["toast_events"])
        if "reconnect" in trial:
            checks["resumed"] = trial["reconnect"]["resumes"] >= 1
        if "soak_call" in trial:
            checks["long_call_rx"] = trial["soak_decoded"] >= 25
            checks["long_call_tx"] = any(later[k]["voiced"] > s["voiced"] + 50
                                         for k, s in trial["tray_call"].items() if k in later)
    return checks


def check_services(args):
    """Use fresh servers for separate calls. A move schedules a late update
    for the old call; its global fake voice state must not affect the next one.
    """
    if not re.fullmatch(r"yapfast_core-[0-9a-f]+\.exe", args.exe.name):
        raise ValueError("For services use the yapfast_core-*.exe printed by build-lite.cmd check")
    env = {k:v for k,v in os.environ.items() if not k.startswith("YAPFAST_")}
    env["YAPFAST_DISCORD_TEST_SERVER"] = f"http://{HOST}:{PORT}"
    env["YAPFAST_FRAMEWORK_ISOLATED_DISPLAY"] = "1"
    # The thread test briefly starts a playback session for a fixture file.
    # Only the desktop binary has the worker entry point.
    env["YAPFAST_STREAM_WORKER"] = str((ROOT / "YapfastLite.exe").resolve(strict=True))
    args.size = "small"
    opts = dict(env=env, cwd=ROOT / "crates" / "yapfast-core", stdin=subprocess.DEVNULL,
                timeout=210, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    listing = subprocess.run([args.exe, "--ignored", "--list", "--format", "terse",
                              "discord_voice::tests::"], stdout=subprocess.PIPE, **opts)
    voice = [line.removesuffix(": test") for line in listing.stdout.decode("utf8").splitlines()
             if line.startswith("discord_voice::tests::") and line.endswith(": test")]
    if not voice:
        raise RuntimeError("No voice tests found")
    groups = [["discord_text::tests::", "application::tests::pickers::"]]
    groups.extend([["--exact", test] for test in voice])
    for group in groups:
        with fixture(args):
            # Core tests compile with cfg(test), so their input and output are
            # silent unless YAPFAST_TEST_AUDIO is explicitly set. No device tests.
            subprocess.run([args.exe, "--ignored", "--test-threads=1", *group], **opts)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--bun", default="bun")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--size", default="normal", choices=["small", "normal", "large"])
    parser.add_argument("--scenario", choices=["login","demo","desktop","burst","calls","load","services"], default="desktop")
    parser.add_argument("--renderer", choices=["gpu","software"])
    parser.add_argument("--suppressor", choices=["rnnoise","deepfilternet","off"])
    parser.add_argument("--window-size")
    parser.add_argument("--fresh", action="store_true")
    parser.add_argument("--tray", action="store_true")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--idle", type=float, default=5)
    parser.add_argument("--settle", type=float, default=5)
    parser.add_argument("--soak", type=float, default=0)
    parser.add_argument("--rooms", type=int, default=0, help="Switch channels before the load burst")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.rooms and (args.scenario != "load" or args.repeat != 1 or
                       not 1 <= args.rooms <= {"small": 0, "normal": 15, "large": 60}[args.size]):
        parser.error("--rooms requires one load run, normal (1..15) or large (1..60)")
    if args.settle < 0 or args.idle < 0 or args.soak < 0 or args.repeat < 1:
        parser.error("Use nonnegative durations and at least one trial")
    args.exe = args.exe.resolve(strict=True)
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=False)
    if Path(args.bun).is_file():
        args.bun = str(Path(args.bun).resolve(strict=True))
    if args.scenario == "services":
        return check_services(args)
    result = {"sha256": hashlib.sha256(args.exe.read_bytes()).hexdigest(),
              "scenario": args.scenario, "suppressor": args.suppressor, "runs": [],
              "size": args.size, "soak": args.soak, "resume": args.resume,
              "window_size": args.window_size, "fresh": args.fresh, "rooms": args.rooms}
    with disposable_toasts(args.out), fixture(args) as options:
        result["options"] = options
        for n in range(1, args.repeat + 1):
            trial = Trial(args, n).run()
            trial["checks"] = check_run(trial, args.scenario)
            result["runs"].append(trial)
            print("Checks", trial["checks"], flush=True)
            (args.out / "report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
            time.sleep(0.4)
    failed = {k for t in result["runs"] for k,v in t["checks"].items() if not v}
    if failed:
        raise SystemExit("Unverified: " + ", ".join(sorted(failed)))


if __name__ == "__main__":
    main()
