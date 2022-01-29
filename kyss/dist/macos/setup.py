from distutils.core import setup

import sys
import os
import shutil
import py2app


def tree(src):
	return [(root, map(lambda f: os.path.join(root, f), files))
		for (root, dirs, files) in os.walk(os.path.normpath(src))]

APP = ["ryztart.py"]
DATA_FILES = tree("modules")+tree("data")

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
	OPTIONS["iconfile"] =  "kyss/dist/macos/Icon.icns"
	OPTIONS["plist"] =  "kyss/dist/macos/Info.plist"
	OPTIONS["includes"].append("WebKit")
	OPTIONS["includes"].append("Foundation")


setup(
	app=APP,
	data_files=DATA_FILES,
	options={"py2app": OPTIONS},
	setup_requires=["py2app"],
)
