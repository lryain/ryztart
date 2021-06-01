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
import shutil
import platform
import importlib
import subprocess
import configparser

from distutils.dir_util import copy_tree

from pathlib import Path
from module import Module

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

		try:
			shutil.rmtree(folder, onerror=remove_readonly)
		except:
			pass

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

	def _getPipList(self, install_dir):
		if platform.system() == "Windows":
			call = ["python\\python.exe", "-m", "pip", "list"]
		elif platform.system() == "Linux":
			# Manage better the version of Python. Maybe getting it from listdir() or app.ini
			call = [install_dir+"/python/opt/python3.8/bin/pip3.8", "list"]
		process = subprocess.Popen(call, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
		out, err = process.communicate()
		return out.decode("utf-8").replace("\r", "")

	def _installWithPip(self, uninstall_packages, install_packages, custom_url_packages, install_dir):
		if platform.system() == "Windows":
			if uninstall_packages:
				subprocess.call(["python\\python.exe", "-m", "pip", "uninstall", "-y"]+uninstall_packages)
			if install_packages:
				subprocess.call(["python\\python.exe", "-m", "pip", "install", "--upgrade", "--target", install_dir+self._pythonPath()]+install_packages)
			if custom_url_packages:
				for package, url in custom_url_packages:
					subprocess.call(["python\\python.exe", "-m", "pip", "install", "-i", url, "--upgrade", "--target", install_dir+self._pythonPath(), package])
		elif platform.system() == "Linux":
			# Manage better the version of Python. Maybe getting it from listdir() or app.ini
			if uninstall_packages:
				subprocess.call([install_dir+"/python/opt/python3.8/bin/pip3.8", "uninstall", "-y"]+uninstall_packages)
			if install_packages:
				subprocess.call([install_dir+"/python/opt/python3.8/bin/pip3.8", "install", "--upgrade", "--target", install_dir+self._pythonPath()]+install_packages)
			if custom_url_packages:
				for package, url in custom_url_packages:
					subprocess.call([install_dir+"/python/opt/python3.8/bin/pip3.8", "install", "-i", url, "--upgrade", "--target", install_dir+self._pythonPath(), package])
	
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
				with open(install_dir+os.sep+"Ryztart.desktop", "r") as f:
					desktop_file = f.read().replace("%", install_dir)
				with open(install_dir+os.sep+"Ryztart.desktop", "w") as f:
					f.write(desktop_file)
				
				try:
					subprocess.run(["xdg-desktop-menu", "install", "--novendor", install_dir+os.sep+"Ryztart.desktop"])
				except:
					self.error("Ryztart.desktop not installed")

				try:
					subprocess.run(["xdg-desktop-icon", "install", "--novendor", install_dir+os.sep+"Ryztart.desktop"])
				except:
					self.error("Ryztart.desktop icon not installed in desktop")


				ryztart_file = '''
#!/bin/bash
cd {}
LD_LIBRARY_PATH=./python/usr/lib:./python/opt/python3.8/lib/python3.8/site-packages/PyQt5/Qt/lib/:. python/AppRun -X pycache_prefix=cache ryztart.py
'''.format(install_dir)
				ryztart_file_name = install_dir+os.sep+"ryztart"
				with open(ryztart_file_name, "w") as f:
					f.write(ryztart_file)
				os.chmod(ryztart_file_name, 0o775)
				uninstall_file = '''
#!/bin/bash
cd {}
LD_LIBRARY_PATH=./python/usr/lib:./python/opt/python3.8/lib/python3.8/site-packages/PyQt5/Qt/lib/:. python/AppRun -X pycache_prefix=cache ryztart.py --uninstall 1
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
			local_packages = {}
			for line in self._getPipList(install_dir).split("\n"):
				sline = line.split(" ")
				local_packages[sline[0].lower()] = sline[-1]
			print(packages)
			print(local_packages)
			install_packages = []
			uninstall_packages = []
			custom_url_packages = []
			progress.setValue(pos, "Checking packages...")
			for package, package_vesion in packages.items():
				uninstall_before = False
				package_url = ""
				
				if package_vesion[0] == "!":
					package_vesion = package_vesion[1:]
					uninstall_before = True
				
				if "@" in package_vesion:
					package_vesion, package_url = package_vesion.split("@")
					
				if not package in local_packages:
					local_packages[package] = (package, "")
				 
				pos += 1
				if package_vesion != local_packages[package]:
					print(package,  package_vesion, local_packages[package], uninstall_before, package_url)
					progress.setValue(pos, "Installing/Updating {}. Please wait...".format(package[0].upper()+package[1:]))
					
					install_package = package+"=="+package_vesion
			
					if uninstall_before:
						uninstall_packages.append(package)
				
					if package_url:
						install_packages.append(package_url)
					else:
						install_packages.append(install_package)
				pos += 1
			if install_packages or custom_url_packages:
				self._installWithPip(uninstall_packages, install_packages, custom_url_packages, install_dir)
		else:
			progress.setLabel("No Python Path")
			progress.setValue(100, "-- no check --")

		progress.stopIn(100)



