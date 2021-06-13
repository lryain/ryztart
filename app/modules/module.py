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

import io
import os
import sys
import re
import html
import json
import queue
import string
import locale
import codecs
import appdirs
import urllib3
import certifi
import chevron
import traceback
import configparser

from kyssUtils import KyssUtils

### Hack to show chevron undefined partials as untranslated sentences
def get_partial(name, partials_dict, module, partials_ext):
	"""Load a partial"""
	if ":" in name:
		module, name = name.split(":")

	try:
		# Maybe the partial is in the dictionary
		return partials_dict[module][name]
	except KeyError:
		return "{"+module+"."+name+"}"
	
chevron.renderer._get_partial = get_partial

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

	def hasSection(self, section):
		return self.config.has_section(section)

	def getSections(self):
		return self.config.sections()
	
	def reset(self):
		self.config = configparser.ConfigParser()

	def get(self, section, name="", default=None):
		if section in self.config.sections():
			if not name:
				return self.config[section]
			return self.config.get(section, name, fallback=default)
		return default
	
	def set(self, section, name, value):
		if not section in self.config:
			self.config[section] = {}
		self.config[section][name] = value
		return self
	
	def remove(self, section, name=None):
		if name == None:
			self.config.remove_section(section)
		else:
			self.config.remove_option(section, name)

	
	def save(self):
		print("Save {}".format(self.file), self.config)
		path = os.path.dirname(self.file)
		if not os.path.isdir(path):
			os.makedirs(path)
		with open(self.file, "w") as configfile:
			self.config.write(configfile)


class Module:
	modules = {}
	kyss = None
	config = None
	args = None
	window = None
	js_in_queue = []
	StopAsked = False
	translations = {}
	messagesQueue = queue.Queue()

	
	def setAppInfos(name, author, version):
		Module.APPNAME = name
		Module.AUTHOR = author
		Module.VERSION = version
	
	def _init(self):
		pass
	
	def __init__(self):
		self.id = "_".join(re.findall("[A-Z][^A-Z]*", type(self).__name__)).lower()
		self.k = KyssUtils(self.id)

		self.html_id = self.id
		self.links = {}
		self.tf = TemplateFormatter()
		self.http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED",  ca_certs=certifi.where())
		if Module.config == None:
			Module.config = ConfigIni(self._getConfigPath()+"/prefs.cfg")
		self.getTranslations(self.id)
		self._init()

	def t_cycle(self, text, render):
		result = int(render(text))
		if result % 2:
			return "odd"
		return "even"
	
	def infos(self):
		print("infos")
	
	def printMessagesFromQueue(self):
		self.k.log("Starting Messages Event Displayer")
		while True:
			scope, module, text, function = self.messagesQueue.get()
			if scope == "stop":
				break
			elif scope == "error":
				self.k.error(text, module, function)
			elif scope == "warning":
				self.k.warning(text, module, function)
			else:
				self.k.log(text, module, function)

