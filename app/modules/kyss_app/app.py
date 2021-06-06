########################################################################
#     ┏┓┏━┓━━━━━━━━━━━━━
#     ┃┃┃┏┛━━━━━━━━━━━━━
#     ┃┗┛┛━┏┓━┏┓┏━━┓┏━━┓
#     ┃┏┓┃━┃┃━┃┃┃━━┫┃━━┫
#     ┃┃┃┗┓┃┗━┛┃┣━━┃┣━━┃
#     ┗┛┗━┛┗━┓┏┛┗━━┛┗━━┛
#     ━━━━━┏━┛┃━━━━━━━━━
#     ━━━━━┗━━┛━━━━━━━━━
#     
# This file is part of the Kyss project (https://gitlab.com/ulukyn/kyss).
# Copyright (c) 2020 Nuno Gonçalves (Ulukyn).
# 
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, version 3.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
# General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <http://www.gnu.org/licenses/>.
#

import os
import sys
import time
import queue
import appdirs
import pkgutil
import threading
import platform
import subprocess
from pathlib import Path
from module import Module
from base64 import b64decode
from importlib import import_module

class App(Module):
	dom_ready = False

	def toggleFullscreen(self, param):
		webview.windows[0].toggle_fullscreen()

	def exit(self):
		print("EXIT")
		
		self.threadQueue.put(("STOP","","", False))

	def _init(self):
		self.threadQueue = queue.Queue()

	def initWebview(self, webview, window, kyss=None):
		Module.kyss = kyss
		self.links = {}
		self.webview = webview
		Module.window = window
		self.log("Init")


	def loadModules(self):
		Module.modules["app"] = self
		self.getTranslations("app")

		for (_, name, _) in pkgutil.iter_modules([os.path.join(Path(__file__).parent.parent.parent, "modules/")]):
			self.log(name)
			if name != "module" and name != "app":
				module = import_module(name, package=__name__)
				name = name.lower()
				if hasattr(module, "instance"):
					Module.modules[name] = module.instance
					module.instance.setApp(self, self.webview)

	def stopModules(self):
		for name, module in Module.modules.items():
			print("Stoping...", name)
			module.stop()

	def getModule(self, name):
		if name in Module.modules:
			return Module.modules[name]
		return None

	def run(self, module, method, args="", signature=""):
		url = Module.window.get_current_url()
		self.log("{}:{} {}".format(module, method, args)) 
		if module in Module.modules:
			Module.modules[module].call(method, args)
		else:
			self.error("No module found: {}".format(module))
		return False

	def getHtmlZonesAndCss(self):
		modules_zones = {}
		final_zones = {"header": {}, "main": {}, "popup": {}, "footer": {}, "menu": {}}
		css = ""
		for name, module in Module.modules.items():
			self.log("Setup HTML for %s" % name)
			css_module = self.modules[name].getCssFile()
			if css_module:
				if Module.base_url:
					css += "<link href=\"{}{}\" rel=\"stylesheet\">\n".format(Module.base_url, self.modules[name].getCssFile())
				else:
					css += "<link href=\"file:{}\" rel=\"stylesheet\">\n".format(self.modules[name].getCssFile())
			zones = module.getUsedZones()
			for zone in final_zones:
				if zone in zones:
					zone_prio = zones[zone]
					if not zone_prio in final_zones[zone]:
						final_zones[zone][zone_prio] = []
						modules_zones[zone] = []
					self.log("Added zone {} for module {}".format(zone, name))
					final_zones[zone][zone_prio].append("<div class=\"zone\" data-display=\"block\" style=\"display: none\" id=\"{}-{}\"></div>".format(zone, name))
					modules_zones[zone].append(name)

		zones_html = {}
		for zone in final_zones:
			zones_html[zone] = ""
			sorted_zones = sorted(final_zones[zone])
			for s_zone in sorted_zones:
				htmls = final_zones[zone][s_zone]
				for html in htmls:
					zones_html[zone] += html

		self.modules_zones = modules_zones
		self.zones = zones_html
		self.css = css

	def setupZone(self, zone, ignore_modules=[]):
		print("Setup zone:", zone)
		self.setE(zone, self.zones[zone])
		for module in self.modules_zones[zone]:
			if not module in ignore_modules and module in self.modules:
				print("Setup zone for module:", module)
				self.modules[module].setup()
				self.showE(zone+"-"+module)
		
	def addModuleZone(self, zone, module, prepend=False):
		if prepend:
			self.prependToE(zone, "<div class=\"zone\" data-display=\"block\" style=\"display: none\" id=\"{}-{}\"></div>".format(zone, module))
		else:
			self.addToE(zone, "<div class=\"zone\" data-display=\"block\" style=\"display: none\" id=\"{}-{}\"></div>".format(zone, module))

	def call_Refresh(self, args=""):
		if Module.window._is_http_server:
			Module.base_url = Module.webview.window.resolve_url("file://", should_serve=True)+"/"
			#Module.base_url = Module.webview.window.resolve_url("file://", should_serve=True)+"/"+os.getcwd().replace("\\", "/")+"/"
		else:
			Module.base_url = ""
		
		self.getHtmlZonesAndCss()
		zones_html = self.zones

		# Fill Templates
		with open("data/header.html") as f:
			header_html = f.read().replace("{{modules}}", zones_html["header"])

		with open("data/footer.html") as f:
			footer_html = f.read().replace("{{modules}}", zones_html["footer"])
			footer_html = footer_html.replace("{{version}}", Module.VERSION)
			footer_html = footer_html.replace("{{author}}", Module.AUTHOR)

		with open("data/index.html") as f:
			html = f.read()
		html = html.replace("{{header}}", header_html)
		html = html.replace("{{footer}}", footer_html)
		html = html.replace("{{main}}", zones_html["main"])
		html = html.replace("{{menu}}", zones_html["menu"])
		html = html.replace("{{popup}}", zones_html["popup"])
		html = html.replace("{{css}}", self.css)
		
		if Module.base_url:
			html = html.replace("file:", Module.base_url)

		Module.window.load_html(html)

		self.log("Waiting for dom ready...")
		while not self.dom_ready:
			time.sleep(0.1)

		self.log("Dom ready !")
		self.hideE("popup")
		self._onDomReady()
		
		self.modules_threads = {}
		self.log("Starting setup threads for all modules")
		for module in Module.modules:
			t = threading.Thread(target=Module.modules[module].setup)
			self.modules_threads[module] = t
			t.start()
		
		while True:
			name, callback, args, new_thread = self.threadQueue.get()
			if name == "STOP":
				break
			if new_thread:
				self.log("Star new thread {} {}...".format(name, callback))
				t = threading.Thread(name=name, target=callback, args=args)
				self.modules_threads[name] = t
				t.start()
			else:
				self.log("Call {} {}...".format(name, callback))
				Module.modules[name].call(callback, args)

	def call_OpenMenu(self, args=""):
		self.showE("menu")

	def call_SwitchMenu(self, args=""):
		self.switchE("menu")

	def call_OpenFolder(self, path):
		print(sys.platform)
		if latform.system() ==  "Darwin":
			subprocess.run(["open", "--", path])
		elif platform.system() == "Linux":
			subprocess.run(["xdg-open", path])
		else:
			subprocess.run(["explorer", path])

	def onLoaded(self):
		self.dom_ready = True
		Module.window.loaded -= self.onLoaded
	
	def onClosing(self):
		self.setConfig("app", "size", "{}x{}".format(Module.window.width, Module.window.height))
		self.saveConfig()
	
	def onClosed(self):
		pass
