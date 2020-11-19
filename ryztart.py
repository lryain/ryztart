import os
import gc
import sys
import time
import threading
import traceback
import platform
import argparse
import configparser

sys.path.append(os.getcwd())

from self_updater import SelfUpdater

def _c(name):
	codes = {"red": "31", "green": "32", "yellow": "33", "blue": "34", "magenta": "35", "cyan": "36", "white": "37", "reset": "39"}
	return "\033["+codes[name]+"m"

if __name__ == "__main__":
	config = configparser.ConfigParser()
	try:
		config.read("app.ini")
		params = dict(config.items("config"))
	except Exception as e:
		print(e, _c("magenta")+"".join(traceback.format_tb(e.__traceback__)), _c("reset"))
		params = {}

	default_params = {"name": "My App", "author": "Me", "version_major": "0", "version_minor": "1",
		"windows_gui": "mshtml", "linux_gui": "qt", "width": "1024", "height": "780"}
	for n,v in default_params.items():
		if not n in params:
			params[n] = v

	APP_NAME = params["name"]
	AUTHOR = params["author"]
	VERSION = params["version_major"]+"."+params["version_minor"]

	sys.path.append(os.getcwd()+os.path.sep+"modules")
	print("-= START =-")

	parser = argparse.ArgumentParser()
	parser.add_argument("--install", type=int, choices=[0, 1], help="start installation process if enabled", default=0)
	args = parser.parse_args()

	try:
		# This is the classic way to update. Using modules and a TK window
		from module import Module
		from installer import Installer, InstallerWindow
		from args_parser import ArgsParser

		Module.setAppInfos(APP_NAME, AUTHOR, VERSION)
		Module.mainThread = threading.currentThread()
		Module.args = ArgsParser().parse(parser)
		
		window = InstallerWindow(params)
		window.create()
		progress = window.createProgressBar()
		print(progress)
		
	except Exception as e:
		# If something wrong happens, use a simple print

		print(_c("red")+"Error loading ui. Reason:", e)
		print(_c("magenta")+"".join(traceback.format_tb(e.__traceback__)), _c("reset"))

		window = None
		class PrintProgress():
			
			def setValue(self, value, message):
				print(" "+_c("green")+" {}%".format(value)+_c("green"), message, _c("reset"))
			
			def stop(self):
				print("finished")

		progress = PrintProgress()

	updater = SelfUpdater(progress, _c)
	updater.run()

	if not window:
		print("-"*70)
		print("-"*70)
		print("-"*70)
		print(_c("green")+"Please restart RyZtart"+_c("reset"))
		print("-"*70)
		print("-"*70)
		print("-"*70)
		sys.exit(0)

	if args.install == 1 and platform.system() == "Linux":
		# On windows, installer are not required
		window.createWelcomePage(Installer())

	else:
		window.mainloop()
		window.quit()

	window = None
	gc.collect()

	import webview

	# Load it after updateModules
	from app import App

	app = App()
	window = webview.create_window(APP_NAME, js_api=app, width=1024, height=780)

	app.initWebview(webview, window)
	app.loadModules()

	window.loaded += app.onLoaded
	window.closed += app.onClosed
	window.closing += app.onClosing

	#window.confirm_close = True
	if platform.system() == "Windows":
		webview.start(app.call_Refresh, gui=params["windows_gui"], debug=True)
	else:
		webview.start(app.call_Refresh, gui=params["linux_gui"], debug=True)
	app.stopModules()
	app.exit()
	print("Bye...")