### Config Management
	def _getConfigPath(self):
		path = appdirs.user_data_dir(Module.APPNAME, "", roaming=True)
		if not os.path.isdir(path):
			os.makedirs(path)
		return path
	
	def getConfig(self, section, name):
		return Module.config.get(section, name)
	
	def setConfig(self, section, name, value):
		Module.config.set(section, name, value)
	
	def saveConfig(self):
		Module.config.save()

	@staticmethod
	def setApp(app, webview):
		Module.app = app
		Module.kyss = app.kyss
		Module.webview = webview
	

	def getLang(self):
		lang = locale.getdefaultlocale()[0].split("_")[0]
		if Module.kyss and not lang in Module.kyss.langs:
			return Module.kyss.langs["default"]

		return lang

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

	def _(self, name):
		if ":" in name:
			module, name = name.split(":")
		else:
			module = self.id
		print(name, module,  self.translations)
		if module in self.translations and name in self.translations[module]:
			return self.translations[module][name]
		else:
			return "{"+module+"."+name+"}"
		
		
	def getTranslations(self, module):
		self.log("Loading i18n for module : {}".format(module))
		if not module in self.translations:
			tr_file = "data/i18n/{}/{}.data".format(self.getLang(), module)
			if os.path.isfile(tr_file):
				with open(tr_file) as f:
					self.translations[module] = json.loads(f.read())
					self.log("content : {}".format(self.translations[module]))
					return self.translations[module]
		else:
			return self.translations[module]
		return {}

	def getTemplateV2(self, name, values={}, partials={}):
		if ":" in name:
			module, name = name.split(":")
		else:
			module = self.id

		if name[0] == "/":
			filename = os.path.join("data", name[1:]+".html")
		else:
			filename = os.path.join("modules", module, name+".html")

		if os.path.isfile(filename):
			with open(filename) as f:
				template = f.read()
				if Module.base_url:
					template = template.replace("file:", Module.base_url)

				if partials == {}:
					partials = self.translations

				template = chevron.render(template, values, partials_dict=partials, partials_path=module)
				return template

		return "{} not found".format(filename)

	def templatize(self, dictionary, keys=None):
		final = []
		for name, values in dictionary.items():
			if name == "[ADD]": # Special code to add new stuff
				name = "ADD"
			item = {"_id_": name}
			i = 0
			if type(values) in (tuple, list):
				for value in values:
					if keys:
						if len(keys) > i:
							item[keys[i]] = value
					else:
						item["_v{}_".format(i)] = value
					i += 1
			else:
				item["_value_"] = values
			final.append(item)
		return final

	def esc(self, string):
		return string.replace("\\", "\\\\")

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
		
		if Module.base_url:
			js = js.replace("file:", Module.base_url)
		
		if self.StopAsked:
			return
		
		try:
			Module.window.evaluate_js(js)
		except Exception as e:
			self.error(e)
	
	def getModule(self, name):
		if name in Module.modules:
			return Module.modules[name]
		self.error("Module {} not found".format(name))
		self.log(Module.modules.keys())
		return None

	def getElements(self, search):
		return Module.window.get_elements(search)

	def getElementName(self, element):
		if element[0] == "#":
			return self.html_id + element[1:]
		return element

	def getE(self, name, value=""):
		e = Module.window.get_elements("#"+self.getElementName(name))
		if e:
			if value:
				if value in e[0]:
					return e[0][value]
				else:
					return ""
			return e[0]
		else:
			self.log("Dom Element not found : {}".format(name))
			return ()

	def setE(self, element, html):
		js = r"""let div = document.getElementById("%s")
		if (div != undefined) {
			div.innerHTML = "%s"
		}
		 """ % (self.getElementName(element), html.replace("\"", "\\\"").replace("\n", ""))
		self.eval(js)

	def setupE(self, element, param, value):
		js = r"""let div = document.getElementById("%s")
		if (div != undefined)
			div.%s = %s

		 """ % (self.getElementName(element), param, value)
		self.eval(js)

	def callE(self, element, call):
		js = r"""let div = document.getElementById("%s")
		if (div != undefined)
			div.%s
		else
			console.log("%s is undefined")

		 """ % (self.getElementName(element), call, self.getElementName(element))
		self.eval(js)


	def addToE(self, element, html):
		js = r"""let div = document.getElementById("%s")
		if (div != undefined)
			div.innerHTML += "%s"
		else
			console.log("is undefined")
		 """ % (self.getElementName(element), html.replace("\"", "\\\"").replace("\n", ""))
		self.eval(js)
	
	def prependToE(self, element, html):
		js = r"""let div = document.getElementById("%s")
		if (div != undefined) {
			div.innerHTML = "%s" + div.innerHTML
		}
		 """ % (self.getElementName(element), html.replace("\"", "\\\"").replace("\n", ""))
		self.eval(js)

	def showE(self, element):
		js = r"""let div = document.getElementById("%s")
		if (div != undefined) {
			if (div.getAttribute("data-display") != "")
				div.style.display = div.getAttribute("data-display")
			else
				div.style.removeProperty("display")
			
		}
		 """ % self.getElementName(element)
		self.eval(js)

	def hideE(self, element):
		js = r"""let div = document.getElementById("%s")
		if (div != undefined && div.style.display != "none") {
			div.setAttribute("data-display", div.style.display)
			div.style.display = "none"
		}
		 """ % self.getElementName(element)
		self.eval(js)

	def switchE(self, element):
		js = r"""let div = document.getElementById("%s")
		if (div != undefined) {
			if (div.style.display != "none") {
				div.setAttribute("data-display", div.style.display)
				div.style.display = "none"
			} else {
				if (div.getAttribute("data-display") != "")
					div.style.display = div.getAttribute("data-display")
				else
					div.style.display = "block"
			}
		}
		 """ % self.getElementName(element)
		self.eval(js)

	def showZone(self, zone):
		js = r"""let div = document.getElementById("%s-%s")
		if (div != undefined) {
			if (div.getAttribute("data-display") != "")
				div.style.display = div.getAttribute("data-display")
			else
				div.style.display = "block"
			
		}
		 """ % (zone, self.id)
		self.eval(js)

	def hideZone(self, zone):
		js = r"""let div = document.getElementById("%s-%s")
		if (div != undefined && div.style.display != "none") {
			div.setAttribute("data-display", div.style.display)
			div.style.display = "none"
		}
		 """ % (zone, self.id)
		self.eval(js)


	def setZone(self, zone, html):
		if zone != "popup-content":
			zone += "-" + self.id
		js = r"""let div = document.getElementById("%s")
		if (div != undefined) {
			div.innerHTML = "%s"
		}
		 """ % (zone, html.replace("\"", "\\\"").replace("\n", ""))
		self.eval(js)

	def addToZone(self, zone, html):
		if not html:
			return
		js = r"""let div = document.getElementById("%s-%s")
		if (div != undefined) {
			div.innerHTML += "%s"
		}
		 """ % (zone, self.id, html.replace("\"", "\\\"").replace("\n", ""))
		self.eval(js)

	def cleanZones(self, zone):
		js = r"""var elements = document.querySelectorAll('[id^=%s-]');
		elements.forEach(function(e) {
			e.innerHTML = ""
		});
		 """ % zone
		self.eval(js)


	def htmlEncode(self, text):
		return html.escape(text)

	def call_ClosePopup(self, args):
		self.hideE("popup")

	def openFileDialog(self, file_types, allow_multiple=False):
		return Module.window.create_file_dialog(self.webview.OPEN_DIALOG, allow_multiple=allow_multiple, file_types=file_types)

	def openFolderDialog(self):
		return Module.window.create_file_dialog(self.webview.FOLDER_DIALOG)

	def downloadFile(self, url, method="GET", callback=None):
		# Todo manage fails
		response = self.http.request(method, url, preload_content=False)
		if not response.status == 200:
			self.error("Downloading %s" % url)
			return None
		if callback:
			final = b""
			while True:
				data = response.read(131072)
				if not data:
					break
				callback(len(data))
				final += data
			response.release_conn()
			return final
		else:
			return response.read()

	def color(self, name):
		self.k.c(name)
	
	def log(self, text):
		self.messagesQueue.put(("log", self.id, text, traceback.format_stack()[-2].strip().split("\n")[0].split(" ")[-1]))
	
	def error(self, text):
		self.messagesQueue.put(("error", self.id, text, traceback.format_stack()[-2].strip().split("\n")[0].split(" ")[-1]))

	def warning(self, text):
		self.messagesQueue.put(("warning", self.id, text, traceback.format_stack()[-2].strip().split("\n")[0].split(" ")[-1]))

