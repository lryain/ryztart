import os, sys
import traceback
import configparser
import string
import appdirs
import urllib3
import certifi
import codecs
import chevron
import html

class TemplateFormatter(string.Formatter):
	def format_field(self, value, spec):
		if spec.startswith("repeat:"):
			template = spec.partition(":")[-1]
			return ''.join([template.format(name=name, item=item) for name, item in value.items()])
		elif spec == "call":
			return value()
		elif spec.startswith("cycle:"):
			if value % 2:
				return spec.partition(":")[3]
			return spec.partition(":")[2]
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

class ConfigIni:
	
	def __init__(self, filename):
		self.file = filename
		self.config = configparser.ConfigParser()
		self.refresh()
	
	def refresh(self):
		if os.path.isfile(self.file):
			try:
				self.config.read(self.file)
			except Exception as e:
				print("ERROR: ini file {} contains errors:".format(self.file))
				print(e)
				print("-"*40)

	def getSections(self):
		return self.config.sections()
	
	def reset(self):
		self.config = configparser.ConfigParser()

	def get(self, section, name="", default=None):
		if section in self.config:
			if not name:
				return self.config[section]
			if name in self.config[section]:
				return self.config[section][name]
		return default
	
	def set(self, section, name, value):
		if not section in self.config:
			self.config[section] = {}
		self.config[section][name] = value.replace("\\", "\\\\")
		return self
	
	def save(self):
		print("Save {}".format(self.file))
		path = os.path.dirname(self.file)
		if not os.path.isdir(path):
			os.makedirs(path)
		with open(self.file, "w") as configfile:
			self.config.write(configfile)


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
		self.id = type(self).__name__.lower()
		self.links = {}
		self.tf = TemplateFormatter()
		self._init()

		self.http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED",  ca_certs=certifi.where())
		if Module.config == None:
			print("Reading {}...".format((self._getConfigPath()+"/prefs.cfg")))
			Module.config = ConfigIni(self._getConfigPath()+"/prefs.cfg")


	def t_cycle(self, text, render):
		result = int(render(text))
		if result % 2:
			return "odd"
		return "even"
	
	def infos(self):
		print("infos")

### Config Management
	def _getConfigPath(self):
		path = appdirs.user_data_dir(Module.APPNAME, Module.AUTHOR, roaming=True)
		if not os.path.isdir(path):
			os.makedirs(path)
		return path
	
	def getConfig(self, section, name):
		return Module.config.get(section, name)
	
	def setConfig(self, section, name, value):
		Module.config.set(section, name, value)
	
	def saveConfig(self):
		Module.config.save()

	def setApp(self, app, webview):
		self.app = app
		Module.webview = webview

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
			print("ERROR: no method call_{} in module {} found".format(method, self.id))


	def getTemplate(self, name, **values):
		if ":" in name:
			module, name = name.split(":")
		else:
			module = self.id
			
		filename = "modules/"+module+"/"+name+".html"

		if os.path.isfile(filename):
			with open(filename) as f:
				template = f.read()
				return self.tf.format(template, **values)
		return "{} not found".format(filename)
	
	def getTemplateV2(self, name, values):
		if ":" in name:
			module, name = name.split(":")
		else:
			module = self.id
			
		filename = "modules/"+module+"/"+name+".html"

		if os.path.isfile(filename):
			with open(filename) as f:
				template = f.read()
				return chevron.render(template, values)
		return "{} not found".format(filename)

	def templatize(self, dictionary, keys=None):
		final = []
		for name, values in dictionary.items():
			if name == "[ADD]": # Special code to add new stuff
				name = "ADD"
			item = {"_id_": name}
			i = 0
			print(type(values))
			if type(values) in (tuple, list):
				for value in values:
					if keys:
						item[keys[i]] = value
					else:
						item["_v{}_".format(i)] = value
					i += 1
			else:
				item["_value_"] = values
			final.append(item)
		return final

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
			return "modules/{}/main.css".format(self.id)

	def _onDomReady(self):
		for js in Module.js_in_queue:
			print(js)
			self.eval(js)
		Module.js_in_queue = []

	def newThread(self, name, callback, args):
		self.module["app"].threadQueue.put((name, callback, args, True,))
	
	def newCall(self, name, callback, args):
		self.module["app"].threadQueue.put((name, callback, args, False,))

	def eval(self, js):
		if not Module.window:
			self.log("Queuing...")
			Module.js_in_queue.append(js)
			return
		
		if self.StopAsked:
			return
		
		try:
			Module.window.evaluate_js(js)
		except Exception as e:
			pass
			#self.error(e)
	
	def getModule(self, name):
		if name in Module.modules:
			return Module.modules[name]
		return None

	def getElements(self, search):
		return Module.window.get_elements(search)


	def getE(self, name):
		e = Module.window.get_elements("#"+name)
		if e:
			return e[0]
		else:
			self.log("Dom Element not found : {}".format(name))
			return ()

	def setE(self, element, html):
		js = r"""let div = document.getElementById("%s")
		if (div != undefined) {
			div.innerHTML = "%s"
		}
		 """ % (element, html.replace("\"", "\\\"").replace("\n", ""))
		self.eval(js)

	def setupE(self, element, param, value):
		js = r"""let div = document.getElementById("%s")
		if (div != undefined) {
			div.%s = %s
		}
		 """ % (element, param, value)
		self.eval(js)

	def addToE(self, element, html):
		js = r"""let div = document.getElementById("%s")
		if (div != undefined) {
			div.innerHTML += "%s"
		}
		 """ % (element, html.replace("\"", "\\\"").replace("\n", ""))
		self.eval(js)

	def showE(self, element):
		js = r"""let div = document.getElementById("%s")
		if (div != undefined) {
			if (div.getAttribute("data-display") != "")
				div.style.display = div.getAttribute("data-display")
			else
				div.style.display = "block"
			
		}
		 """ % element
		self.eval(js)

	def hideE(self, element):
		js = r"""let div = document.getElementById("%s")
		if (div != undefined && div.style.display != "none") {
			div.setAttribute("data-display", div.style.display)
			div.style.display = "none"
		}
		 """ % element
		self.eval(js)
		
	def setHtml(self, zone, html):
		if zone != "popup-content":
			zone += "-" + self.id
		js = r"""let div = document.getElementById("%s")
		console.log(div)
		if (div != undefined) {
			div.innerHTML = "%s"
		}
		 """ % (zone, html.replace("\"", "\\\"").replace("\n", ""))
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

	def htmlEncode(self, text):
		return html.escape(text)

	def call_ClosePopup(self, args):
		self.hideE("popup")

	def openFileDialog(self, file_types, allow_multiple=False):
		return Module.window.create_file_dialog(self.webview.OPEN_DIALOG, allow_multiple=allow_multiple, file_types=file_types)

	def openFolderDialog(self):
		return Module.window.create_file_dialog(self.webview.FOLDER_DIALOG)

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

