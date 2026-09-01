import importlib.metadata
import os
import subprocess
import sys
from threading import Lock, Thread

import webview

def _purgeModuleCache(prefix):
	"""Drops `prefix` and every `prefix.*` submodule from sys.modules.

	A successful `pip install --force-reinstall` rewrites the files on disk,
	but any module already `import`-ed in this process (ryztart runs as one
	long-lived process, unlike call_LaunchApp's subprocess which always
	starts fresh) stays the old, cached object until this runs -- otherwise
	a post-update `import ryzom_forgery` here would keep returning the
	pre-update code even though the install genuinely succeeded.
	"""
	for name in [n for n in sys.modules if n == prefix or n.startswith(prefix + ".")]:
		del sys.modules[name]

from kyss.module import KyssModule

# Same family of URL as kyss's own kyss.ryzom.com/whl//file/ redirects (see
# nel/tools/forgery's .gitlab-ci.yml and BUILD_AND_BOOTSTRAP.md) -- direct
# GitLab API URLs for now, meant to be swapped for a forgery.ryzom.com
# redirect layer later without changing anything else here.
_WHEEL_URL = (
	"https://gitlab.com/api/v4/projects/ryzom%2Fryzom-core/packages/generic/"
	# Registry path is the branch slug, but the filename's version field
	# must be a valid PEP 440 version for pip to parse it -- a fixed,
	# meaningless "0" (see ryzom-core's .gitlab-ci.yml upload_forgery_wheel
	# job; real version tracking is _VERSION_URL below, via _checkUpdate).
	"ryzom_forgery/ryzom-forgery/ryzom_forgery-0-py3-none-any.whl")
# Published by ryzom-core's upload_forgery_wheel CI job only once the wheel
# above is actually up -- unlike reading pyproject.toml directly (which
# reflects the git commit instantly on push, well before the wheel is
# rebuilt/republished), this marker can never announce a version ahead of
# what's actually installable.
_VERSION_URL = (
	"https://gitlab.com/api/v4/projects/ryzom%2Fryzom-core/packages/generic/"
	"ryzom_forgery/ryzom-forgery/ryzom_forgery-version.txt")


