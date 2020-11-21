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
		self.check(packages, progress)

	def check(self, packages, progress):
		if os.path.isdir("python"):
			pos = 98-(2*len(packages.keys()))
			print(packages)
			for infos, package in packages.items():
				progress.setValue(pos, "Checking {}...".format(package.upper()))
				pos += 1
				package_infos = infos.split("/")
				if len(package_infos) == 2:
					system, package_try = package_infos
				else:
					system = platform.system()
					package_try = package_infos[0]
				try:
					importlib.import_module(package_try)
				except:
					
					if system.lower() == platform.system().lower():
						progress.setValue(pos, "Installing {}. Please wait...".format(package[0].upper()+package[1:]))
						self._installWithPip(package)
					pos += 1
		else:
			progress.setLabel("DEVELOPER GIT PROJECT")
			progress.setValue(100, "-- no check --")

		progress.stopIn(1000)




