import os
import gc
import sys
import logging
import datetime
import platform
import argparse
import colorama
import threading
import traceback
import configparser

from subprocess import Popen, PIPE
from urllib import parse, request



### Exception Handler. Pretty print and send report
class KyssExceptionHanlder:
	
	def __init__(self):
		config = configparser.ConfigParser()
		try:
			config.read("data/app.ini")
			self.report_errors = config.get("kyss", "report_errors")
		except Exception as e:
			print("No app.ini, no report")
			self.report_errors = ""
			
	
	def run(self, exc_type, exc_value, exc_traceback):
		if issubclass(exc_type, KeyboardInterrupt):
			sys.__excepthook__(exc_type, exc_value, exc_traceback)
			return
		
		infos = traceback.format_exception(exc_type, exc_value, exc_traceback)
		print("\033[35m=== ERROR: Kyss exception log ===\n\033[37m{}\n\033[33m{}\033[32m".format(datetime.datetime.now(), infos[-1]), end="")
		for info in infos[1:-1]:
			print(info, end="")
		print("\033[35m=================================\033[39m")

		with open("errors.log", "a+") as f:
			f.write(("="*72)+"\n{}\n{}\n".format(datetime.datetime.now(), infos[-1]))
			for info in infos[1:-1]:
				f.write(info)
		
		if self.report_errors:
			params = parse.urlencode({"date": datetime.datetime.utcnow(), "error": "".join(infos[1:])})
			headers = {"Content-type": "application/x-www-form-urlencoded", "Accept": "text/plain"}
			req = request.Request(self.report_errors, params.encode("utf-8"), headers)
			response = request.urlopen(req)

sys.excepthook = KyssExceptionHanlder().run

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


### Init console outpot in color (needed for windows)
colorama.init()

### Load SelfUpdater and progress bars
from self_updater import KyssZenityProgress, KyssPrintProgress, KyssUpdater, c



### START ###
def startKyssApp(parser):
	parser.add_argument("--install", type=int, choices=[0, 1], help="start installation process if enabled", default=0)
	args = parser.parse_args()
	return args


# Each Kyss App can have an app.ini with list of parameters and packages to download
def readKyssConfig(config):
	params = {}
	packages = {}

	try:
		config.read("data/app.ini")
	except Exception as e:
		print(c("magenta"), "No app.ini. Using default values")
	
	if config.has_section("kyss"):
		params = dict(config.items("kyss"))

	if config.has_section("packages"):
		packages = dict(config.items("packages"))

	if config.has_section("packages-"+platform.system().lower()):
		for k,v in dict(config.items("packages-"+platform.system().lower())).items():
			if "/" in k:
				k = k.replace("/","[")+"]"
			packages[k] = v


	default_params = {"name": "My Kyss App", "author": "Me", "version_major": "0", "version_minor": "1",
		"windows_gui": "cef", "linux_gui": "qt", "webview_geometry": "1024x780", "branch": "master"}
	for n,v in default_params.items():
		if not n in params:
			params[n] = v
	return params, packages


def createTkWindow(params):
	try:
		import modules.installer.window as InstallerWindow
	except Exception as e:
		print(e)
		return None

	return InstallerWindow.KyssTkWindow(params)


def waitAndCloseTkWindow(window):
	if window:
		window.mainloop()
		window.quit()
		window = None
		gc.collect()


# Each system can use a different progressbar to display status of self update and installation. The code below try to found the best
def getReadyProgressBar(window, params):
	
	# First, try to use TKinter from window param. Default in Linux. Optionnal in windows
	if window:
		window.create()
		print("Using TK progress bar")
		return window.createProgressBar()
	
	# Second check if Zenity are available
	window = KyssZenityProgress()
	if window.checkAvailability():
		print("Using Zenity progress bar")
		window.open()
		return window
	
	# Finaly, last option are a simple print()
	print("Using Print() progress bar")
	return KyssPrintProgress()


def selfUpdate(params, progress):
	updater = KyssUpdater(params, progress)
	updater.run()


def initMainModule(params, parser):
	from args_parser import KyssArgsParser
	from module import Module

	Module.setAppInfos(params["name"], params["author"], params["version_major"]+"."+params["version_minor"])
	Module.mainThread = threading.currentThread()
	Module.args = KyssArgsParser().parse(parser)


def selfUpdateAndCheckInstall(params, parser, progress, packages, window=None):
	print(c("cyan"), "-=== UPDATE", c("reset"))
	selfUpdate(params, progress)

	# Reload installer, maybe has been self updated 
	from importlib import reload
	import modules.installer.installer as installer
	installer = reload(installer)

	print(c("cyan"), "-=== INIT MAIN MODULE", c("reset"))
	try:
		initMainModule(params, parser)
	except:
		progress.setValue(99, "Please restart {}".format(params["name"]))
		progress.wait()
		sys.exit(0)
	installer = installer.KyssInstaller()

	# Use the internal Kyss installer
	if window and args.install == 1:
		print(c("cyan"), "-=== START INSTALLATION", c("reset"))
		window.startInstallation(lambda progress, install_dir:installer.install(packages, progress, install_dir))
		return

	installer.check(packages, progress, os.getcwd())


def startWebApp(params):
	import webview
	from app import App

	app = App()
	width, height = params["webview_geometry"].split("x")
	try:
		window = webview.create_window(params["name"], icon="data/icon", js_api=app, width=int(width), height=int(height))
	except:
		window = webview.create_window(params["name"], js_api=app, width=int(width), height=int(height))

	app.initWebview(webview, window)
	app.loadModules()

	window.loaded += app.onLoaded
	window.closed += app.onClosed
	window.closing += app.onClosing

	if platform.system() == "Windows":
		#CEF gui need an http_server to serve local files
		webview.start(app.call_Refresh, http_server=True, gui=params["windows_gui"], debug=True)
	else:
		webview.start(app.call_Refresh, http_server=True, gui=params["linux_gui"], debug=True)
	app.stopModules()
	app.exit()
	print("Bye...")


if __name__ == "__main__":
	parser = argparse.ArgumentParser()
	config = configparser.ConfigParser()
	params, packages = readKyssConfig(config)
	
	print(c("cyan"), "-=== START KYSS SYSTEM", c("reset"))
	args = startKyssApp(parser)
	
	print(c("cyan"), "-=== CREATE PROGRESS BAR", c("reset"))
	window = createTkWindow(params) # May return None if Tk not installed
	progress = getReadyProgressBar(window, params)
	
	print(c("cyan"), "-=== SELF UPDATE AND CHECK INSTALL", c("reset"))
	if window:
		window.after(100, lambda: selfUpdateAndCheckInstall(params, parser, progress, packages, window))
		waitAndCloseTkWindow(window)
	else:
		selfUpdateAndCheckInstall(params, parser, progress, packages)
	
	print(c("cyan"), "-=== START WEBVIEW APP", c("reset"))
	startWebApp(params)