import os
import sys
import webview
import threading
import os, platform

APP_NAME="Ryzom-Starter"
AUTHOR="Nuneo 2020"

if os.path.isfile("VERSION"):
	with open("VERSION", "r") as f:
		VERSION=f.read()
else:
	VERSION="?"

sys.path.append(os.getcwd()+os.path.sep+"modules")
print("START")

from module import Module
from updater import Updater
from args_parser import ArgsParser

Module.setAppInfos(APP_NAME, AUTHOR, VERSION)
Module.mainThread = threading.currentThread()
Module.args = ArgsParser().parse()

Updater().updateModules()

# Load it after updateModules
from api import Api

if __name__ == "__main__":
	api = Api()
	window = webview.create_window(APP_NAME, js_api=api, width=1024, height=780)

	api.init(webview, window)
	api.loadModules()
	app = api.getModule("app")

	window.loaded += app.onLoaded
	window.closed += app.onClosed
	window.closing += app.onClosing
	
	#window.confirm_close = True
	if platform.system() == "Windows":
		webview.start(app.call_Refresh, gui="mshtml", debug=True)
	else:
		webview.start(app.call_Refresh, gui="gtk", debug=True)
	api.stopModules()
	app.exit()
	print("Bye...")

