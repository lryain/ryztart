# -*- coding: utf-8 -*-
#
# Copyright (C) 2020 Nuno Gonçalves <ulukyn@troispetits.net>
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Lesser General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Lesser General Public License for more details.
#
# You should have received a copy of the GNU Lesser General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.

import os
import sys
import stat
import locale
import shutil
import platform
import importlib
import subprocess

from distutils.dir_util import copy_tree

from pathlib import Path
from module import Module

locale.setlocale(locale.LC_ALL, "")

class KyssInstaller(Module):

	def getUsedZones(self):
		return {"footer": 1}

	def _pythonPath(self):
		if platform.system() == "Linux":
			return "/python/opt/python3.8/lib/python3.8/site-packages"
		elif platform.system() == "Windows":
			return "\\python\\Lib\\site-packages"

	def _removetree(self, folder):
		def remove_readonly(func, path, _):
			os.chmod(path, stat.S_IWRITE)
			func(path)
		
		shutil.rmtree(directory, onerror=remove_readonly)

shutil.rmtree(directory, onerror=remove_readonly)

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

	def _installWithPip(self, package, install_dir):
		if platform.system() == "Windows":
			subprocess.call(["python\\python.exe", "-m", "pip", "install", "--upgrade", "--target", install_dir+self._pythonPath(), package])
		elif platform.system() == "Linux":
			# Manage better the version of Python. Maybe getting it from listdir() or app.ini
			subprocess.call([install_dir+"/python/opt/python3.8/bin/pip3.8", "install", "--upgrade", "--target", install_dir+self._pythonPath(), package])
	
	def _fullCopyOrCurDir(self, progress, install_dir):
		self.files_to_copy = []
		self._copytree(os.path.abspath(os.getcwd()), install_dir)
		total_files = len(self.files_to_copy)
		i = 0
		for s, d in self.files_to_copy:
			progress.setValue(round((90*i)/total_files), "Installing {}...".format(os.path.basename(s)))
			shutil.copy2(s, d)
			i += 1

	def install(self, packages, progress, install_dir=""):
		if os.path.isdir("python"):

			if platform.system() == "Linux":
				self._removetree(install_dir+os.sep+"python")
				self._removetree(install_dir+os.sep+"data")
				self._removetree(install_dir+os.sep+"modules")
				self._fullCopyOrCurDir(progress, install_dir)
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
				app_path = os.path.expanduser("~/.local/share/applications/")
				if not os.path.isdir(app_path):
					os.makedirs(app_path)
				desktop_file_name = app_path + "/ryztart.desktop"
				with open(desktop_file_name, "w") as f:
					f.write(desktop_file)
				os.chmod(desktop_file_name, 0o775)
				
				if os.path.exists("~/.config/user-dirs.dirs"):
					with open(os.path.expanduser("~/.config/user-dirs.dirs")) as f:
						user_dirs = f.read().split("\n")
				else:
					user_dirs = []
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
		self.check(packages, progress, install_dir)

	def check(self, packages, progress, install_dir=""):
		if os.path.isdir("python"):
			sys.path.append(install_dir+self._pythonPath())
			pos = 98-(2*len(packages.keys()))
			print(packages)
			print(install_dir+self._pythonPath())
			for package, package_try in packages.items():
				pos += 1
				progress.setValue(pos, "Checking {}...".format(package_try))
				try:
					importlib.import_module(package_try)
				except Exception as e:
					print(e)
					progress.setValue(pos, "Installing {}. Please wait...".format(package[0].upper()+package[1:]))
					self._installWithPip(package, install_dir)
				pos += 1
		else:
			progress.setLabel("DEVELOPER GIT PROJECT")
			progress.setValue(100, "-- no check --")

		progress.stopIn(1000)



