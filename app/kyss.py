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
import gitlab
import shutil
import hashlib
import platform
import colorama
import subprocess
import configparser

from subprocess import Popen, PIPE
from contextlib import redirect_stdout

KYSS_VERSION=38

open(".."+os.sep+"stdout.log", "w")
open(".."+os.sep+"stderr.log", "w")

stdout_write = sys.stdout.write
stderr_write = sys.stderr.write
sys.stdout.write = lambda x: redirect_stdout(x)
sys.stderr.write = lambda x: redirect_stderr(x)

from kyssException import KyssExceptionHandler

sys.excepthook = KyssExceptionHandler().run

def kyss_main(local_updater_count):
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

	from kyssUtils import kyssUtils as k
	from kyss_app.progressBar import KyssProgressBar

	### Init console output in color (needed for windows) 
	colorama.init()

	### Read the config of user
	user_config = configparser.ConfigParser()
	try:
		user_config.read(".."+os.sep+"app.ini")
	except Exception as e:
		print(c("magenta"), "Bad user app.ini")
	else:
		k.log("Parsed user app.ini")
		
	if "kyss" in user_config.sections():
		params = dict(user_config.items("kyss"))
	else:
		params = {}

	### Read the config of app
	config = configparser.ConfigParser()
	try:
		config.read("data"+os.sep+"app.ini")
	except Exception as e:
		print(c("magenta"), "Bad data"+os.sep+"app.ini")
	else:
		k.log("Parsed app app.ini")

	app_params = dict(config.items("kyss"))

	for n,v in app_params.items():
		if not n in params:
			params[n] = v

	default_params = {"name": "My Kyss App", "author": "Me", "version_major": "0", "version_minor": "1",
		"windows_gui": "", "linux_gui": "qt", "webview_geometry": "1000x600", "branch": "master"}
	for n,v in default_params.items():
		if not n in params:
			params[n] = v

	from args_parser import KyssArgsParser
	from module import Module

	k.log("Init Module with app infos")
	Module.setAppInfos(params["name"], params["author"], params["version_major"]+"."+params["version_minor"])

	argsParser = KyssArgsParser().parse()
	argsParser.add_argument("--install", type=int, choices=[0, 1], help="start installation process if enabled", default=0)
	Module.args = argsParser.parse_args()

	from modules.installer.installer import KyssInstaller
	installer = KyssInstaller()

	if config.has_section("packages"):
		packages = dict(config.items("packages"))
		if config.has_section("packages-"+platform.system().lower()):
			for key,val in dict(config.items("packages-"+platform.system().lower())).items():
				if "/" in key:
					key = key.replace("/","[")+"]"
				packages[key] = val

	if Module.args.install == 1:
		try:
			from installer.window import KyssTkWindow
		except:
			k.error("Tk not found...")
		else:
			print(k.c("cyan"), "-=== START INSTALLATION", k.c("reset"))
			ktkw = KyssTkWindow(lambda progress, install_dir : installer.install(packages, progress, install_dir), params)
			print(ktkw.install_dir)
			os.chdir(ktkw.install_dir+os.sep+"app")
	params["install"] = Module.args.install == 1
	
	if os.path.isdir(".."+os.sep+".git"):
		k.log("DEV MODE : NO SELF PATCH")
	else:
		print(k.c("cyan"), "-=== CHECK INSTALLATION", k.c("reset"))
		KyssProgressBar(lambda progress, params: doSelfUpdate(progress, params, packages, installer, os.path.abspath(os.getcwd()+os.sep+"..")), params)
		k.log("Check finished")

	startWebApp(params)


def redirect_stdout(log):
	global stdout_write
	with open(".."+os.sep+"stdout.log","w+") as stdout:
		stdout.write(log)
	stdout_write(log)

def redirect_stderr(log):
	global stderr_write
	with open(".."+os.sep+"stderr.log","w+") as stderr:
		stderr.write(log)
	stderr_write(log)

