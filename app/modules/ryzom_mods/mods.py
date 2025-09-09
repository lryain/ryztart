import os
import io
import sys
import gzip
import tarfile
import platform

from kyss.module import KyssModule

class RyzomMods(KyssModule):
	
	def getUsedZones(self):
		return {"main": 100}
	
	def call_SwitchBetaTestState(self):
		checked = self.getE("#-beta-state", "checked")
		self.setConfig("mods", "beta_test", "1" if checked else "0")
		self.saveConfig()
		self.app.run("ryzom_installer", "CheckNeedUpdate")

	def call_SwitchDXVK(self):
		checked = self.getE("#-dxvk-state", "checked")
		file = self.downloadFile("https://github.com/doitsujin/dxvk/releases/download/v2.6/dxvk-2.6.tar.gz")
		if sys.maxsize > 2**32:
			dll = "dxvk-2.6/x64/d3d9.dll"
		else:
			dll = "dxvk-2.6/x32/d3d9.dll"
		with gzip.GzipFile(fileobj=io.BytesIO(file)) as f:
			tar = f.read()
		with tarfile.open(fileobj=io.BytesIO(tar)) as t:
			for m in t.getmembers():
				if m.name == dll:
					dll_file = t.extractfile(m)
					if not os.path.isdir("cache")):
						os.makedirs("cache")
					open("cache/d3d9.dll", "wb").write(dll_file.read())
		self.setConfig("mods", "dxvk", "1" if checked else "0")
		self.saveConfig()
	
	def setup(self):
		self.log("Setup Mods")
		values = {}
		values["beta_testing?"] = self.getConfig("mods", "beta_test") == "1"
		values["windows?"] = False
		if platform.system() == "Windows":
			values["windows?"] = True
			values["dxvk?"] = self.getConfig("mods", "dxvk") == "1"
			
		html = self.getTemplateV2("main", values)
		self.setZone("main", html)
		KyssModule.setup(self)