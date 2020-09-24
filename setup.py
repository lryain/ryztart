from distutils.core import setup

import sys
import os
import shutil
import py2app


def tree(src):
	return [(root, map(lambda f: os.path.join(root, f), files))
		for (root, dirs, files) in os.walk(os.path.normpath(src))]

APP = ["ryztart.py"]
DATA_FILES = [
	("modules/updater", ["modules/updater/__init__.py"]),
	("modules/app", ["modules/app/__init__.py"]),
	("modules/api", ["modules/api/__init__.py"]),
	("modules/args_parser", ["modules/args_parser/__init__.py"]),
	("modules", ["modules/__init__.py", "modules/module.py"]),
]+tree("data")

OPTIONS = {
	"includes": ["webview", "appdirs"],
	"excludes": ["modules.app", "modules.api", "modules.args_parser", "modules.updates"]
}

if os.path.exists("build"):
    shutil.rmtree("build")

if os.path.exists("dist"):
    shutil.rmtree("dist")

if sys.platform == "darwin":
	print("MACOS")
	OPTIONS["argv_emulation"] = False
	OPTIONS["strip"] = True
	OPTIONS["iconfile"] =  "Icon.icns"
	OPTIONS["plist"] =  "Info.plist"
	OPTIONS["includes"].append("WebKit")
	OPTIONS["includes"].append("Foundation")

elif sys.platform == "linux":
	print("LINUX")


setup(
	app=APP,
	data_files=DATA_FILES,
	options={"py2app": OPTIONS},
	setup_requires=["py2app"],
)
