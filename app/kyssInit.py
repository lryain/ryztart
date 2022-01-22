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
import shutil
import urllib3
import certifi
import colorama
import traceback
import platform
import configparser
### Init console output in color (needed for windows) 
colorama.init()

from kyssUtils import KyssUtils
k = KyssUtils("KyssInit")

if platform.system() == "Windows":
	import win32gui
	import win32.lib.win32con as win32con
	my_program = win32gui.GetForegroundWindow()
	win32gui.ShowWindow(my_program , win32con.SW_HIDE)

class KyssInit:
	
	def __init__(self, argparser):
		self.argparser = argparser 
		self.local_updater_count = 0
		with open("kyss.py", "r", encoding="utf-8") as f:
			for line in f.read().split("\n"):
				if line[:13] == "KYSS_VERSION=":
					print(line)
					self.local_updater_count = int(line[13:])

	def updateKyssPy(self):
		if os.path.isdir(".."+os.sep+".git"):
			k.log("DEV MODE : no kyss.py update")
		else:
			### Update Kyss ### 
			shutil.copyfile("kyss.py", k.join("..", "kyss.py.bak")) 
			k.log("Force update of kyss.py v{}...".format(self.local_updater_count))
			config = configparser.ConfigParser()
			if k.isfile("..", "app.ini"):
				config.read(k.join("..", "app.ini"))
			else:
				config.read(k.join("data", "app.ini"))
			update_url = config.get("kyss", "update_url")
			update_project_name = config.get("kyss", "update_project_name")
			update_branch = config.get("kyss", "update_branch")
			filename = "{}/{}/-/raw/{}/app/kyss.py".format(update_url, update_project_name, update_branch)
			try:
				http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED",  ca_certs=certifi.where())
				response = http.request("GET", filename, timeout=0.5, preload_content=False)
			except:
				k.error("Can't update")
			else:
				if response.status == 200:
					with open("kyss.py", "wb") as f:
						f.write(response.read())
					k.log("Updated!")
				else:
					k.error("Can't update", None, "updateKyssPy")

	def startKyssPy(self):
		try:
			import kyss
		except Exception as e:
			k.error(e)
			k.error("Invalid new kyss file, back to previous version")
			shutil.copyfile(".."+os.sep+"kyss.py.bak", "kyss.py")
			if "kyss" in sys.modules:
				del(sys.modules["kyss"])
			import kyss

		kysspy = kyss.Kyss(self.argparser)
		k.log("Init kyss v{}...".format(kyss.KYSS_VERSION))
		kysspy.init(self.local_updater_count)
		k.log("Update kyss packages v{}...".format(kyss.KYSS_VERSION))
		try:
			kysspy.update()
		except Exception as e:
			print(e)
			k.error("Error on kyss update")
		k.log("Start kyss {}...".format(kyss.KYSS_VERSION))
		kysspy.start()
