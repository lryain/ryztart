import importlib.metadata
import re
import subprocess
import sys
from threading import Thread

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
	# job; real version tracking is pyproject.toml, via _checkUpdate below).
	"ryzom_forgery/main-forgery-release/ryzom_forgery-0-py3-none-any.whl")
_PYPROJECT_URL = (
	"https://gitlab.com/api/v4/projects/ryzom%2Fryzom-core/repository/files/"
	"nel%2Ftools%2Fforgery%2Fpyproject.toml/raw?ref=main/forgery-release")
_VERSION_RE = re.compile(r'^version\s*=\s*"([^"]+)"', re.MULTILINE)


class RyzomForgeryLauncher(KyssModule):

	def getUsedZones(self):
		return {"main": 100}

	def _installedVersion(self):
		try:
			version = importlib.metadata.version("ryzom_forgery")
		except importlib.metadata.PackageNotFoundError:
			self.log("(IA_AGENT_DEBUG) (forgery) (launcher.py:_installedVersion) ryzom_forgery not importable -- not installed")
			return None
		self.log("(IA_AGENT_DEBUG) (forgery) (launcher.py:_installedVersion) installed version = {}".format(version))
		return version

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
				apps = ryzom_forgery.list_apps()
				self.log("(IA_AGENT_DEBUG) (forgery) (launcher.py:setup) list_apps() -> {}".format(apps))
				values["apps"] = apps
			except Exception as e:
				# Broken install (e.g. mid-update, or a bad publish) -- don't
				# crash the whole page over it, the update-check thread
				# above may well fix this for the next reload.
				self.error("(IA_AGENT_DEBUG) (forgery) (launcher.py:setup) list_apps() failed: {}".format(e))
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
		self.log("(IA_AGENT_DEBUG) (forgery) (launcher.py:_checkUpdate) fetching {}".format(_PYPROJECT_URL))
		data = self.downloadFile(_PYPROJECT_URL)
		if not data:
			self.warning("(IA_AGENT_DEBUG) (forgery) (launcher.py:_checkUpdate) could not download remote pyproject.toml")
			return
		match = _VERSION_RE.search(data.decode("utf-8", "replace"))
		if not match:
			self.warning("(IA_AGENT_DEBUG) (forgery) (launcher.py:_checkUpdate) no version= line found in remote pyproject.toml")
			return
		remote_version = match.group(1)
		self.log("(IA_AGENT_DEBUG) (forgery) (launcher.py:_checkUpdate) installed={} remote={}".format(
			installed_version, remote_version))
		if remote_version != installed_version:
			# Already off the main thread (called via Thread(...).start() in
			# setup()) -- reinstall right away instead of just flagging it
			# and waiting for the player to notice/click something.
			self.log("(IA_AGENT_DEBUG) (forgery) (launcher.py:_checkUpdate) version mismatch -- auto-reinstalling")
			self.showE("#-update-banner")
			self.setE("#-update-banner", self._("updating", (remote_version,)))
			self._install()

	def call_Install(self):
		self.log("(IA_AGENT_DEBUG) (forgery) (launcher.py:call_Install) Install clicked")
		self.setE("#-install-button", self._("installing"))
		Thread(target=self._install, daemon=True).start()

	def _install(self):
		cmd = [sys.executable, "-m", "pip", "install", "--upgrade", "--force-reinstall", _WHEEL_URL]
		self.log("(IA_AGENT_DEBUG) (forgery) (launcher.py:_install) running: {}".format(" ".join(cmd)))
		try:
			# --force-reinstall: the wheel's own filename never changes (see
			# _WHEEL_URL above) even though its content does on every
			# publish, so plain --upgrade lets pip conclude nothing changed
			# and skip reinstalling -- silently keeping stale dependencies
			# (e.g. missed a newly-added one) instead of picking them up.
			result = subprocess.run(cmd, check=True, capture_output=True, text=True)
			self.log("(IA_AGENT_DEBUG) (forgery) (launcher.py:_install) pip stdout:\n{}".format(result.stdout))
		except subprocess.CalledProcessError as e:
			self.error("(IA_AGENT_DEBUG) (forgery) (launcher.py:_install) pip failed (exit {}):\nstdout:\n{}\nstderr:\n{}".format(
				e.returncode, e.stdout, e.stderr))
			self.setE("#-install-status", self._("install_failed"))
			return
		self.log("(IA_AGENT_DEBUG) (forgery) (launcher.py:_install) install succeeded, purging module cache and refreshing view")
		_purgeModuleCache("ryzom_forgery")
		_purgeModuleCache("pynel")
		# Re-run setup() wholesale to flip from the "not installed" view to
		# the app list -- same pattern as ryzom_installer, simpler than
		# patching the DOM piecemeal for a state change this size.
		self.setup()

	def call_LaunchApp(self, app_id):
		cmd = [sys.executable, "-c", "import ryzom_forgery; ryzom_forgery.launch_app({!r})".format(app_id)]
		self.log("(IA_AGENT_DEBUG) (forgery) (launcher.py:call_LaunchApp) launching app_id={} via: {}".format(
			app_id, " ".join(cmd)))
		# A Forgery app runs its own Panda3D/ImGui main loop (blocking), which
		# would freeze ryztart's own pywebview window if called in-process --
		# always a separate, detached process instead.
		subprocess.Popen(cmd, start_new_session=True)
