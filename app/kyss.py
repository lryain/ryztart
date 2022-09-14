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
import venv
import urllib3
import certifi
import subprocess
import configparser

KYSS_VERSION=53

class Kyss:
	def __init__(self, argparser):
		pass

	def init(self, local_updater_count):
		os.chdir("..")

	def update(self):
		with open("ryztart.py", "w") as f:
			f.write("""#!/usr/bin/env python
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
import venv
import urllib3
import certifi
import subprocess
import configparser

http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED",  ca_certs=certifi.where())

local_config = configparser.ConfigParser()
remote_config = configparser.ConfigParser()

url = "https://gitlab.com/ryzom/ryztart/-/raw/main/setup.cfg"
try:
	response = http.request("GET", url, preload_content=False)
except:
	print("Error downloding {}".format(url))
else:
	if not response.status == 200:
		print("Error Downloading {}".format(url))
	else:
		data = response.read().decode()
		response.release_conn()
		remote_config.read_string(data)
		remote_version = remote_config["metadata"]["version"]

		try:
			local_config.read("setup.cfg")
			local_version = local_config["metadata"]["version"]
		except:
			old_version = 0

		print("App version : {} vs {}".format(local_version, remote_version))
		if local_version < remote_version: 
			with open("setup.cfg", "w") as f:
				f.write(data)
			config = remote_config

			builder = venv.EnvBuilder()
			context = builder.ensure_directories("env")
			if True :
				# Very worst case where editable pakage in venv only can be done with root privileges
				print("To enable editable kyss run : sudo ", context.env_exe, "-m", "pip", "install", "--editable", "../kyss")
			else:
				subprocess.run([context.env_exe, "-m", "pip", "install", "--upgrade", "https://gitlab.com/ulukyn/kyss/-/archive/main/kyss-main.zip"])
		else:
			config = local_config

os.chdir("app")
sys.path.append(os.getcwd())

from kyss import kyss
kysspy = kyss.Kyss(config)
kysspy.start()
""")

	def start(self):
		http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED",  ca_certs=certifi.where())

		local_config = configparser.ConfigParser()
		remote_config = configparser.ConfigParser()

		url = "https://gitlab.com/ryzom/ryztart/-/raw/main/setup.cfg"
		try:
			response = http.request("GET", url, preload_content=False)
		except:
			print("Error downloding {}".format(url))
		else:
			if not response.status == 200:
				print("Error Downloading {}".format(url))
			else:
				data = response.read().decode()
				response.release_conn()
				remote_config.read_string(data)
				remote_version = float(remote_config["metadata"]["version"])

				try:
					local_config.read("setup.cfg")
					local_version = float(local_config["metadata"]["version"])
				except:
					local_version = 0

				print("App version : {} vs {}".format(local_version, remote_version))
				if local_version < remote_version: 
					with open("setup.cfg", "w") as f:
						f.write(data)
					config = remote_config

					builder = venv.EnvBuilder()
					context = builder.ensure_directories("env")
					if True :
						# Very worst case where editable pakage in venv only can be done with root privileges
						print("To enable editable kyss run : sudo ", context.env_exe, "-m", "pip", "install", "--editable", "../kyss")
					else:
						subprocess.run([context.env_exe, "-m", "pip", "install", "--upgrade", "https://gitlab.com/ulukyn/kyss/-/archive/main/kyss-main.zip"])
				else:
					config = local_config

		os.chdir("app")
		sys.path.append(os.getcwd())

		from kyss import kyss
		kysspy = kyss.Kyss(config)
		kysspy.start()
