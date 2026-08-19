## 2026-08-19 — Fix crash in pretty_dump() on null fields in minidump JSON

`RyzomInstaller.pretty_dump()` (called from `call_Play()` when the ryzom
client process exits with a non-zero return code) parses the JSON produced
by `minidump-stackwalk --json` and pulled several top-level fields via
`dump.get("crash_info", {})`, `dump.get("system_info", {})`,
`dump.get("lsb_release", {})`, `dump.get("threads", [])`, and per-thread
`thread.get("frames", [])`.

`dict.get(key, default)` only returns `default` when the key is absent —
not when the key is present with a JSON `null` value. `minidump-stackwalk`
can legitimately emit `null` for these fields (e.g. on an incomplete or
non-crash dump), which made `pretty_dump()` crash immediately after with
`AttributeError: 'NoneType' object has no attribute 'get'` on the very next
line (`crash_info.get("crashing_thread", 0)`). This matched a user-reported
crash log that showed exactly that error message right after a client
launch, with no traceback — the missing-traceback part was a separate bug,
already fixed in the shared kyss3 library (`call()`/`eval()` now log
`traceback.format_exc()`).

Switched all five `.get(key, default)` calls to `.get(key) or default`,
which falls back correctly whether the key is missing or explicitly `null`.
