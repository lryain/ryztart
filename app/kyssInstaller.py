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
import stat
import shutil
import platform
import importlib
import subprocess
import configparser

from distutils.dir_util import copy_tree

from pathlib import Path
from kyssModule import KyssModule
from kyssUtils import KyssUtils
k = KyssUtils("KyssInstaller")

python_version = "{}.{}".format(sys.version_info.major, sys.version_info.minor)

class KyssInstaller(KyssModule):
				
	def getUsedZones(self):
		return {"footer": 1}

	def _pythonPath(self):
		if platform.system() == "Linux":
			return "/python/opt/python"+python_version+"/lib/python"+python_version+"/site-packages"
		elif platform.system() == "Windows":
			return "python\\Lib\\site-packages"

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
			call = ["..\\python\\python.exe", "-m", "pip", "list"]
			process = subprocess.Popen(call, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
		elif platform.system() == "Linux":
			my_env = os.environ.copy()
			my_env["LD_LIBRARY_PATH"] = install_dir+"/python/usr/lib"
			my_env["PYTHONHOME"] = install_dir+"/python/opt/python"+python_version
			call = [install_dir+"/python/usr/bin/python",  "-m", "pip", "list"]
			process = subprocess.Popen(call, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=my_env)
		elif platform.system() == "Darwin":
			call = [sys.executable, "-m", "pip", "list"]
			process = subprocess.Popen(call, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

		out, err = process.communicate()
		return out.decode("utf-8").replace("\r", "")

	def _installWithPip(self, uninstall_packages, install_packages, custom_url_packages, install_dir):
		if platform.system() == "Windows":
			if uninstall_packages:
				subprocess.call(["..\\python\\python.exe", "-m", "pip", "uninstall", "-y"]+uninstall_packages, shell=True)
			if install_packages:
				subprocess.call(["..\\python\\python.exe", "-m", "pip", "install", "--upgrade"]+install_packages, shell=True)
			if custom_url_packages:
				for package, url in custom_url_packages:
					subprocess.call(["..\\python\\python.exe", "-m", "pip", "install", "-i", url, "--upgrade", package], shell=True)
		elif platform.system() == "Linux":
			my_env = os.environ.copy()
			my_env["LD_LIBRARY_PATH"] = install_dir+"/python/usr/lib"
			my_env["PYTHONHOME"] = install_dir+"/python/opt/python"+python_version
			if uninstall_packages:
				subprocess.call([install_dir+"/python/usr/bin/python", "-m", "pip", "uninstall", "-y"]+uninstall_packages, env=my_env)
			if install_packages:
				subprocess.call([install_dir+"/python/usr/bin/python",  "-m", "pip", "install", "--upgrade", "--target", install_dir+self._pythonPath()]+install_packages, env=my_env)
			if custom_url_packages:
				for package, url in custom_url_packages:
					subprocess.call([install_dir+"/python/usr/bin/python", "-m", "pip", "install", "-i", url, "--upgrade", "--target", install_dir+self._pythonPath(), package], env=my_env)
		elif platform.system() == "Darwin":
			if uninstall_packages:
				subprocess.call([sys.executable, "-m", "pip", "uninstall", "-y"]+uninstall_packages)
			if install_packages:
				subprocess.call([sys.executable, "-m", "pip", "install", "--upgrade"]+install_packages)
			if custom_url_packages:
				for package, url in custom_url_packages:
					subprocess.call([sys.executable, "-m", "pip", "install", "-i", url, "--upgrade", package])
	
	def _fullCopyOrCurDir(self, progress, install_dir):
		self.files_to_copy = []
		self._copytree(os.path.abspath(os.getcwd()+os.sep+".."), install_dir)
		total_files = len(self.files_to_copy)
		i = 0
		for s, d in self.files_to_copy:
			i += 1
			if "/cache/" in s:
				continue
			progress.setValue(round((100*i)/total_files), "Installing {}...".format(os.path.basename(s)))
			shutil.copy2(s, d)

	def install(self, progress, install_dir=""):
		if os.path.isdir(".."+os.sep+"python") and platform.system() == "Linux":
			self.log("Install in {}".format(install_dir))
			self._removetree(install_dir+os.sep+"app")
			self._removetree(install_dir+os.sep+"python")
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

			ryztart_file = "#!/bin/sh\n\
cd {root}\n\
export LD_LIBRARY_PATH=./python/usr/lib:./python/opt/python{py}/lib/python{py}/site-packages/PyQt5/Qt5/lib/:.\n\
python/AppRun -X pycache_prefix=cache ryztart.py \"$@\"".format(root=install_dir, py=python_version)
			ryztart_file_name = install_dir+os.sep+"ryztart"
			with open(ryztart_file_name, "w") as f:
				f.write(ryztart_file)
			os.chmod(ryztart_file_name, 0o775)
			uninstall_file = "#!/bin/sh\n\
cd {root}\n\
export LD_LIBRARY_PATH=./python/usr/lib:./python/opt/python{py}/lib/python{py}/site-packages/PyQt5/Qt5/lib/:.\n\
python/AppRun -X pycache_prefix=cache ryztart.py --uninstall 1".format(root=install_dir, py=python_version)
			uninstall_file_name = install_dir+os.sep+"uninstall"
			with open(uninstall_file_name, "w") as f:
				f.write(uninstall_file)
			os.chmod(uninstall_file_name, 0o775)

	def check(self, packages, progress, install_dir=""):
		print("CWD", os.getcwd())
		if (platform.system() != "Darwin" and k.isdir(install_dir, "python")) or (platform.system() == "Darwin" and k.isdir(install_dir, "..", "MacOS", "lib")):
			if platform.system() != "Darwin":
				sys.path.append(install_dir+self._pythonPath())
			pos = 98-(2*len(packages.keys()))
			local_packages = {}
			for line in self._getPipList(install_dir).split("\n"):
				sline = line.split(" ")
				local_packages[sline[0].lower()] = sline[-1]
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
					local_packages[package] = "0"
				 
				pos += 1
				if int(package_vesion.replace(".", "")) > int(local_packages[package].replace(".", "")):
					progress.setValue(pos, "Installing/Updating {} into {}. Please wait...".format(package[0].upper()+package[1:], install_dir))
					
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
			progress.setValue(100, "-- no check --")
		self.log("Check finished")
		progress.setValue(100, "OK")


