import os
import sys
import pkgutil
import shutil
import base64
import locale
import datetime
import time
import hashlib
import subprocess
import platform
from distutils.dir_util import copy_tree

from pathlib import Path
from module import Module

locale.setlocale(locale.LC_ALL, "")

class Updater(Module):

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

	def updateModules(self, install_dir, progress):
		if install_dir and os.path.isdir("python"):
			sys.path = sys.path[:-1]
			sys.path.append(install_dir+os.sep+"modules")
			self.files_to_copy = []
			self._copytree(os.path.abspath(os.getcwd()), install_dir)
			total_files = len(self.files_to_copy)
			i = 0
			for s, d in self.files_to_copy:
				progress.setValue(round((90*i)/total_files), "Installing {}...".format(os.path.basename(s)))
				shutil.copy2(s, d)
				i += 1

			os.chdir(install_dir)
			
			
##################################
### LINUX STUFF
##################################
			if platform.system() == "Linux":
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
#!/bin/bash
cd {}
LD_LIBRARY_PATH=. python/AppRun -X pycache_prefix=cache ryztart.py --uninstall 1
'''.format(install_dir)
				uninstall_file_name = install_dir+os.sep+"uninstall"
				with open(uninstall_file_name, "w") as f:
					f.write(uninstall_file_name)
				os.chmod(uninstall_file_name, 0o775)


##################################
### WINDOWS STUFF
##################################
			elif platform.system() == "Windows":
				with open("python\\python38._pth", "w") as f:
					f.write('''
python38.zip
.
import site
''')
				progress.setValue(95, "Installing PyWin32...")
				subprocess.call(["python\\python.exe", "-m", "pip", "install", "--upgrade", "--target", install_dir+os.sep+"python\\Lib\\site-packages", "pywin32"])
				progress.setValue(96, "Installing PyQuery...")
				subprocess.call(["python\\python.exe", "-m", "pip", "install", "--upgrade", "--target", install_dir+os.sep+"python\\Lib\\site-packages", "pyquery"])
				progress.setValue(97, "Installing Python Gitlab...")
				subprocess.call(["python\\python.exe", "-m", "pip", "install", "--upgrade", "--target", install_dir+os.sep+"python\\Lib\\site-packages", "python-gitlab"])
				progress.setValue(98, "Installing PyWebview...")
				subprocess.call(["python\\python.exe", "-m", "pip", "install", "--upgrade", "--target", install_dir+os.sep+"python\\Lib\\site-packages", "pywebview"])
				with open("python\\python38._pth", "w") as f:
					f.write('''
python38.zip
python38.zip\\\\site-packages
Lib\\\\site-packages\\\\win32
Lib\\\\site-packages\\\\win32\\\\lib
Lib\\\\site-packages\\\\Pythonwin
.
import site
''')
				
				sys.path.append(install_dir+os.sep+"python\\Lib\\site-packages")
				sys.path.append(install_dir+os.sep+"python\\Lib\\site-packages\\win32")
				sys.path.append(install_dir+os.sep+"python\\Lib\\site-packages\\win32\\lib")
				sys.path.append(install_dir+os.sep+"python\\Lib\\site-packages\\Pythonwin")
				import pywin32_bootstrap
				from win32com.shell import shell, shellcon
				print(install_dir+os.sep+"python"+os.sep+"python.exe", install_dir+os.sep+"python"+os.sep+"Scripts"+os.sep+"pylnk.py", "create", "Ryztart.exe", shell.SHGetFolderPath(0, shellcon.CSIDL_DESKTOP, None, 0)+os.sep+"RyZtart.lnk", "--icon", install_dir+os.sep+"data"+os.sep+"icon.ico", "--workdir", install_dir, "--description", "The Ryzom InstaLauncher")
				result = subprocess.call([install_dir+os.sep+"python"+os.sep+"python.exe", install_dir+os.sep+"python"+os.sep+"Scripts"+os.sep+"pylnk.py", "create", install_dir+os.sep+"Ryztart.exe", shell.SHGetFolderPath(0, shellcon.CSIDL_DESKTOP, None, 0)+os.sep+"RyZtart.lnk", "--icon", install_dir+os.sep+"data"+os.sep+"icon.ico", "--workdir", install_dir, "--description", "The Ryzom InstaLauncher"])
	

			progress.setValue(100, "OK")

		if os.path.isdir(os.path.abspath(os.path.dirname(sys.argv[0]))+"/.git"):
			self.log("DEVELOPER GIT PROJECT")
			self.log("-- no update --")
			progress.setValue(101, "-- no update --")
			progress.parent.root.after(1000, progress.parent.root.destroy)
			return

		Module.modules["Updater"] = self
		
		import gitlab
		gl = gitlab.Gitlab("https://gitlab.com")
		project = gl.projects.get(19710616)
		
		files_infos = project.files.raw("files.info", ref="master").decode("utf-8").split("\n")
		files_hashes = project.files.raw("files.sha1", ref="master").decode("utf-8").split("\n")
		
		files_sha1 = {}
		for files_hash in files_hashes:
			sline = files_hash.split(" ")
			if len(sline) == 3:
				files_sha1[sline[2]] = sline[0]
		
		total = len(files_infos)-10
		done = 0
		for file_info in files_infos:
			infos = file_info.split(" ")
			progress.setValue(round((100*done)/total), "Updating File {}...".format(infos[0]))

			if infos[0][-4:] != ".tmp" and not "__pycache__" in infos[0]:
				local_sha1 = ""
				if os.path.isfile(infos[0]):
					stats = os.stat(infos[0])
					if int(infos[1]) != stats.st_size or int(infos[2]) != stats.st_mtime:
						if int(infos[1]) != stats.st_size:
							print("{} Have bad size, checking sha1...".format(infos[0]), end=" ")
						else:
							print("{} Have bad mtime, checking sha1...".format(infos[0]), end=" ")
						
						with open(infos[0], "rb") as f:
							local_sha1 = hashlib.sha1(f.read()).hexdigest()
				else:
					local_sha1 = "no file"
						
				if local_sha1 and infos and infos[0] in files_sha1 and local_sha1 != files_sha1[infos[0]]:
					print("{} Sha1 differs, updating...".format(infos[0]), end=" ")
					
					with open(infos[0]+".tmp","wb") as f:
						project.files.raw(infos[0], ref="master", streamed=True, action=f.write)

					with open(infos[0]+".tmp", "rb") as f:
						downloaded_sha1 = hashlib.sha1(f.read()).hexdigest()
					
					print("checking...", end=" ")
					if downloaded_sha1 == files_sha1[infos[0]]:
						print("GOOD!")
						shutil.copyfile(infos[0]+".tmp", infos[0])
					else:
						print("ERROR! keeping old file!")
					os.remove(infos[0]+".tmp")
				else:
					print("File is ok")
				# Update modification time
				if len(infos) > 2:
					os.utime(infos[0], (int(infos[2]), int(infos[2])))
			done += 1

		if not install_dir:
			progress.setValue(101, "-- updated --")
			progress.parent.root.after(1000, progress.parent.root.destroy)
		else:
			progress.setValue(102, "All updates done!".format(infos[0]))
