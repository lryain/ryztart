import os
import sys
from pyquery import PyQuery as pq
from kyssModule import KyssModule

class RyzomContentManager(KyssModule):
	
	def _init(self):
		self.activeZoneModules = {"main": [], "menu": []}
		self.createdContent = []
		self.selectedMenu = ""
		
	def getUsedZones(self):
		return {"main": 999, "menu": 1}

	def showModulesInZone(self, zone, modules):
		for module in modules:
			self.log("Show {} {} ".format(zone, module))
			self.showE(zone+"-"+module)
			self.activeZoneModules[zone].append(module)

	def hideModulesInZone(self, zone):
		for module in self.activeZoneModules[zone]:
			self.hideE(zone+"-"+module)
		self.activeZoneModules[zone] = []
	
	def initCreateContent(self, zone, module):
		if not module in self.createdContent:
			self.createdContent.append(module)
			KyssModule.app.addModuleZone(zone, module, True)
			return True
		return False
	
	def selectMenu(self, module):
		if self.selectedMenu:
			self.callE("menu-"+self.selectedMenu, "classList.remove(\"selected\")")
		self.selectedMenu = module
		self.callE("menu-"+self.selectedMenu, "classList.add(\"selected\")")

	def setup(self):
		#by default, show news and installer
		tpl = self.getTemplateV2("menu")
		self.setZone("menu", tpl)
		self.showModulesInZone("main", ("ryzom_news", "ryzom_installer"))
		self.showZone("menu")
		self.selectMenu("ryzomplay")
		
		KyssModule.setup(self)

	def call_ShowRyzomPlay(self):
		self.hideModulesInZone("main")
		self.showModulesInZone("main", ("ryzom_news", "ryzom_installer"))
		self.getModule("ryzom_installer").setup()
		self.selectMenu("ryzomplay")

	def call_ShowConfig(self, menu="shortcut"):
		self.hideModulesInZone("main")
		self.showModulesInZone("main", ("ryzom_config_ini",))
		self.getModule("ryzom_config_ini").setup(menu)
		self.selectMenu("config")

	def call_ShowRyzomChat(self):
		KyssModule.webview.create_window("Ryzom Chat", url="https://chat.ryzom.com/channel/pub-general")

	def call_ShowMe(self):
		KyssModule.webview.create_window("Ryzom Me", url="https://me.ryzom.com")
