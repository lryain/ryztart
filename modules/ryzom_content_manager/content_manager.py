import os
import sys
from pyquery import PyQuery as pq
from module import Module

class RyzomContentManager(Module):
	
	def _init(self):
		self.activeZoneModules = {"main": [], "menu": []}
		self.createdContent = []
		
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
			Module.app.addModuleZone(zone, module, True)
			return True
		return False

	def setup(self):
		#by default, show news and installer
		tpl = self.getTemplateV2("menu")
		self.setZone("menu", tpl)
		self.showModulesInZone("main", ("ryzom_news",))
		self.showE("main-ryzom_installer")
		self.showZone("menu")

	def call_ShowRyzomChat(self, args):
		Module.webview.create_window("Ryzom Chat", url="https://chat.ryzom.com/channel/pub-general")

	def call_ShowMe(self, args):
		self.hideModulesInZone("main")
		if self.initCreateContent("main", "me"):
			content = "<iframe style='position: absolute; width: calc(100vw - 91px); height: calc(100vh - 126px); border: none' src='https://me.ryzom.com' />"
			self.setE("main-me", content)
		self.showModulesInZone("main", ("me",))
		self.showE("menu-open-icon")
