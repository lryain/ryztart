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
import random
import appdirs
import pkgutil
import webview
import platform
import threading
import subprocess
from importlib import import_module
from pathlib import Path, PurePosixPath, PureWindowsPath

from kyssModule import KyssModule

class kyssApp(KyssModule):
	dom_ready = False

	def toggleFullscreen(self, param):
		webview.windows[0].toggle_fullscreen()

	def exit(self):
		self.threadQueue.put(("STOP","","", False))

	def _init(self):
		self.threadQueue = queue.Queue()

	def initWebview(self, webview, window):
		self.log("Init WebView...")
		self.links = {}
		KyssModule.webview = webview
		KyssModule.window = window

	def loadModules(self):
		self.log("Load Modules:")
		KyssModule.modules["app"] = self
		KyssModule.setApp(self, self.webview)
		self.getTranslations("app")

		for (_, name, _) in pkgutil.iter_modules(["modules/"]):
			if name != "module" and name != "app":
				self.log("  "+name)
				module = import_module(name, package=__name__)
				name = name.lower()
				if hasattr(module, "instance"):
					KyssModule.modules[name] = module.instance

	def stopModules(self):
		for name, module in KyssModule.modules.items():
			self.log("Stoping {}...".format(name))
			module.stop()

	def getModule(self, name):
		if name in KyssModule.modules:
			return KyssModule.modules[name]
		return None

	def run(self, module, method, *args):
		url = KyssModule.window.get_current_url()
		self.log("{}:{} {}".format(module, method, args)) 
		if module in KyssModule.modules:
			KyssModule.modules[module].call(method, args)
		else:
			self.error("No module found: {}".format(module))
		return False

	def getHtmlZonesAndCss(self):
		modules_zones = {}
		final_zones = {"header": {}, "main": {}, "popup": {}, "footer": {}, "menu": {}}
		if KyssModule.base_url:
			css = "<link href=\"{}data/css/fonts.css\" rel=\"stylesheet\">\n".format(KyssModule.base_url)
		else:
			css = "<link href=\"file:data/css/fonts.css\" rel=\"stylesheet\">\n"
		for name, module in KyssModule.modules.items():
			self.log("Setup HTML for %s" % name)
			css_module = self.modules[name].getCssFile()
			if css_module:
				if KyssModule.base_url:
					css += "<link href=\"{}{}\" rel=\"stylesheet\">\n".format(KyssModule.base_url, self.modules[name].getCssFile())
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
		self.setE(zone, self.zones[zone])
		for module in self.modules_zones[zone]:
			if not module in ignore_modules and module in self.modules:
				self.modules[module].setup()
				self.showE(zone+"-"+module)
		
	def addModuleZone(self, zone, module, prepend=False):
		if prepend:
			self.prependToE(zone, "<div class=\"zone\" data-display=\"block\" style=\"display: none\" id=\"{}-{}\"></div>".format(zone, module))
		else:
			self.addToE(zone, "<div class=\"zone\" data-display=\"block\" style=\"display: none\" id=\"{}-{}\"></div>".format(zone, module))

	def call_Refresh(self):
		if KyssModule.window._is_http_server:
			if platform.system() ==  "Darwin":
				KyssModule.base_url = KyssModule.webview.window.resolve_url("file://", should_serve=True)+"app/"
			else:
				KyssModule.base_url = KyssModule.webview.window.resolve_url("file://", should_serve=True)+"/"
		else:
			if platform.system() ==  "Darwin":
				KyssModule.base_url = "app/"
			else:
				KyssModule.base_url = ""
		
		self.getHtmlZonesAndCss()
		zones_html = self.zones

		langs = ""
		if hasattr(KyssModule, "lang") and  hasattr(KyssModule, "langs"):
			langs = "<div class=\"dropdown\"><button class=\"dropbtn\"><img src=\"{}data/icons/{}.svg\" width=\"35px\" height=\"19px\" /></button><div class=\"dropdown-content\">".format(KyssModule.base_url, KyssModule.lang)
			for lang in KyssModule.langs:
				if lang != "wk" and lang != "default" and lang != KyssModule.lang:
					langs += "<a href=\"#\" onclick=\"pywebview.api.run('app', 'SetLang', '{}');\"><img src=\"{}data/icons/{}.svg\" width=\"35px\" height=\"19px\" /></a>".format(lang, KyssModule.base_url, lang)
			langs += "</div></div>"

		# Fill Templates
		with open("data/html/header.html") as f:
			header_html = f.read().replace("{{modules}}", zones_html["header"])
		header_html = header_html.replace("{{langs}}", langs)


		with open("data/html/footer.html") as f:
			footer_html = f.read().replace("{{modules}}", zones_html["footer"])
			footer_html = footer_html.replace("{{version}}", KyssModule.VERSION)
			footer_html = footer_html.replace("{{author}}", KyssModule.AUTHOR)

		with open("data/html/index.html") as f:
			html = f.read()
		html = html.replace("{{header}}", header_html)
		html = html.replace("{{footer}}", footer_html)
		html = html.replace("{{main}}", zones_html["main"])
		html = html.replace("{{menu}}", zones_html["menu"])
		html = html.replace("{{popup}}", zones_html["popup"])
		html = html.replace("{{css}}", self.css)
		
		if KyssModule.base_url:
			html = html.replace("file:", KyssModule.base_url)

		KyssModule.window.load_html(html)

		self.log("Waiting for dom ready...")
		while not self.dom_ready:
			time.sleep(0.1)

		self.log("Dom ready !")
		self.hideE("popup")
		self._onDomReady()
		self.setupE("body", "style.backgroundImage", "\"url('{}/data/bg/{}.jpg')\"".format(KyssModule.base_url, random.choice([1, 2, 3, 4])))
		
		self.modules_threads = {}
		for module in KyssModule.modules:
			self.log("Starting module {}.setup()".format(module))
			
			#t = threading.Thread(target=KyssModule.modules[module].setup)
			#self.modules_threads[module] = t
			#t.start()
			KyssModule.modules[module].setup()

		self.log("Start Call Event Loop...")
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
				KyssModule.modules[name].call(callback, args)

	def call_OpenMenu(self):
		self.showE("menu")

	def call_SwitchMenu(self):
		self.switchE("menu")

	def call_OpenFolder(self, path):
		if platform.system() ==  "Darwin":
			subprocess.run(["open", "--", path])
		elif platform.system() == "Linux":
			subprocess.run(["xdg-open", path])
		else:
			subprocess.run(["explorer", str(Path(path))])
	
	def call_SetLang(self, lang):
		KyssModule.lang = lang
		self.reloadTranslations()
		self.exit()
		self.call_Refresh()

	def onLoaded(self):
		self.dom_ready = True
		KyssModule.window.loaded -= self.onLoaded
	
	def onClosing(self):
		self.setConfig("app", "size", "{}x{}".format(KyssModule.window.width, KyssModule.window.height))
		self.setConfig("app", "lang", KyssModule.lang)
		self.saveConfig()
	
	def onClosed(self):
		pass

	def start(self, params):
		min_width, min_height = params["webview_geometry"].split("x")
		size = self.getConfig("app", "size")
		if size:
			width, height = size.split("x")
		else:
			width, height = min_width, min_height
		
		width = round(float(width))
		height = round(float(height))
		min_width = round(float(min_width))
		min_height = round(float(min_height))

		self.log("Create WebView...")
		try:
			window = webview.create_window(params["name"], icon="data"+os.sep+"icon", js_api=self, width=width, height=height, min_size=(min_width, min_height))
		except:
			window = webview.create_window(params["name"], js_api=self, width=width, height=height, min_size=(min_width, min_height))

		self.initWebview(webview, window)
		messageThread = threading.Thread(target=self.printMessagesFromQueue)
		messageThread.start()
		self.loadModules()

		window.loaded += self.onLoaded
		window.closed += self.onClosed
		window.closing += self.onClosing

		if platform.system() == "Windows":
			webview.start(self.call_Refresh, http_server=True, gui=params["windows_gui"], debug=True)
		else:
			webview.start(self.call_Refresh, http_server=True, gui=params["linux_gui"], debug=True)
		self.stopModules()
		self.exit()
		self.log("Bye...")
		self.messagesQueue.put(("stop", "", "", "", ""))
