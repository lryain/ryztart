import os, sys
import traceback
import configparser
import string
import appdirs
import urllib3
import certifi

class TemplateFormatter(string.Formatter):
	def format_field(self, value, spec):
		if spec.startswith("repeat:"):
			template = spec.partition(":")[-1]
			if type(value) is dict:
				return ''.join([template.format(name=name, item=item) for name, item in value.items()])
			else:
				return ''.join([template.format(item=item) for item in value])
		elif spec == "call":
			return value()
		elif spec.startswith("if:"):
			if value:
				return spec.partition(":")[-1]
			return ""
		elif spec.startswith("ifnot:"):
			if not value:
				return spec.partition(":")[-1]
			return ""
		else:
			return super(TemplateFormatter, self).format_field(value, spec)

class Module:
	modules = {}
	config = None
	args = None
	window = None
	js_in_queue = []
	StopAsked = False

	
	def setAppInfos(name, author, version):
		Module.APPNAME = name
		Module.AUTHOR = author
		Module.VERSION = version
	
	def _init(self):
		pass
	
	def __init__(self):
		self.id = type(self).__name__
		self.links = {}
		self.tf = TemplateFormatter()
		self._init()

		self.http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED",  ca_certs=certifi.where())
		if Module.config == None:
			print("Reading %s..." % (self._getConfigPath()+"/prefs.cfg"))
			Module.config = configparser.ConfigParser()
			Module.config.read(self._getConfigPath()+"/prefs.cfg")
			print(Module.config.sections())

		
	def infos(self):
		print("infos")

### Config Management
	def _getConfigPath(self):
		path = appdirs.user_data_dir(Module.APPNAME, Module.AUTHOR, roaming=True)
		if not os.path.isdir(path):
			os.makedirs(path)
		return path
	
	def getConfig(self, section, name):
		if section in Module.config and name in Module.config[section]:
			return Module.config[section][name]
		return None
	
	def setConfig(self, section, name, value):
		if not section in Module.config:
			Module.config[section] = {}
		Module.config[section][name] = value
		return self
	
	def saveConfig(self):
		with open(self._getConfigPath()+"/prefs.cfg", "w") as configfile:
			Module.config.write(configfile)

	def setApp(self, app, webview):
		self.app = app
		self.webview = webview

	def setup(self):
		pass

	def _stop(self):
		pass

	def stop(self):
		self.StopAsked = True
		self._stop()

	def call(self, method, args=""):
		func = getattr(Module.modules[self.id], "call_"+method, None)
		if func:
			try:
				func(args)
				self.triggerLinks(method, args)
			except Exception as e:
				self.error(e)
		else:
			print("ERROR: no method call_%s in module %s found" % (method, self.id))


	def getTemplate(self, name, **values):
		if ":" in name:
			module, name = name.split(":")
		else:
			module = self.id

		if os.path.isfile("modules/"+module+"/"+name+".html"):
			with open("modules/"+module+"/"+name+".html") as f:
				template = f.read()
				return self.tf.format(template, **values)
		return ""

	def getUsedZones(self):
		return ()

	def link(self, module, method, args=""):
		if not module in Module.modules:
			return
		module = Module.modules[module]
		if not method in module.links:
			module.links[method] = {}
		module.links[method][self.id] = args

	def triggerLinks(self, method, args=""):
		if not method in self.links:
			return
		for module, m_args in self.links[method].items():
			if m_args == None:
				m_args = args 
			func = getattr(Module.modules[module], "call_"+method, None)
			if func:
				func(m_args)

	def getCssFile(self):
		css_file = os.path.abspath(os.path.join("modules", self.id, "main.css"))
		if os.path.isfile(css_file):
			return "modules/%s/main.css" % self.id

	def _onDomReady(self):
		for js in Module.js_in_queue:
			print(js)
			self.eval(js)
		Module.js_in_queue = []

	def newThread(self, name, callback, args):
		self.module["app"].threadQueue.put((name, callback, args,))

	def eval(self, js):
		if not Module.window:
			self.log("Queuing...")
			Module.js_in_queue.append(js)
			return
		
		if self.StopAsked:
			print("NO EVAL")
			return
		
		try:
			print("EVAK JS")
			Module.window.evaluate_js(js)
		except Exception as e:
			pass
			#self.error(e)
		

	def getE(self, name):
		e = Module.window.get_elements(name)
		if e:
			return e[0]
		else:
			self.log("Dom Element not found : %s" % name)
			return ()

	def setE(self, element, html):
		js = r"""let div = document.getElementById("%s")
		if (div != undefined) {
			div.innerHTML = "%s"
		}
		 """ % (element, html.replace("\"", "\\\"").replace("\n", ""))
		self.eval(js)
		

	def showE(self, element):
		js = r"""let div = document.getElementById("%s")
		if (div != undefined) {
			div.style.display = "block"
		}
		 """ % element
		self.eval(js)

	def hideE(self, element):
		js = r"""let div = document.getElementById("%s")
		if (div != undefined) {
			div.style.display = "none"
		}
		 """ % element
		self.eval(js)
		
	def setHtml(self, zone, html):
		js = r"""let div = document.getElementById("%s-%s")
		console.log(div)
		if (div != undefined) {
			div.innerHTML = "%s"
		}
		 """ % (zone, self.id, html.replace("\"", "\\\"").replace("\n", ""))
		self.eval(js)

	def addHtml(self, zone, html):
		if not html:
			return
		js = r"""let div = document.getElementById("%s-%s")
		if (div != undefined) {
			div.innerHTML += "%s"
		}
		 """ % (zone, self.id, html.replace("\"", "\\\"").replace("\n", ""))
		self.eval(js)

	def downloadFile(self, url, method="GET"):
		# Todo manage fails
		response = self.http.request(method, url, preload_content=False)
		if not response.status == 200:
			self.error("Downloading %s" % url)
			return None;
		return response.read()
	

	def log(self, text):
		print("[%s:%s]" % (self.id, traceback.format_stack()[-2].strip().split("\n")[0].split(" ")[-1]), text)
	
	def error(self, text):
		print("ERROR: [%s:%s]" % (self.id, traceback.format_stack()[-2].strip().split("\n")[0].split(" ")[-1]), text, "\n"+"-"*72+"\n"+traceback.format_exc()+"-"*72)

	def warning(self, text):
		print("WARN: [%s:%s]" % (self.id, traceback.format_stack()[-2].strip().split("\n")[0].split(" ")[-1]), text)

