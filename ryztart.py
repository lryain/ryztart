import os
import sys
import webview
import threading

APP_NAME="Ryzom-Starter"
AUTHOR="Ulukyn (Ryzom Team)"
with open("VERSION", "r") as f:
	VERSION=f.read()

sys.path.append(os.getcwd()+"/modules")
print("start")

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
	app = api.getModule("App")

	window.loaded += app.onLoaded
	window.closed += app.onClosed
	window.closing += app.onClosing
	
	#window.confirm_close = True
	webview.start(app.call_Refresh)
	api.stopModules()
	app.exit()
	print("See you later later...")

