import os
import sys
import shutil
import hashlib
import tarfile
import platform
import tempfile
import threading

import urllib3
import certifi

from kyss.module import KyssModule

INSTALLER_URL = "https://download.ryzom.com/new_ryztart/"

# OS -> (file name, sha256)
INSTALLERS = {
	"Windows": ("ryztart_installer_64.exe", "cee974af216df2dbb3aac7fa2048b8ead32c048906406c9080072981f2c2064e"),
	"Linux": ("ryztart_installer_64.tgz", "38d47797d424f818c2f0bb1f6e08ca82ead088074383c8a297303a4aae8e7d3a"),
	"Darwin": ("ryztart_installer_osx.pkg", "706a05ea021e65df47ca622c6b8d0575d542c2990c1e0869656396e843a09c71"),
}

# lang -> (message, button)
UPDATE_TEXTS = {
	"en": ("An update is required.", "INSTALL THE NEW VERSION", "After the installation, you may have to start Ryztart manually."),
	"fr": ("Une mise à jour est nécessaire.", "INSTALLER LA NOUVELLE VERSION", "Après l'installation, il sera peut-être nécessaire de lancer Ryztart à la main."),
	"de": ("Ein Update ist erforderlich.", "NEUE VERSION INSTALLIEREN", "Nach der Installation musst du Ryztart eventuell manuell starten."),
	"es": ("Es necesaria una actualización.", "INSTALAR LA NUEVA VERSIÓN", "Después de la instalación, puede que tengas que iniciar Ryztart manualmente."),
	"ru": ("Требуется обновление.", "УСТАНОВИТЬ НОВУЮ ВЕРСИЮ", "После установки, возможно, потребуется запустить Ryztart вручную."),
}

class RyzomNews(KyssModule):
	installer_path = None

	def getUsedZones(self):
		return {"main": 100}

	def setup(self):
		self.log("Setup News")
		try:
			ryzom_news = self.downloadFile("https://app.ryzom.com/app_releasenotes/index.php?lang="+KyssModule.lang+"&ryztart_version="+KyssModule.VERSION, headers={"user-agent": "Ryztart"}).decode("utf8")
		except:
			ryzom_news = ""

		html = "<div style='display: flex;'><div style='flex: 1; padding: 0 0 0 5px;'>"+ryzom_news+"</div></div>"

		self.setZone("main", html)
		threading.Thread(target=self._prepareUpdate, daemon=True).start()
		KyssModule.setup(self)

	def _prepareUpdate(self):
		installer = INSTALLERS.get(platform.system())
		if not installer:
			return
		path = self._downloadInstaller(*installer)
		if not path:
			return
		self.installer_path = path
		message, button, note = UPDATE_TEXTS.get((KyssModule.lang or "en")[:2].lower(), UPDATE_TEXTS["en"])
		html = ("<div style='position: fixed; top: 0; left: 0; width: 100%; height: 100%; z-index: 9999; background: #000; color: #fff; "
			"display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 30px; font-size: 24px;'>"
			"<div>"+self.esc(message)+"</div>"
			"<div style='font-size: 16px; color: #aaa; max-width: 600px; text-align: center;'>"+self.esc(note)+"</div>"
			"<a href='#' onclick=\"pywebview.api.run('ryzom_news', 'Install'); return false\" "
			"style='color: #fff; border: 2px solid #fff; padding: 10px 20px; text-decoration: none;'>"+self.esc(button)+"</a></div>")
		self.setZone("main", html)

	def _downloadInstaller(self, filename, sha256):
		tmp_dir = tempfile.mkdtemp(prefix="ryztart_update_")
		path = os.path.join(tmp_dir, filename)
		try:
			http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED", ca_certs=certifi.where())
			response = http.request("GET", INSTALLER_URL+filename, preload_content=False)
			if response.status != 200:
				raise Exception("HTTP {}".format(response.status))
			digest = hashlib.sha256()
			with open(path, "wb") as f:
				for chunk in response.stream(1024*1024):
					digest.update(chunk)
					f.write(chunk)
			response.release_conn()
			if digest.hexdigest() != sha256:
				raise Exception("bad sha256")
		except Exception as e:
			self.log("Update download failed: {}".format(e))
			shutil.rmtree(tmp_dir, ignore_errors=True)
			return None
		return path

	def _extract(self, path):
		dest = os.path.join(os.path.dirname(path), "package")
		os.makedirs(dest)
		real_dest = os.path.realpath(dest)
		with tarfile.open(path) as tar:
			for member in tar.getmembers():
				target = os.path.realpath(os.path.join(dest, member.name))
				if not (target == real_dest or target.startswith(real_dest+os.sep)) or member.issym() or member.islnk():
					raise Exception("unsafe archive member {}".format(member.name))
			tar.extractall(dest)
		return dest

	def _installerEnv(self):
		# The launcher env points to the bundled python (APPDIR): libs, certificates...
		# The installer replaces that folder, so nothing of it must leak into the installer.
		appdir = os.environ.get("APPDIR", "")
		env = {}
		for k, v in os.environ.items():
			if k in ("LD_LIBRARY_PATH", "APPIMAGE", "APPDIR"):
				continue
			if appdir and appdir in v:
				if os.pathsep in v:
					v = os.pathsep.join(x for x in v.split(os.pathsep) if appdir not in x)
				else:
					continue
			env[k] = v
		return env

	def call_Install(self):
		path = self.installer_path
		if not path:
			return
		system = platform.system()
		if system == "Windows":
			# python.exe is replaced by the installer: start it, then leave at once
			os.startfile(path)
			os._exit(0)
		elif system == "Linux":
			dest = self._extract(path)
			# package.bin is inside the archive's folder (ryztart_installer/package.bin)
			binary = None
			for root, dirs, files in os.walk(dest):
				if "package.bin" in files:
					binary = os.path.join(root, "package.bin")
					break
			if not binary:
				raise Exception("package.bin not found in {}".format(dest))
			os.chmod(binary, 0o755)
			os.chdir(os.path.dirname(binary))
			os.execve(binary, [binary], self._installerEnv())
		else:
			os.execvp("open", ["open", path])
