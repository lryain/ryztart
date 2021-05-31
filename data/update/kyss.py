import os
import gc
import sys
import argparse
import platform
import threading
import subprocess
import configparser
from subprocess import PIPE, Popen

### Load SelfUpdater and progress bars
from self_updater import KyssUpdater, c

class KyssZenityProgress():
		def open(self):
			self.p = Popen(["zenity", "--progress", "--percentage=0", "--text=Updating..", "--auto-close=1", "--title=Kyss Self Updater"], stdin=PIPE, stdout=PIPE)
		
		def checkAvailability(self):
			result = subprocess.run(["zenity", "--help"], capture_output=True)
			return result.returncode == 0
		
		def setValue(self, value, message=""):
			self.p.stdin.write(('%d\n' % value).encode())
			self.p.stdin.write(('# %s\n' % message).encode())
			self.p.stdin.flush()
			print(c("green")+"{}%".format(value)+c("green"), message, c("reset"))
		
		def setLabel(self, text):
			self.setValue(50, text)
		
		def stopIn(self, timer=""):
			self.setValue(100)
			print("finished")

		def wait(self):
			self.p.wait()

class Kyss():
	
	# Each Kyss App can have an app.ini with list of parameters and packages to download
	def __init__(self):
		self.parser = argparse.ArgumentParser()
		self.config = configparser.ConfigParser()

		self.params = {}
		self.packages = {}

		try:
			self.config.read("data/app.ini")
		except Exception as e:
			print(c("magenta"), "No app.ini. Using default values")
		
		if self.config.has_section("kyss"):
			self.params = dict(self.config.items("kyss"))

		if self.config.has_section("langs"):
			self.langs = dict(self.config.items("langs"))

		if self.config.has_section("packages"):
			self.packages = dict(self.config.items("packages"))

		if self.config.has_section("packages-"+platform.system().lower()):
			for k,v in dict(self.config.items("packages-"+platform.system().lower())).items():
				if "/" in k:
					k = k.replace("/","[")+"]"
				self.packages[k] = v


		default_params = {"name": "My Kyss App", "author": "Me", "version_major": "0", "version_minor": "1",
			"windows_gui": "", "linux_gui": "qt", "webview_geometry": "1000x600", "branch": "master"}
		for n,v in default_params.items():
			if not n in self.params:
				self.params[n] = v
		
		self.parser.add_argument("--install", type=int, choices=[0, 1], help="start installation process if enabled", default=0)
		self.args = self.parser.parse_args()
	
	
	def setValue(self, value, message):
		print(c("green")+"{}%".format(value)+c("green"), message, c("reset"))
	
	def stopIn(self, timer):
		print("finished")

	def setLabel(self, text):
		pass

	def stopIn(self, delay=1000):
		pass
	
	def wait(self):
		pass
	
	def createProgressBar(self):
		# First, try TK
		try:
			import modules.installer.window as InstallerWindow
		except Exception as e:
			print(c("yellow"), "No TK: ", e)
			self.window = None
			# Second try with Zenity (Windows and Linux only)
			progressBar = KyssZenityProgress()
			if progressBar.checkAvailability():
				progressBar.open()
				return progressBar
			# Finaly use self
			return self
		else:
			self.window = InstallerWindow.KyssTkWindow(self.params)
			self.window.create()
			print(c("cyan"), "Using TK progress bar")
			return self.window.createProgressBar()

	def doSelfUpdate(self):
		updater = KyssUpdater(self.params, self.progress)
		updater.run(self)
		print(c("cyan"), "-=== INIT MAIN MODULE", c("reset"))
		try:
			from args_parser import KyssArgsParser
			from module import Module

			Module.setAppInfos(self.params["name"], self.params["author"], self.params["version_major"]+"."+self.params["version_minor"])
			Module.mainThread = threading.currentThread()
			Module.args = KyssArgsParser().parse(self.parser)
		except Exception as e:
			print(c("yellow"), "Can't init module: ", e)
			self.progress.setValue(99, "Please restart {}".format(self.params["name"]))
			return
		
		from modules.installer.installer import KyssInstaller
		installer = KyssInstaller()
		
		if self.window and self.args.install == 1:
			print(c("cyan"), "-=== START INSTALLATION", c("reset"))
			self.window.startInstallation(lambda progress, install_dir : installer.install(self.packages, self.progress, install_dir))
		#elif self.window:
		#	self.window.quit()
		else:
			print(c("cyan"), "-=== CHECK INSTALLATION", c("reset"))
			installer.check(self.packages, self.progress, os.getcwd()) 
			
			
	def startSelfUpdate(self):
		if self.window:
			self.window.after(100, lambda: self.doSelfUpdate())
			self.window.mainloop()
		else:
			self.doSelfUpdate()

	def startWebApp(self):
		import webview
		from app import App

		if self.window:
			self.window.quit()
		
		app = App()
		min_width, min_height = self.params["webview_geometry"].split("x")
		size = app.getConfig("app", "size")
		if size:
			width, height = size.split("x")
		else:
			width, height = min_width, min_height
		
		
		try:
			window = webview.create_window(self.params["name"], icon="data/icon", js_api=app, width=int(width), height=int(height), min_size=(int(min_width), int(min_height)))
		except:
			window = webview.create_window(self.params["name"], js_api=app, width=int(width), height=int(height), min_size=(int(min_width), int(min_height)))

		app.initWebview(webview, window, self)
		app.loadModules()

		window.loaded += app.onLoaded
		window.closed += app.onClosed
		window.closing += app.onClosing

		if platform.system() == "Windows":
			webview.start(app.call_Refresh, http_server=True, gui=self.params["windows_gui"], debug=True)
		else:
			webview.start(app.call_Refresh, http_server=True, gui=self.params["linux_gui"], debug=True)
		app.stopModules()
		app.exit()
		print(c("red"), "Bye...")

	def start(self):
		print(c("cyan"), "-=== CREATE PROGRESS BAR", c("reset"))
		self.progress = self.createProgressBar()
		
		print(c("cyan"), "-=== SELF UPDATE AND CHECK INSTALL", c("reset"))
		self.startSelfUpdate() # Only usefull if TK are available

		print(c("cyan"), "-=== START WEBVIEW APP", c("reset"))
		self.startWebApp()