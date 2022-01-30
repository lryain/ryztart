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
import glob
import shutil
import platform
import importlib
import subprocess
import configparser

from subprocess import Popen, PIPE
from contextlib import redirect_stdout
from kyssPrintProgress import KyssPrintProgress

python_version = "{}.{}".format(sys.version_info.major, sys.version_info.minor)

KYSS_VERSION=53

# Clear logs
#open(".."+os.sep+"stdout.log", "w")
#open(".."+os.sep+"stderr.log", "w")

try:
	from kyssException import KyssExceptionHandler
	sys.excepthook = KyssExceptionHandler().run
except:
	print("Error on kyssException")

class Kyss:
	kyssModule = None
	
	def __init__(self, argparser):
		self.argparser = argparser
		self.stdout_write = sys.stdout.write
		self.stderr_write = sys.stderr.write
		sys.stdout.write = lambda x: self.redirect_stdout(x)
		sys.stderr.write = lambda x: self.redirect_stderr(x)
		
	def redirect_stdout(self, log):
		#with open(".."+os.sep+"stdout.log","w+") as stdout:
	#		stdout.write(log)
		self.stdout_write(log)

	def redirect_stderr(self, log):
		#with open(".."+os.sep+"stderr.log","w+") as stderr:
		#	stderr.write(log)
		self.stderr_write(log)

	def init(self, local_updater_count):
		### Build a nice sys.path
		if os.path.isdir("python"):
			# It's an installation. Clean the sys.path. Only childs path or current dir can be used
			sys_path = []
			for path in sys.path:
				if path[:len(os.getcwd())] == os.getcwd():
					sys_path.append(path)
			sys.path = sys_path
		sys.path.append(os.getcwd())
		sys.path.append(os.getcwd()+os.path.sep+"modules")

		from kyssUtils import KyssUtils
		k = KyssUtils()
	
		### Read the config of user
		user_config = configparser.ConfigParser()
		try:
			user_config.read(".."+os.sep+"app.ini")
		except Exception as e:
			print(c("magenta"), "Bad user app.ini")
		else:
			k.log("Parsed user app.ini")
			
		if "kyss" in user_config.sections():
			self.params = dict(user_config.items("kyss"))
		else:
			self.params = {}

		### Read the config of app
		self.config = configparser.ConfigParser()
		try:
			self.config.read("data"+os.sep+"app.ini")
		except Exception as e:
			print(c("magenta"), "Bad data"+os.sep+"app.ini")
		else:
			k.log("Parsed app app.ini")

		app_params = dict(self.config.items("kyss"))

		for n,v in app_params.items():
			if not n in self.params:
				self.params[n] = v

		default_params = {"name": "My Kyss App", "author": "Me", "version_major": "0", "version_minor": "1",
			"windows_gui": "cef", "linux_gui": "qt", "webview_geometry": "1000x600", "branch": "master"}
		for n,v in default_params.items():
			if not n in self.params:
				self.params[n] = v
		
		self.argparser.add_argument("-e", help="path of ryztart executable", default="")
		self.argparser.add_argument("-i", "--install", type=int, choices=[0, 1], help="start installation process if enabled", default=0)
		self.argparser.add_argument("-l", "--lang", choices=["en", "fr", "de", "es", "ru"], help="select lang", default="")
		self.args = self.argparser.parse_args()

		self.initModule(local_updater_count)

	def initModule(self, local_updater_count):
		if "kyssModule" in sys.modules:
			del sys.modules["kyssModule"]

		from kyssModule import KyssModule
		from kyssUtils import KyssUtils
		k = KyssUtils()
		
		k.log("Init Module with app infos")
		try:
			KyssModule.setKyss(self)
		except:
			pass
		KyssModule.setAppInfos(self.params["name"], self.params["author"], self.params["version_major"]+"."+self.params["version_minor"])

		try:
			KyssModule.langs = dict(self.config.items("langs"))
		except AttributeError:
			KyssModule.langs = {"en" : "🇬🇧|"}

		self.langs = KyssModule.langs
		if self.args.lang:
			KyssModule.lang = self.args.lang
		else:
			if local_updater_count and local_updater_count < 52:
				KyssModule.lang = "en"
			else:
				KyssModule.getLang()

		KyssModule.args = self.args

	def update(self):
		from kyssInstaller import KyssInstaller
		installer = KyssInstaller()
		
		from kyssUtils import KyssUtils
		k = KyssUtils()

		if self.config.has_section("packages"):
			packages = dict(self.config.items("packages"))
			if self.config.has_section("packages-"+platform.system().lower()):
				for key,val in dict(self.config.items("packages-"+platform.system().lower())).items():
					if "/" in key:
						key = key.replace("/","[")+"]"
					packages[key] = val

		if self.args.install == 1 and platform.system() == "Linux":
			from kyssInstallerLinux import KyssInstallerLinux
			kil = KyssInstallerLinux(self.params)
			kil.create()
			print(k.c("cyan"), "-=== START INSTALLATION", k.c("reset"))
			kil.startInstallation(lambda progress, install_dir : installer.install(progress, install_dir))
			print(k.c("green"), " INSTALLATION DONE ===-", k.c("reset"))
			os.chdir(kil.install_dir+os.sep+"app")
		self.params["install"] = self.args.install == 1

		from kyssSelfUpdate import KyssSelfUpdate
		ksu = KyssSelfUpdate()

		if os.path.isdir(".."+os.sep+".git"):
			k.log("DEV MODE : NO SELF PATCH")
			ksu.updateI18n(self)
		else:
			install_dir = os.path.abspath(os.getcwd()+os.sep+"..")
			print(k.c("cyan"), "-=== CHECK INSTALLATION at {} ===-".format(install_dir), k.c("reset"))
			import kyssTkProgress
			if kyssTkProgress.tkAvailable:
				KyssProgress = kyssTkProgress.KyssTkProgress
			else:
				import kyssZenityProgress
				if kyssZenityProgress.zenityAvailable:
					KyssProgress = kyssZenityProgress.KyssZenityProgress
				else:
					KyssProgress = KyssPrintProgress
			try:
				KyssProgress(lambda progress, params: ksu.run(progress, params, packages, installer, install_dir), self.params)
			except Exception as e:
				k.error("{}".format(e))
				KyssPrintProgress(lambda progress, params: ksu.run(progress, params, packages, installer, install_dir), self.params, k)
			k.log("Check finished")

		if self.args.install == 1 and platform.system() == "Linux":
			os.chdir(kil.install_dir)
			k.log("Installing QT5 xcb required libs")
			# Libs required by QT5
			files = glob.iglob(os.path.join("python", "usr", "lib", "libxcb-*"))
			dst = os.path.join("python", "opt", "python"+python_version, "lib", "python"+python_version, "site-packages", "PyQt5", "Qt5", "lib")
			for xcblib in files:
				if os.path.isfile(xcblib):
					k.log("Copy "+xcblib+"...")
					shutil.copy2(xcblib, dst)
			k.log("Restarting Ryztart...")
			os.execv("./ryztart", ["ryztart"])
			os._exit(1)

	def start(self):
		#importlib.reload(kyssModule)
		#from kyssModule import KyssModule
		self.initModule(0)
		
		import kyssApp
		kapp = kyssApp.kyssApp()
		kapp.start(self.params)
