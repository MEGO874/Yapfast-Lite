//! Windows memory budget for disposable UI caches. A call, its audio queues,
//! the gateway and visible messages are independent of this budget.

/// The test harness uses the bundled local server and its invented accounts.
#[cfg(feature = "lite-fixture")]
pub fn fixture() -> bool {
    yapfast_discord::client::test_server() == Some("http://127.0.0.1:18400")
        && std::env::var("YAPFAST_FRAMEWORK_ISOLATED_DISPLAY").as_deref() == Ok("1")
}

/// Verify the local server's numbered test posts without writing any
/// message text to disk. Each test launches a fresh client.
#[cfg(feature = "lite-fixture")]
pub(crate) fn check_burst(body: &str) {
    use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering::Relaxed};
    static COUNT: AtomicUsize = AtomicUsize::new(0);
    static ORDERED: AtomicBool = AtomicBool::new(true);
    let Some(index) = body
        .strip_prefix("Burst ")
        .and_then(|s| s.split([':', ' ']).next())
        .and_then(|s| s.parse::<usize>().ok())
    else {
        return;
    };
    let expected = COUNT.fetch_add(1, Relaxed);
    if expected != index {
        ORDERED.store(false, Relaxed);
    }
    if index == 999 {
        tracing::info!(
            received = expected + 1,
            ordered = ORDERED.load(Relaxed),
            "Lite burst stream"
        );
    }
}

/// Current resident bytes private to this process, as in Task Manager.
/// Older Windows releases may not fill the extended counters.
#[cfg(windows)]
pub fn private_bytes_in_ram() -> Option<usize> {
    use windows::Win32::System::{
        ProcessStatus::{K32GetProcessMemoryInfo, PROCESS_MEMORY_COUNTERS_EX2},
        Threading::GetCurrentProcess,
    };
    let size = size_of::<PROCESS_MEMORY_COUNTERS_EX2>() as u32;
    let mut info = PROCESS_MEMORY_COUNTERS_EX2 {
        cb: size,
        ..Default::default()
    };
    // SAFETY: the current-process pseudo-handle never needs closing. EX2
    // has the counters prefix required by this API and the full stated size.
    let ok = unsafe {
        K32GetProcessMemoryInfo(GetCurrentProcess(), (&raw mut info).cast(), size).as_bool()
    };
    (ok && info.PrivateWorkingSetSize != 0).then_some(info.PrivateWorkingSetSize)
}

#[cfg(any(windows, test))]
fn tight_after(tight: bool, bytes: usize) -> bool {
    // Leave space for a call or a resize. Avoid cycling between full and
    // empty caches when a single eviction brings us back below the threshold.
    bytes >= 80 * 1024 * 1024 || (tight && bytes > 66 * 1024 * 1024)
}

/// Sample at most once every two seconds, only on cache activity.
#[cfg(all(windows, not(test)))]
pub fn is_tight() -> bool {
    use std::{
        sync::Mutex,
        time::{Duration, Instant},
    };
    static LAST: Mutex<(Option<Instant>, bool)> = Mutex::new((None, false));
    let mut last = LAST.lock().unwrap_or_else(|p| p.into_inner());
    if last
        .0
        .is_none_or(|when| when.elapsed() >= Duration::from_secs(2))
    {
        if let Some(bytes) = private_bytes_in_ram() {
            last.1 = tight_after(last.1, bytes);
        }
        last.0 = Some(Instant::now());
    }
    last.1
}

/// Elsewhere the static bounds still apply.
#[cfg(any(not(windows), test))]
pub fn is_tight() -> bool {
    false
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn cache_pressure_has_hysteresis() {
        let mib = 1024 * 1024;
        assert!(!tight_after(false, 80 * mib - 1));
        assert!(tight_after(false, 80 * mib));
        assert!(tight_after(true, 70 * mib));
        assert!(!tight_after(true, 66 * mib));
        assert!(!tight_after(false, 70 * mib));
    }
}
