import os
import sys
import locale
import platform
import importlib
import subprocess

from distutils.dir_util import copy_tree

from pathlib import Path
from module import Module

locale.setlocale(locale.LC_ALL, "")

class Installer(Module):

	def getUsedZones(self):
		return {"footer": 1}

	def _copytree(self, src, dst, symlinks=False, ignore=None):
		if not os.path.exists(dst):
			os.makedirs(dst)
		for item in os.listdir(src):
			s = os.path.join(src, item)
			d = os.path.join(dst, item)
			if os.path.isdir(s):
				self._copytree(s, d, symlinks, ignore)
			else:
				self.files_to_copy.append((s, d))

	def _installWithPip(self, package):
		install_dir = os.getcwd()
		if platform.system() == "Windows":
			subprocess.call(["python\\python.exe", "-m", "pip", "install", "--upgrade", "--target", install_dir+os.sep+"python\\Lib\\site-packages", package])
		elif platform.system() == "Linux":
			# Manage better the version of Python. Maybe getting it from listdir() or app.ini
			subprocess.call([install_dir+"/python/opt/python3.8/bin/pip3.8", "install", "--upgrade", "--target", install_dir+"/python/opt/python3.8/lib/python3.8/site-packages", package])
	
	def _fullCopyOrCurDir(self, install_dir):
		self.files_to_copy = []
		self._copytree(os.path.abspath(os.getcwd()), install_dir)
		total_files = len(self.files_to_copy)
		i = 0
		for s, d in self.files_to_copy:
			progress.setValue(round((90*i)/total_files), "Installing {}...".format(os.path.basename(s)))
			shutil.copy2(s, d)
			i += 1

	def run(self, progress, install_dir=""):
		if os.path.isdir("python"):

			if platform.system() == "Linux":
				self._fullCopyOrCurDir(install_dir)

				sys.path = sys.path[:-1]
				sys.path.append(install_dir+os.sep+"modules")
				os.chdir(install_dir)
				
				try:
					from PyQt5.QtWebEngineWidgets import QWebEngineView
				except:
					progress.setValue(90, "Installing PyQT5...")
					subprocess.call([install_dir+"/python/opt/python3.8/bin/pip3.8", "install", "--upgrade", "--target", install_dir+"/python/opt/python3.8/lib/python3.8/site-packages", "pyqt5"])
					progress.setValue(95, "Installing PyQTWebEngine...")
					subprocess.call([install_dir+"/python/opt/python3.8/bin/pip3.8", "install", "--upgrade", "--target", install_dir+"/python/opt/python3.8/lib/python3.8/site-packages", "pyqtwebengine"])
				desktop_file = '''
[Desktop Entry]
Encoding=UTF-8
Value=1.0
Type=Application
Name=Ryztart
GenericName=Ryztart
Comment=The new Ryzom Launcher
Icon={}/data/icon.png
Exec={}/ryztart
Categories=Game;
Path={}'''.format(install_dir, install_dir, install_dir)
				desktop_file_name = os.path.expanduser("~/.local/share/applications/ryztart.desktop")
				with open(desktop_file_name, "w") as f:
					f.write(desktop_file)
				os.chmod(desktop_file_name, 0o775)
				
				with open(os.path.expanduser("~/.config/user-dirs.dirs")) as f:
					user_dirs = f.read().split("\n")
				for user_dir in user_dirs:
					if "XDG_DESKTOP_DIR" in user_dir:
						user_desktop_dir = os.path.expanduser(user_dir.split("=")[1].replace("\"", "").replace("$HOME", "~"))
						desktop_file_name = user_desktop_dir+"/ryztart.desktop"
						with open(desktop_file_name, "w") as f:
							f.write(desktop_file)
						os.chmod(desktop_file_name, 0o775)

				ryztart_file = '''
#!/bin/bash
cd {}
LD_LIBRARY_PATH=. python/AppRun -X pycache_prefix=cache ryztart.py
'''.format(install_dir)
				ryztart_file_name = install_dir+os.sep+"ryztart"
				with open(ryztart_file_name, "w") as f:
					f.write(ryztart_file)
				os.chmod(ryztart_file_name, 0o775)
				uninstall_file = '''
#!/bin/bash
cd {}
LD_LIBRARY_PATH=. python/AppRun -X pycache_prefix=cache ryztart.py --uninstall 1
'''.format(install_dir)
				uninstall_file_name = install_dir+os.sep+"uninstall"
				with open(uninstall_file_name, "w") as f:
					f.write(uninstall_file_name)
				os.chmod(uninstall_file_name, 0o775)

				progress.setValue(100, "OK")

	def check(self, packages, progress):
		self.log("check")
		if os.path.isdir("python"):
			pos = 98-(2*len(packages.keys()))
			print(packages)
			for k,v in packages.items():
				progress.setValue(pos, "Checking {}...".format(k.upper()))
				pos += 1
				try:
					importlib.import_module(k)
				except:
					package_infos = v.split("/")
					if len(package_infos) == 2:
						system, package = package_infos
					else:
						system = platform.system()
						package = package_infos[0]
					
					if system == platform.system():
						progress.setValue(pos, "Installing {}. Please wait...".format(package[0].upper()+package[1:]))
						self._installWithPip(package)
					pos += 1


