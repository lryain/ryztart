# Ryztart

## 2026-11-11 — Move Ryztart updates to git.ryzom.com (Forgejo)

`setup.cfg` now points `setup_cfg` and `download_zip` straight at the Forgejo
repository (`raw/branch/main/setup.cfg` and `archive/main.zip`) instead of going
through the `kyss.ryzom.com/ryztart/...` redirects to GitLab, and `url` points at the
Forgejo repository. Version bumped to 3.64: `kysstarter.py` only follows a new
`setup_cfg` when the remote version is higher, then writes that remote `setup.cfg`
locally, so players still reading the old GitLab `3.0` branch get the new URLs on their
next start. `kyss_wheel` is unchanged (`kyss` stays on GitLab for now). The Forgejo `main`
must hold this commit and answer on those URLs before it is pushed to GitLab `3.0`.

## 2026-08-26 — Guard against two concurrent Forgery installs racing each other

`setup()` starts a fresh `_checkUpdate()` thread (which can call `_install()`) every
time the Forgery page is shown -- reopening it while an install from a previous visit
was still running let a second, fully concurrent `pip install --force-reinstall`
start, both processes racing to uninstall/reinstall the same dependencies (numpy,
panda3d, ...) and corrupting each other's `.dist-info` writes (observed: `OSError:
[Errno 2] ... numpy-2.5.2.dist-info/INSTALLER*.tmp`). Added a `threading.Lock`
(non-blocking `acquire()`, not a plain bool flag -- a bool's check-then-set isn't
atomic, so two threads could both pass the check before either sets it) around
`_install()`; `call_Install()`/`_checkUpdate()` both no-op if it's already held.

## 2026-08-26 — Show app name/subtitle on Forgery tiles; force-reinstall on update

`ryzom_forgery_launcher/main.html`'s app tiles now show `{{name}}` (large) with
`{{subtitle}}` underneath (smaller) instead of a single label -- `object_editor.py`'s
`APP_INFO` on the ryzom-core side now sets `name="Patina"`/`subtitle="Object Editor"`
to make use of it. Also switched the install/update `pip install` command to add
`--force-reinstall`: the Forgery wheel's own filename never changes between publishes
(see ryzom-core's log for why), so plain `--upgrade` let pip conclude nothing changed
and skip reinstalling even when a real update (e.g. a newly-added `pynel` dependency)
was actually available.

## 2026-08-26 — Fix `dev.sh`'s unquoted `kyss[DIST]` extras spec

`pip install -e ../kyss[DIST]` (unquoted) silently installed only `kyss`'s base
dependencies, never the `DIST` extra (`pywebview`, `qtpy`, `pyqtwebengine`) --
confirmed by testing the quoted form (`pip install -e '../kyss[DIST]'`), which
installed the extra correctly. Quoted it in `dev.sh`.

## 2026-08-26 — Add Forgery launcher module to the Kyss menu

New `app/modules/ryzom_forgery_launcher/` (`__init__.py`/`launcher.py`/`main.html`),
wired into `app/data/modules.ini`'s `[main:forgery]` section (the `[menu]` entry
itself was already in place). Not-installed state: description + an Install button
that runs `sys.executable -m pip install --upgrade --force-reinstall <wheel URL>` in a
background thread (`newThread()`/`newCall()` turned out to be broken in the currently
installed kyss -- `self.module["app"]` should be `self.modules` -- so used a raw
`threading.Thread` instead, same pattern `ryzom_installer`'s `checkShardStatus` already
uses). Installed state: `ryzom_forgery.list_apps()`, one tile per app, `LaunchApp`
spawns a detached `subprocess.Popen` (never in-process -- a Forgery app's own
Panda3D/ImGui main loop would block ryztart's own pywebview window). A background
version check (`_checkUpdate`, comparing installed vs. `pyproject.toml`'s version
fetched from GitLab) auto-reinstalls on a mismatch, started *before* `list_apps()` so
a crash there (a broken installed version) doesn't also prevent the very thread that
could fix it; `list_apps()` itself is wrapped in `try/except` for the same reason, with
a dedicated "broken, attempting repair" state. After a (re)install, `sys.modules`
entries for `ryzom_forgery`/`pynel` are explicitly purged before re-importing --
otherwise this long-lived process would keep serving the pre-update code from Python's
own import cache regardless of what was just written to disk.

## 2026-08-24 — Fix login/logout not refreshing the header, and drop dead pywebview 6 KeyError handling

The auth popup's `onLoadedAuthWindow` never called `self.setup()` after a successful login (`oauth/success` branch), unlike the `oauth/bypass` branch right above it -- so a fresh login never refreshed `self.userInfos`/the header until something else forced a reload. Added the missing `self.setup()` call. Logout (`call_LogOut`/`onLoadedLogoutWindow`) had the mirror bug: it never cleared `me/uid`/`me/token` from config nor reset `self.userInfos`, so the header kept showing the logged-in state after logout. Added the config clear, a new `RyzomConfigIni.resetUserinfos()` helper, and a call to `self.setup()` there too.

Removed the two `except KeyError:` blocks wrapping `get_current_url()` in `onLoadedAuthWindow` -- pywebview 6's Qt/GTK backends return `None` on a destroyed window instead of raising `KeyError` like older versions did, so the existing `if not url: return` check right after already covers it; the `except KeyError` was dead code, and in one case (the `success` branch) it wrapped a second, redundant `get_current_url()` call that could never have raised `KeyError` in the first place (it would have raised `AttributeError` on a `None` result instead).

Instrumented `call_LogIn`/`onLoadedAuthWindow` with `(IA_AGENT_DEBUG) (AuthWindow) (installer.py:<line>)`-tagged debug prints (written straight to `sys.stdout`, bypassing kyss's `rich.print`-as-`builtins.print` override, which both truncates long lines and swallows anything in the message that looks like `[...]` markup) -- used to trace the actual root cause of a separate, deeper bug: see the `kyss` repo's log for the real fix (`kyss4/kyss/app.py`, a `QWebEngineProfile` SQLite lock plus `os._exit()` skipping the cookie flush on close), which is what made the GDPR/cookie-consent banner and the OAuth session cookie never survive an app restart despite looking fine mid-session.



Follow-up to the previous entry: moved the client.log summary-line parsing out of `call_sendReport()` and into `pretty_dump()` instead, so it's baked into `self.md_crash_dump`/`self.html_crash_dump` once at crash time (parsing `client.log`'s `"initLog : <key>: <value>"` lines) rather than only for the silent-close path -- both the silent-close and explicit-message cases now get this summary for free, without duplicating the extraction logic. Also replaced the crash JSON's own `system_info` fields (`os`/`os_ver`/`cpu_arch`/`cpu_count`) in the report with this client.log-sourced summary, and removed the now-unused `system_info` variable.

Also fixed `call_sendReport()` never actually closing the popup after sending (`self.ClosePopup()` was commented out, replaced by a stray `print(response.text)`) -- now calls `self.call_ClosePopup()`.

## 2026-08-20 — Move the "silent close vs. explicit message" crash report distinction from the backend into ryztart

`call_sendReport()` used to send the full `client.log` unconditionally regardless of whether the player wrote a message before closing the crash popup, relying on the backend to tell the two cases apart server-side. Privacy concern: closing the popup with the ❌ (no explicit message, no consent beyond the crash itself) still shipped the player's entire `client.log`, which can carry more than the crash itself. Ryztart now makes the distinction itself: if `message` is empty (silent close), only fold `client.log`'s lines 2-5 (RYZOM VERSION/Memory/OS/Processor summary) into the report text instead of attaching the full file; a written message (explicit send) still attaches the full `client.log` as before.

## 2026-08-20 — Fix "read of closed file" crash when sending a crash report

`call_sendReport()` crashed with `ValueError: read of closed file` in `requests`' `_encode_files`. Root cause: `crash.log`/`client.log` were each opened in their own single-line `with` block (`files["crashlog"] = ("crash.log", f_crash)`), so each file was already closed by the time the request was actually sent further down -- only its dict entry (a reference to the now-closed file object) survived. Fixed by reading each file's content into memory (`f_crash.read()`) while still inside its own `with` block, for all three files (`minidump.dmp` included, for consistency) -- `requests` accepts raw bytes for a `files` entry just as well as an open file object, so nothing needs to stay open past its own `with`.

## 2026-08-20 — Fix wrong .sym filename in copied Breakpad symbols on Windows

`call_Play()`'s crash-handling path copied the client's symbol file to a hardcoded `ryzom_client.sym` regardless of platform, instead of matching the actual client binary's name (`ryzom_client_r.exe` on Windows, per `getClientName()`) -- `minidump-stackwalk` expects the `.sym` filename inside the symbol store to match the module name. Now derived from `client_name` (`ryzom_client_r.sym` on Windows, unchanged `ryzom_client.sym` on Linux/macOS where the name already matched). The source file itself is unaffected -- it's always shipped as `ryzom_client.sym` regardless of platform.

## 2026-08-20 — Fix crash on Windows when sending a crash report

`call_sendReport()` crashed with `TypeError: argument of type 'Element' is not iterable` on the `"value" in user_report` check. Same known bug class as `config.py`'s `call_ValidateEditProfile`/`call_ValidateEditShortcut` fixes: `self.getE(name)` without a `value` argument returns pywebview's raw DOM `Element` object, not a dict -- probing it with `in`/`[]` only works by accident on some backends. Fixed by passing `"value"` as `getE`'s second argument (the established convention used everywhere else in the codebase), which returns the input's value directly.

## 2026-08-20 — Fix crash on Windows when rendering a crash dump missing lsb_release/crash_info/threads

A Windows player hit `AttributeError: 'NoneType' object has no attribute 'get'` in `pretty_dump()` while rendering a crash report. Root cause: `dump.get("lsb_release", {})` only falls back to `{}` when the key is *absent* -- when `minidump-stackwalk --json`'s output has the key present but explicitly `null` (expected on Windows, which has no Linux distro info to report), `.get()` returns `None` as-is, and the later `lsb.get('description', '')` call crashes. Same latent bug in `crash_info`/`threads`/`system_info`, fixed defensively with `dump.get(key) or default` instead.

## 2026-08-20 — Fix taskbar icon for both the Ryzom client and the launcher itself under Wayfire+paynels

The `fix/linux-client-icon` merge (see entry below) installed a `.desktop` entry for the client, but the user reported the taskbar (Wayfire compositor, `paynels` panel plugin) still showed a generic/archive-looking icon instead. Root cause, found by inspecting `paynels`' own source (`src/shared/gtk_helpers.py::icon_exist()`): it resolves a window's icon by searching the GTK icon theme for a file literally named after the window's `app_id`/`WM_CLASS` (`"nel"` for the client, confirmed via `xprop`) -- it never reads a `.desktop` file's `StartupWMClass` field at all. Without an exact icon-theme name match it falls back to fuzzy matching (`rapidfuzz`, score cutoff 75), which produces false positives for a query as short as `"nel"`.

Fixed `installClientDesktopEntry` (`app/modules/ryzom_installer/installer.py`) to also install the client icon under `~/.local/share/icons/hicolor/256x256/apps/nel.png` (in addition to `ryzom_client.png`, kept for the `.desktop`'s `Icon=`), and lowercased `StartupWMClass` to `nel` to match the client's real `WM_CLASS` (confirmed to have no effect on this specific bug, since paynels ignores that field -- kept anyway since other WM/DE taskbars do use freedesktop-standard `StartupWMClass` matching). Factored the icon-copy-with-mtime-check logic into a shared `installThemedIcon()` helper.

The launcher (`ryztart` itself) had a second, compounding issue: its window title and `WM_CLASS` both read `"ryztart.py"` (the raw script name) instead of `"Ryztart"`. `kyss4`'s `App.start()` already tried to fix this via `QGuiApplication.setDesktopFileName()`, but that only affects the native Wayland `app_id` -- under XCB (X11/XWayland, Qt's default), the classic `WM_CLASS` hint comes from `QCoreApplication::applicationName()` instead, never set anywhere in `kyss4`, so Qt fell back to `argv[0]`'s basename. Fixed in `kyss4` (`kyss/app.py`): added `QGuiApplication.setApplicationName()` alongside the existing `setDesktopFileName()` call, and reused that capitalized name for the window title passed to `webview.create_window()` (Linux-only, `setup.cfg`'s `[metadata] name` left untouched since it may be used elsewhere as an identifier). Added `installLauncherIcon()` (`installer.py`, called once per session from `setup()`) to install `app/data/icon.png` (the same icon already used for the login window) under the theme name `ryztart.png`.

All confirmed working end-to-end by the user on their real Wayfire+paynels setup.

## 2026-08-20 — Merge remote-tracking branch 'origin/fix/linux-client-icon' into 3.0

A first `stable` → `3.0` merge (commit `02837fb`) had been silently lost: the `3.0` branch was reset to `6927c0d` right after (visible in the reflog as `3.0@{12}: merge stable` immediately followed by `3.0@{11}: branch: Reset to 6927c0d`), leaving 18 commits present on `stable` but missing from `3.0` (crash reporting system, kyss menu moved to its own module with styling, i18n translation updates, a direct-shortcut crash fix, a `client_config`/`getE()` convention fix).

Re-ran the merge from the current `3.0` tip. One real conflict, in `setup.cfg`: kept `3.0`'s `version = 3.1` and `kyss.ryzom.com` endpoints over `stable`'s older `version = 2.97` and GitLab API endpoints. The merge also dragged back in files `3.0` had deliberately removed earlier in its own history (long before the divergence) but that `stable` still carried: `files.info`, `files.rm`, `files.sha1`, `config.sh`, `setup.py`, `app/data/app.ini`, `app/ryztart.py` — notably `app/data/app.ini` still pinned `psutil = 5.9.0`, contradicting the `psutil >= 7.2.2` floor bump from 2026-08-19. All seven removed again post-merge.

Separately, `origin/fix/linux-client-icon` (commit `943ed5e`, "Fix python icon in task bar for the client on Linux") turned out to branch off `stable`'s tip but was never actually merged into `stable` itself, so it was still missing after the `stable` merge. Merged it in as a second, conflict-free merge commit: installs a `ryzom_client.desktop` entry (`StartupWMClass=NeL`) plus the client's icon under `XDG_DATA_HOME` on Linux, so the task bar stops showing the Python interpreter's icon for the running client.

## 2026-08-19 — Bump pinned psutil floor, python-build-standalone had no wheel for 5.9.0

A player on macOS 10.13 hit a Xcode Command Line Tools install prompt (for `clang`) mid-install, then `ERROR: Failed to build installable wheels for some pyproject.toml based projects (psutil)`. Root cause: `kyss`'s `updater.py` (see `kyss4`'s changelog for the underlying bug fix) installed every `[options.extras_require] DIST` package pinned to the *exact* floor version declared in `setup.cfg` (`psutil >= 5.9.0` in practice always installed exactly `5.9.0`, never anything newer) -- and psutil 5.9.0 (March 2022) has no prebuilt wheel for Python 3.12, forcing a from-source build that needs a C compiler the player doesn't have installed.

Bumped the floor to `psutil >= 7.2.2` (confirmed on PyPI: ships a `cp36-abi3` wheel for `macosx_10_9_x86_64` -- covers Python 3.12 without compiling, and matches this project's macOS 10.9 deployment-target floor -- plus `manylinux2010`/`win_amd64` wheels for Linux/Windows). The other `DIST` packages (`python-dateutil`, `xmltodict`, `humanize`, `requests`, `screeninfo`, `platformdirs`, `pathvalidate`) are all pure-Python (`py3-none-any` wheels), so unaffected by this class of bug -- checked their exact pinned versions' PyPI metadata to confirm none of them lack a compatible wheel either.

## 2026-08-18 — Don't gate the footer/header render behind the login popup

The footer (and header) only appeared once the login popup was closed, on every launch -- not just first ones. Root cause, found by the user: `RyzomInstaller.setup()` called `call_LogIn()` (opens the OAuth login window) then `return`ed immediately whenever the user wasn't yet logged in, skipping the header/footer-building code entirely (further down the same function). The footer only ever got built because `onCloseAuthWindow` happened to call `self.setup()` again once the login window closed -- this time past the (now already-flipped) `first_login` guard.

Removed that early `return`, so `setup()` now always builds the header (in its "not logged in" state when applicable) and footer immediately, whether or not the login window is open. `onCloseAuthWindow`/`onLoadedLogoutWindow` no longer need their own redundant `self.setup()` call as a result -- `onLoadedAuthWindow`'s own success path already re-renders with the fresh login state once auth actually completes.

Also removed a macOS-only `xcode-select -p` + synchronous HTTP telemetry call that ran unconditionally on *every* `setup()` call -- likely the source of the separate "takes a moment to show up" complaint on later launches (`setup()` blocking on a network round-trip every time).

## 2026-08-18 — Fix shortcut disable-state read to match kyss's updated getE() convention

`ryzom_config_ini/config.py`'s `call_SelectRyzomPath`/shortcut-toggle handler read `self.getE(id)["src"]` — indexing the raw DOM element pywebview's bridge returns, which stopped working once `kyss`'s `getE()` was fixed to match pywebview's current `Element` API (see `kyss4`'s changelog). Switched to `self.getE(id, "src")`, the same two-argument convention already used everywhere else in this file for reading DOM properties/attributes.

## 2026-08-18 — Replace installer.jpg with installer.png

`kyss`'s Tk progress window no longer uses Pillow's `ImageTk` (see `kyss4`'s changelog for why — it's incompatible with the older, low-macOS-deployment-target `python-build-standalone` releases this project pins for 10.11.6 support) and now loads its background image with plain `tkinter.PhotoImage`, which doesn't support JPEG. `app/data/installer.jpg` was converted to `app/data/installer.png` accordingly.

## 2026-08-18 — macOS: minimal signed bootstrap + external install directory

Redesigned the macOS packaging so `Ryztart.app` no longer breaks its notarization seal on self-update, and no longer needs a new signed `.pkg` for routine updates (including a future Python version bump).

### Why

The previous `Ryztart.app` bundled a full Python interpreter, pyobjc bindings, and the `kyss`/app payload directly inside `Contents/`. Since the app is notarized, macOS re-validates the bundle's `CodeResources` seal on every launch — any file the self-updater wrote inside the bundle (the `app/` payload, the `kyss` package via `pip install --upgrade`) made the app "damaged" on the next launch. A resign-after-update workaround was ruled out (`codesign` isn't guaranteed available on end-user machines). Separately, the currently-shipped `.app` is x86_64-only; Apple is phasing out Rosetta starting with macOS 27 (~September 2026), so an update mechanism alone can't fix already-installed users if the OS drops Rosetta before they receive a native build.

### What changed

`Ryztart.app` is now a minimal, generic bootstrap: `Info.plist`, an icon, and a POSIX shell script as the sole executable (`kyss4/kyss/dev/macos/starter`, a template substituted by `kyss4/kyss/dev/macos/build.sh` for any kyss-based app, not just Ryztart). This bundle is expected to basically never change after packaging. On launch it:

1. Detects the CPU architecture (`arm64`/`x86_64`) — the bundle itself no longer contains any architecture-specific compiled binary, so a single build works on both, sidestepping the Rosetta problem entirely.
2. Compares a remote Python-base version marker (`kyss.ryzom.com/ryztart/base/VERSION`) against a local one, rather than hardcoding a version in the frozen script — this is what lets a future Python bump reach existing installs without ever shipping a new `.pkg`.
3. Downloads a bare Python runtime (interpreter + pip only, from `python-build-standalone`, one archive per architecture) into `~/Library/Application Support/Ryztart/` when missing or outdated, extracting with `--strip-components=1` to flatten the upstream archive's `python/` wrapper directory — the archives are hosted unmodified, no repackaging step needed.
4. Installs the minimal dependencies (`urllib3`, `certifi`, `packaging`) `kysstarter.py` needs before it can even check which `kyss` version to install.
5. Seeds `setup.cfg` (forced to `version = 0.0` so the very first run always triggers a real `app/` download) and `installer.jpg` (used by the Tk progress window before `app/` has finished downloading) on first run only.
6. Re-downloads `kysstarter.py` (renamed `ryztart.py`) from kyss's GitLab repo on every launch — always current without ever rebuilding the bootstrap.
7. `exec`s into the external `python3`, handing off to the existing, unmodified `kysstarter.py`/`updater.py`/`kyss.py` machinery, which keeps handling `kyss` package and `app/` payload updates in place from then on — now in a non-signed directory, so it can never break a code-signing seal again.

All downloads go through our own `curl` calls rather than a browser, so the downloaded files never get a `com.apple.quarantine` attribute and never trigger a fresh Gatekeeper check.

### Bugs found and fixed along the way

- `cliBuild` (`kyss/cli.py`) downloaded an obsolete separate `kyss-dev` GitLab project instead of using the `dev/` folder already bundled inside the `kyss` package itself; also used `xterm` to launch build scripts, which doesn't exist on macOS by default. Both fixed; a `macos` build option was also missing entirely.
- The `.pkg`'s `postinstall` script ran `unzip` without `-o`, so reinstalling silently failed to overwrite the previous `~/Applications/Ryztart.app` (no TTY to answer the overwrite prompt).
- `createStarterScript` had been deprecated (stubbed out) in `cli.py` without updating its only caller, which would silently fail to create the app's starter script on a fresh `kyss run`.
- The GitLab raw-file proxy (`kyss.ryzom.com/file/vREF/PATH`) 404s on paths containing a literal `/`; GitLab's API expects `%2F`. Only worked before for root-level files like `setup.cfg`.
- `KYSS_REF` (used to fetch `kysstarter.py` at the right kyss version) was initially derived from the app's own `setup.cfg` version instead of kyss's — two independent version numbers that happened to look similar. Now derived from `kyss_wheel`'s embedded version in the app's `setup.cfg`.
- `env` → `.env` (virtualenv directory) and a `Path(...).parent()` crash (calling a property as a method) fixed in both `kyss3` and `kyss4`.
- Two Ryzom-branded assets (`appIcon.icns`, `installer.jpg`) had ended up committed inside the generic `kyss` framework repo instead of the `ryztart` app repo; moved back.

### New tooling

`kyss4/kyss/dev/macos/update-python-base.sh <python-version> [product-name]` fetches the two macOS `python-build-standalone` release assets (arm64 + x86_64) for a given Python version straight from GitHub and lays them out ready to upload as-is to `kyss.ryzom.com` — no processing needed since the bootstrap itself handles flattening the archives.

### Verified

Full flow tested end-to-end from a clean state (`rm -rf ~/Library/Application Support/Ryztart`): Python base download, dependency bootstrap, `setup.cfg`/`installer.jpg` seeding, `kyss` install via pip, `app/` payload download, app launch — all working.

### Still open

- Real signing + notarization test (validated so far only via direct Terminal launch, not a Gatekeeper-checked Finder double-click).
- Making the `kyss.ryzom.com` Python-base hosting permanent (`DocumentRoot` pointed at `/home/nevrax/www/kyss`).
- Pushing the `kyss4` (`ryzom/kyss`, branch `4.0`) fixes to `origin` — the bootstrap fetches `kysstarter.py` straight from GitLab in production.
- Publishing the new `.pkg` to players before macOS 27 ships (~September 14, 2026).
- Verifying whether Windows/Linux need the same external-bootstrap treatment, or whether their current in-place update already works.

## 2026-08-31 — Pass ryztart's own DPI scale to launched Forgery apps

A user at 125% OS display scaling reported Forgery's UI font rendering far too
large. Panda3D (Forgery's own windowing) has zero DPI-awareness on Linux (confirmed
by reading its X11 backend source directly), unlike `pywebview` (what ryztart/kyss
is built on), whose `webview.screens[i].scale` already abstracts Qt/GTK/Cocoa DPI
detection across X11/Wayland/Windows/macOS.

`ryzom_forgery_launcher.launcher.call_LaunchApp()` now reads
`webview.screens[0].scale` (primary screen only -- doesn't capture a multi-monitor
setup with differing per-monitor scales, same limitation every simple "one number"
DPI scheme has) and passes it to the spawned Forgery subprocess via a
`RYZOM_FORGERY_DPI_SCALE` environment variable, which Forgery's own `app.py` now
reads to scale every UI font size it loads (see `logs/forgery-object-editor.md` in
`ryzom-core`, Forgery 1.10.1, for that half of the fix).

Falls back to `1.0` (unscaled) if `webview.screens` raises or is empty, rather than
blocking the launch over a DPI-detection failure.

Verified end-to-end at 100% scaling on the maintainer's own machine
(`screens=[1920x1080 at 1920,0] scale=1.0`, correct for that setup) -- not yet
verified at an actual non-1.0 scale; the original report came from a different
user, who will test this fix in practice.
