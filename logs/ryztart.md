## 2026-11-12 — Keep the old launcher environment out of the Linux installer

Launching the new installer from the News module passed it the old launcher's environment. Besides `LD_LIBRARY_PATH`, `APPIMAGE` and `APPDIR`, the bundled python's launcher sets variables pointing into `<install>/python` (e.g. the certificates file), and the installer replaces that folder: `curl` then failed with `error adding trust anchors from file: .../python/opt/_internal/certs.pem` and the pre-warm of the app files and of kyss failed. `_installerEnv()` now drops every variable whose value points into `APPDIR` (and filters those entries out of path lists such as `PATH`). The update page text now says an update is required and that Ryztart may have to be started manually after the installation (en, fr, de, es, ru). Version 2.986.

## 2026-11-12 — Fix the Linux installer launch from the News module

On Linux, `call_Install` looked for `package.bin` at the root of the extracted archive, but `ryztart_installer_64.tgz` holds it inside a folder (`ryztart_installer/package.bin`), so the button raised `FileNotFoundError`. The code now searches the extracted folder for `package.bin` (`os.walk`), runs it from its own folder, and raises a clear error if it is missing. Version 2.985.

## 2026-11-11 — Offer the Ryztart 3.0 installer to players on stable

On startup, the News module (`ryzom_news`) downloads the installer matching the OS
(`ryztart_installer_64.exe`, `ryztart_installer_64.tgz` or `ryztart_installer_osx.pkg`
from `download.ryzom.com/new_ryztart/`) into a temp folder and checks its sha256.
Once it is ready, a full-screen black page shows "Ryztart needs an update" (en, fr,
de, es, ru) with an install button. A failed download or a bad hash shows nothing and
Ryztart keeps running. The button replaces the Ryztart process by the installer:
`os.startfile` then `os._exit` on Windows (the NSIS stub only does `Exec`, it does not
wait), `os.execve` of `package.bin` on Linux with `LD_LIBRARY_PATH`/`APPIMAGE`/`APPDIR`
removed from the environment, `os.execvp("open", ...)` on macOS. Version bumped to 2.984
so that `updateApp` delivers the new module.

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

## 2026-08-19 — Fix files closed before requests.post in call_sendReport()

`call_sendReport()` opened `crash.log` and `client.log` in their own nested
`with` blocks inside the outer `with open(self.dmp_file, ...)` block. Each
nested `with` closed its file as soon as its own indented block ended —
before `requests.post()` was reached — while only the dump file's handle
(opened in the outermost `with`) remained open. Whenever a crash report
included `crash.log` or `client.log`, `requests` tried to read an
already-closed file when building the multipart body, raising
`ValueError: read of closed file` inside `requests.models._encode_files`.
This crashed the request, so no report was ever sent when either log file
was present.

Rewrote the file handling with `contextlib.ExitStack` so the dump file and
any present log files are all kept open for the duration of the `with`
block, closing together only after `requests.post()` returns.

## 2026-08-19 — Fix symbol file name mismatch breaking crash backtraces

`call_Play()` (Windows crash path) copies the shipped `ryzom_client.sym`
into a breakpad-style symbol cache directory before invoking
`minidump-stackwalk`: `symbols/<client_name>.pdb/<sym_id>/`, e.g.
`symbols/ryzom_client_r.pdb/<sym_id>/`. The destination *file* name was
hardcoded to `ryzom_client.sym`, but `minidump-stackwalk`'s symbol supplier
looks up the file by the crashing module's own stem — `ryzom_client_r.sym`
on Windows, since `getClientName()` returns `ryzom_client_r.exe` there. The
mismatched destination filename meant symbol lookup silently failed for
every automatically-generated crash report, leaving backtraces as raw
`module + offset` entries with no function/file/line — confirmed against a
user-reproduced case with a manually verified, correctly-matching `.sym`
file and debug id placed under the exact name `minidump-stackwalk` expects.

Derived the destination filename from `client_name` (`.exe` → `.sym`)
instead of hardcoding it, so it now matches what the crashing module's
stackwalker actually looks for.

## 2026-08-19 — Close the crash report popup after sending the report

`call_sendReport()` had a dead, misspelled `#self.ClosePopup()` line at the
end (no such method exists — the module defines `call_ClosePopup()`). As a
result, the crash report popup never closed after the report was sent,
whether triggered by the ❌ button or the "send report" button — both call
the same `call_sendReport()` handler. Fixed the call to
`self.call_ClosePopup()` and uncommented it, so the popup now closes once
the report has been posted, for either button.
