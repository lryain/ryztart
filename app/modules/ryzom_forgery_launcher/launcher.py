import importlib.metadata
import re
import subprocess
import sys
from threading import Thread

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
			return importlib.metadata.version("ryzom_forgery")
		except importlib.metadata.PackageNotFoundError:
			return None

	def setup(self):
		installed_version = self._installedVersion()
		values = {
			"installed?": installed_version is not None,
			"not_installed?": installed_version is None,
			"update_available?": False,
		}

		if installed_version is not None:
			import ryzom_forgery
			values["apps"] = ryzom_forgery.list_apps()

		html = self.getTemplateV2("main", values)
		self.setZone("main", html)
		KyssModule.setup(self)

		if installed_version is not None:
			# newThread()/newCall() are broken in the currently installed kyss
			# (self.module["app"] -- should be self.modules; nothing else in
			# ryztart hits that path) -- raw Thread instead, same pattern as
			# ryzom_installer's checkShardStatus.
			Thread(target=self._checkUpdate, args=(installed_version,), daemon=True).start()

	def _checkUpdate(self, installed_version):
		"""Best-effort: silently gives up on any network/parse failure --
		this is a non-critical banner, not worth surfacing to the user as an
		error just because they're offline or GitLab is briefly unreachable."""
		data = self.downloadFile(_PYPROJECT_URL)
		if not data:
			return
		match = _VERSION_RE.search(data.decode("utf-8", "replace"))
		if not match:
			return
		remote_version = match.group(1)
		if remote_version != installed_version:
			self.showE("#-update-banner")
			self.setE("#-update-banner", self._("update_available", (remote_version,)))

	def call_Install(self):
		self.setE("#-install-button", self._("installing"))
		Thread(target=self._install, daemon=True).start()

	def _install(self):
		try:
			# --force-reinstall: the wheel's own filename never changes (see
			# _WHEEL_URL above) even though its content does on every
			# publish, so plain --upgrade lets pip conclude nothing changed
			# and skip reinstalling -- silently keeping stale dependencies
			# (e.g. missed a newly-added one) instead of picking them up.
			subprocess.run(
				[sys.executable, "-m", "pip", "install", "--upgrade", "--force-reinstall", _WHEEL_URL],
				check=True, capture_output=True, text=True)
		except subprocess.CalledProcessError as e:
			self.error("Forgery install failed: {}".format(e.stderr))
			self.setE("#-install-status", self._("install_failed"))
			return
		# Re-run setup() wholesale to flip from the "not installed" view to
		# the app list -- same pattern as ryzom_installer, simpler than
		# patching the DOM piecemeal for a state change this size.
		self.setup()

	def call_LaunchApp(self, app_id):
		# A Forgery app runs its own Panda3D/ImGui main loop (blocking), which
		# would freeze ryztart's own pywebview window if called in-process --
		# always a separate, detached process instead.
		subprocess.Popen(
			[sys.executable, "-c", "import ryzom_forgery; ryzom_forgery.launch_app({!r})".format(app_id)],
			start_new_session=True)