class RyzomForgeryLauncher(KyssModule):

	def getUsedZones(self):
		return {"main": 100}

	# Class-level (one shared lock, this module is a singleton) -- non-blocking
	# acquire, not a plain bool flag: a bool's check-then-set isn't atomic, so
	# two threads could both pass the check before either sets it. See
	# _install()/call_Install()/_checkUpdate().
	_install_lock = Lock()

	def _installedVersion(self):
		try:
			return importlib.metadata.version("ryzom_forgery")
		except importlib.metadata.PackageNotFoundError:
			return None

	def setup(self):
		installed_version = self._installedVersion()
		values = {
			"installed?": installed_version is not None,
			"not_installed?": installed_version is None,
			"update_available?": False,
			"broken?": False,
		}

		if installed_version is not None:
			# Start the update-check/auto-repair thread *before* touching the
			# package below -- list_apps() raising (e.g. a broken installed
			# version) would abort setup() right here, but the already-
			# running daemon thread keeps going regardless and can still fix
			# the install for next time. Starting it after would mean a
			# crash here skips it entirely, stranding the player on a
			# broken version with no way to self-heal.
			Thread(target=self._checkUpdate, args=(installed_version,), daemon=True).start()

			try:
				import ryzom_forgery
				values["apps"] = ryzom_forgery.list_apps()
			except Exception as e:
				# Broken install (e.g. mid-update, or a bad publish) -- don't
				# crash the whole page over it, the update-check thread
				# above may well fix this for the next reload.
				self.error("Forgery list_apps() failed: {}".format(e))
				values["installed?"] = False
				values["not_installed?"] = False
				values["broken?"] = True

		html = self.getTemplateV2("main", values)
		self.setZone("main", html)
		KyssModule.setup(self)

	def _checkUpdate(self, installed_version):
		"""Best-effort: silently gives up on any network/parse failure --
		this is non-critical, not worth surfacing to the user as an error
		just because they're offline or GitLab is briefly unreachable."""
		data = self.downloadFile(_VERSION_URL)
		if not data:
			return
		remote_version = data.decode("utf-8", "replace").strip()
		if not remote_version:
			return
		self.log(f"Remove vs Installed = {remote_version} vs {installed_version}")
		if remote_version != installed_version:
			# Already off the main thread (called via Thread(...).start() in
			# setup()) -- reinstall right away instead of just flagging it
			# and waiting for the player to notice/click something. _install()
			# itself guards against running twice concurrently: setup() runs
			# (and so starts a fresh _checkUpdate thread) every time the
			# Forgery page is shown, so reopening it while an install from a
			# previous visit is still running would otherwise start a
			# second, fully concurrent `pip install --force-reinstall` --
			# two pip processes racing to uninstall/reinstall the same
			# dependencies (numpy, panda3d, ...) corrupt each other's
			# .dist-info writes (observed: "OSError: ... INSTALLER*.tmp").
			self.setE("#-message",  self._("updating", (remote_version,)))
			self._install()
		else:
			self.setE("#-message", f"{installed_version}")

	def call_Install(self):
		if self._install_lock.locked():
			return
		self.setE("#-install-button", self._("installing"))
		Thread(target=self._install, daemon=True).start()

	def _install(self):
		if not self._install_lock.acquire(blocking=False):
			return
		try:
			cmd = [sys.executable, "-m", "pip", "install", "--upgrade", "--force-reinstall", _WHEEL_URL]
			try:
				# --force-reinstall: the wheel's own filename never changes
				# (see _WHEEL_URL above) even though its content does on
				# every publish, so plain --upgrade lets pip conclude
				# nothing changed and skip reinstalling -- silently keeping
				# stale dependencies (e.g. missed a newly-added one)
				# instead of picking them up.
				subprocess.run(cmd, check=True, capture_output=True, text=True)
			except subprocess.CalledProcessError as e:
				self.error("Forgery install failed: {}".format(e.stderr))
				self.setE("#-install-status", self._("install_failed"))
				return
			_purgeModuleCache("ryzom_forgery")
			_purgeModuleCache("pynel")
			# Re-run setup() wholesale to flip from the "not installed" view
			# to the app list -- same pattern as ryzom_installer, simpler
			# than patching the DOM piecemeal for a state change this size.
			self.setup()
		finally:
			self._install_lock.release()
			self.setE("#-message", f"{self._installedVersion()}")


	def _dpiScale(self):
		"""pywebview's own screen.scale (Qt/GTK/Cocoa under the hood --
		abstracts X11/Wayland/Windows/macOS DPI detection, none of which
		Panda3D's own windowing has any support for -- see
		logs/forgery-object-editor.md's DPI investigation). Falls back to 1.0
		if pywebview can't report it (e.g. no screens, or an older pywebview
		without the .scale attribute) -- better an unscaled Forgery UI than a
		crash blocking the launch entirely.

		Only the primary screen -- same known limitation as every other
		"one number" DPI scheme (e.g. SDL3's own SDL_GetDisplayContentScale):
		a multi-monitor setup with different per-monitor scales isn't
		captured by a single value. Good enough for now; revisit if that
		turns out to matter in practice."""
		try:
			screens = webview.screens
			return screens[0].scale if screens else 1.0
		except Exception as e:
			self.error("Forgery DPI scale detection failed, defaulting to 1.0: {}".format(e))
			return 1.0

	def call_LaunchApp(self, app_id):
		# A Forgery app runs its own Panda3D/ImGui main loop (blocking), which
		# would freeze ryztart's own pywebview window if called in-process --
		# always a separate, detached process instead.
		env = dict(os.environ, RYZOM_FORGERY_DPI_SCALE=str(self._dpiScale()))
		subprocess.Popen(
			[sys.executable, "-c", "import ryzom_forgery; ryzom_forgery.launch_app({!r})".format(app_id)],
			start_new_session=True, env=env)
