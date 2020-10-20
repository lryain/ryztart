import os
import time
import threading
import queue
from module import Module

class App(Module):
	dom_ready = False

	def toggleFullscreen(self, param):
		webview.windows[0].toggle_fullscreen()

	def exit(self):
		print("EXIT")
		self.threadQueue.put(("STOP","","", False))
		#for name, module in self.modules_threads.items():
		#	module.join()
	#	Module.window.destroy()

	def _init(self):
		self.threadQueue = queue.Queue()

	def call_Refresh(self, args=""):
		contents = {"header": {}, "main": {}, "popup": {}, "footer": {}}

		css = ""
		for name, module in Module.modules.items():
			self.log("Setup HTML for %s" % name)
			css_module = self.modules[name].getCssFile()
			if css_module:
				css += "<link href=\"%s\" rel=\"stylesheet\">\n" % self.modules[name].getCssFile()
			zones = module.getUsedZones()
			self.log("	"+", ".join(zones))
			for zone in contents:
				if zone in zones:
					zone_prio = zones[zone]
					if not zone_prio in contents[zone]:
						contents[zone][zone_prio] = []
					contents[zone][zone_prio].append("<div class=\"zone\" id=\"{}-{}\"></div>".format(zone, name))

		zones_html = {}
		for zone in contents:
			zones_html[zone] = ""
			sorted_zones = sorted(contents[zone])
			for s_zone in sorted_zones:
				htmls = contents[zone][s_zone]
				for html in htmls:
					zones_html[zone] += html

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
		html = html.replace("{{popup}}", zones_html["popup"])
		html = html.replace("{{css}}", css)
	
		Module.window.load_html(html)
		print("Waiting for dom ready...")
		while not self.dom_ready:
			time.sleep(0.1)

		print("Dom ready !")
		self.hideE("popup")
		self._onDomReady()

		self.modules_threads = {}
		for module in Module.modules:
			print("Start setup {}...".format(module))
			t = threading.Thread(target=Module.modules[module].setup)
			self.modules_threads[module] = t
			t.start()
		
		print("Waiting...")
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

	def call_OpenInBrowser(self, args=""):
		print("ooo")
		with open("preview_debug.html", "w") as f:
			f.write(self.getE("html")["innerHTML"])
		# LINUX
		os.system("xdg-open file://"+os.getcwd()+"/preview_debug.html")

	def onLoaded(self):
		print("Dom Ready")
		self.dom_ready = True
		Module.window.loaded -= self.onLoaded
	
	def onClosing(self):
		print("Closing-----------------------------------------------------------------------------")
		Module.StopAsked = True
		Module.modules["api"].stopModules()
		#self.exit()
	
	def onClosed(self):
		print("Closed")
		Module.StopAsked = True
		Module.modules["api"].stopModules()
		#self.exit()

instance = 	App()