def startWebApp(params):
	import webview
	from kyss_app.app import App 
	from kyssUtils import kyssUtils as k
		
	kyssApp = App()
	min_width, min_height = params["webview_geometry"].split("x")
	size = kyssApp.getConfig("app", "size")
	if size:
		width, height = size.split("x")
	else:
		width, height = min_width, min_height

	try:
		window = webview.create_window(params["name"], icon="data"+os.sep+"icon", js_api=kyssApp, width=int(width), height=int(height), min_size=(int(min_width), int(min_height)))
	except:
		window = webview.create_window(params["name"], js_api=kyssApp, width=int(width), height=int(height), min_size=(int(min_width), int(min_height)))

	kyssApp.initWebview(webview, window)
	kyssApp.loadModules()

	window.loaded += kyssApp.onLoaded
	window.closed += kyssApp.onClosed
	window.closing += kyssApp.onClosing

	if platform.system() == "Windows":
		webview.start(kyssApp.call_Refresh, http_server=True, gui=params["windows_gui"], debug=True)
	else:
		webview.start(kyssApp.call_Refresh, http_server=True, gui=params["linux_gui"], debug=True)
	kyssApp.stopModules()
	kyssApp.exit()
	print(k.c("red"), "Bye...")

def doSelfUpdate(progress, params, packages, installer, install_dir):
	# The Gitlab way to update Kyss App
	from kyssUtils import kyssUtils as k
	
	print("Doing self update in {}".format(os.path.abspath(os.getcwd())))
	files_infos = []
	files_hashes = []
	if params["update_url"] == "https://gitlab.com":
		k.log("Getting files from gitlab {}/{}".format(params["update_project"], params["update_branch"]))
		import gitlab
		try:
			gl = gitlab.Gitlab("https://gitlab.com")
			project = gl.projects.get(params["update_project"])
			files_infos = project.files.raw("files.info", ref=params["update_branch"]).decode("utf-8").split("\n")
			files_hashes = project.files.raw("files.sha1", ref=params["update_branch"]).decode("utf-8").split("\n")
		except:
			k.error("Gitlab not available")

	files_sha1 = {}
	for files_hash in files_hashes:
		sline = files_hash.split(" ")
		if len(sline) == 2:
			files_sha1[sline[1]] = sline[0]

	total = len(files_infos)
	processed = 0 
	for file_info in files_infos:
		infos = file_info.split(" ")
		processed += 1
		progress.setValue(round((90*processed)/total), "Updating File {}...".format(infos[0]))
		
		if len(infos) > 2 and infos[0][-4:] != ".tmp" and not "__pycache__" in infos[0] and infos[0] != "kyss.py" and infos[0] != "kyss.py.bak":
			need_log = False
			update_it = False
			if os.path.isfile(infos[0]):
				stats = os.stat(infos[0])
				if int(infos[1]) != stats.st_size or int(infos[2]) != stats.st_mtime:
					if int(infos[1]) != stats.st_size:
						k.warning("{} size error: {} vs {}...".format(infos[0], stats.st_size, infos[1]))
						update_it = True
					else:
						if not params["install"]:
							k.warning("{} mtime error: {} vs {}...".format(infos[0], stats.st_mtime, infos[2]))
							update_it = True
			else:
				update_it = True

			if update_it and infos and infos[0] in files_sha1:
				k.log("Updating {}...".format(infos[0])) 
				
				dirname = os.path.dirname(infos[0])

				if dirname and not os.path.isdir(dirname):
					os.makedirs(dirname)

				with open(infos[0]+".tmp","wb") as f:
					project.files.raw("app/"+infos[0], ref=params["update_branch"], streamed=True, action=f.write)

				with open(infos[0]+".tmp", "rb") as f:
					downloaded_sha1 = hashlib.sha1(f.read()).hexdigest()
				
				if downloaded_sha1 == files_sha1[infos[0]]:
					k.log("Patched successfuly!")
					shutil.copyfile(infos[0]+".tmp", infos[0])
				else:
					#Todo: manage this error better
					k.error("Patched corrumpted...")
				try:
					os.remove(infos[0]+".tmp")
				except:
					pass

			# Update modification time
			stats = os.stat(infos[0])
			os.utime(infos[0], (int(infos[2]), int(infos[2])))
			stats = os.stat(infos[0])
	installer.check(packages, progress, install_dir)
	