import os
import gc
import sys
import time
import platform
import argparse
import colorama
import threading
import traceback
import configparser

from subprocess import Popen, PIPE


if os.path.isdir("python"):
	# It's an installation. Clean the sys.path. Only childs path or current dir can be used
	sys_path = []
	sys.path.append(os.getcwd())
	for path in sys.path:
		if path[:len(os.getcwd())] == os.getcwd():
			sys_path.append(path)
	sys.path = sys_path

colorama.init()
from self_updater import SelfUpdater

def _c(name):
	codes = {"red": "31", "green": "32", "yellow": "33", "blue": "34", "magenta": "35", "cyan": "36", "white": "37", "reset": "39"}
	return "\033["+codes[name]+"m"

def _initModules(params):
	from module import Module
	from args_parser import ArgsParser
	from installer import Installer
		
	Module.setAppInfos(params["name"], params["author"], params["version_major"]+"."+params["version_minor"])
	Module.mainThread = threading.currentThread()
	Module.args = ArgsParser().parse(parser)
	return Installer()

def _getwindow(params):
	from installer import InstallerWindow
	window = InstallerWindow(params)
	return window

if __name__ == "__main__":
	config = configparser.ConfigParser()
	try:
		config.read("app.ini")
		params = dict(config.items("config"))
		packages = dict(config.items("packages"))
	except Exception as e:
		print(e, _c("magenta")+"".join(traceback.format_tb(e.__traceback__)), _c("reset"))
		params = {}
		packages = {}

	default_params = {"name": "My App", "author": "Me", "version_major": "0", "version_minor": "1",
		"windows_gui": "cef", "linux_gui": "qt", "width": "1024", "height": "780"}
	for n,v in default_params.items():
		if not n in params:
			params[n] = v

	sys.path.append(os.getcwd()+os.path.sep+"modules")
	print("-= START =-")

	parser = argparse.ArgumentParser()
	parser.add_argument("--install", type=int, choices=[0, 1], help="start installation process if enabled", default=0)
	args = parser.parse_args()

	try:
		installer = _initModules(params)
		window = _getwindow(params)
		window.create()
		progress = window.createProgressBar()

	except Exception as e:
		# If something wrong happens, use a simple print

		print(_c("red")+"Error loading ui. Reason:", e)
		print(_c("magenta")+"".join(traceback.format_tb(e.__traceback__)), _c("reset"))

		window = None
		
		class WinPrintProgress():
			
			def __init__(self):
				self.p = Popen(["zenity", "--progress", "--percentage=0", "--text='Update'", "--auto-close=1", "--title='Ryztart'"], stdin=PIPE, stdout=PIPE)
			
			def setValue(self, value, message):
				self.p.stdin.write(('%d\n' % value).encode())
				self.p.stdin.write(('# %s\n' % message).encode())
				self.p.stdin.flush()
				print(_c("green")+"{}%".format(value)+_c("green"), message, _c("reset"))
			
			def stop(self):
				print("finished")

		class PrintProgress():
						
			def setValue(self, value, message):
				print(_c("green")+"{}%".format(value)+_c("green"), message, _c("reset"))
			
			def stop(self):
				print("finished")


		if platform.system() == "Windows":
			progress = WinPrintProgress()
		else:
			progress = PrintProgress()

	updater = SelfUpdater(progress, _c)
	updater.run()

	if platform.system() == "Linux":
		if not window:
			installer = _initModules(params)
			window = _getwindow(params)
			window.create()

		if args.install == 1:
			# On windows, installer are not required
			window.createWelcomePage(installer)
			print("ok")
		else:
			installer.check(packages, progress)
	else:
		installer = _initModules(params)
		installer.check(packages, progress)

	if window:
		print("ici")
		window.mainloop()
		window.quit()
	else:
		progress.setValue(101, "Ready!")

	window = None
	gc.collect()

	import webview

	# Load it after updateModules
	from app import App

	app = App()
	window = webview.create_window(params["name"], 'assets/index.html', js_api=app, width=1024, height=780)

	app.initWebview(webview, window)
	app.loadModules()

	window.loaded += app.onLoaded
	window.closed += app.onClosed
	window.closing += app.onClosing

	#window.confirm_close = True
	if platform.system() == "Windows":
		webview.start(app.call_Refresh, http_server=True, gui=params["windows_gui"], debug=True)
	else:
		webview.start(app.call_Refresh, gui=params["linux_gui"], debug=True)
	app.stopModules()
	app.exit()
	print("Bye...")

