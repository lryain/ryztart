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
import configparser

### Init console output in color (needed for windows) 
colorama.init()

from kyssModule import KyssModule
from kyssUtils import KyssUtils

k = KyssUtils("KyssInit")

class KyssInit:
	
	def __init__(self, argparser):
		import kyss
		self.argparser = argparser
		self.local_updater_count = kyss.KYSS_VERSION

	def updateKyssPy(self):
		if k.isdir("..", ".git"):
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
				http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED", ca_certs=certifi.where())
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
			if "kyss" in sys.modules:
				del(sys.modules["kyss"])
			import kyss
		except Exception as e:
			k.error(e)
			k.error("Invalid new kyss file, back to previous version")
			shutil.copyfile(k.join("..", "kyss.py.bak"), "kyss.py")
			if "kyss" in sys.modules:
				del(sys.modules["kyss"])
			import kyss

		kysspy = kyss.Kyss(self.argparser)
		k.log("Init kyss v{}...".format(kyss.KYSS_VERSION))
		kysspy.init(self.local_updater_count)
		k.log("Update kyss v{}...".format(kyss.KYSS_VERSION))
		try:
			kysspy.update()
		except Exception as e:
			k.log(e)
			k.error("Error on kyss update")
		k.log("Start kyss...")
		kysspy.start()
