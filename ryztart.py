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
import re
import sys
import json
import urllib3
import certifi
import tempfile
import platform
import subprocess
import configparser
from pathlib import Path
from urllib.parse import urlparse
from packaging.version import Version

http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED", ca_certs=certifi.where())

# Load local config
local_config = configparser.ConfigParser()
local_config.read("setup.cfg")
remote_config = local_config

url = local_config["metadata"]["setup"]
try:
	response = http.request("GET", url, preload_content=False)
	if response.status != 200:
		print(f"Error downloading {url}: HTTP {response.status}")
	else:
		data = response.read().decode()
		response.release_conn()
		remote_config = configparser.ConfigParser()
		remote_config.read_string(data)
except urllib3.exceptions.MaxRetryError as e:
	print(f"Error downloading {url}: {e}")

local_version = Version(local_config["metadata"]["version"])
remote_version = Version(remote_config["metadata"]["version"])

app_name = local_config["metadata"]["name"].capitalize()
print(f"{app_name} version: {local_version} vs {remote_version}")

if local_version < remote_version:
	with open("setup.cfg", "w") as f:
		f.write(data)
	config = remote_config
else:
	config = local_config

# Check kyss wheel URL
try:
	kyss_wheel = config["metadata"]["kyss_wheel"].replace("\"", "")
except KeyError:
	kyss_wheel = ""

remote_kyss_version = Version(kyss_wheel.split("/v")[-1])

# Get local kyss version via pip list --format=json
result = subprocess.run(
	[sys.executable, "-m", "pip", "list", "--format=json"],
	capture_output=True,
	text=True
)
packages = {p["name"].lower(): Version(p["version"]) for p in json.loads(result.stdout)}
local_kyss_version = packages.get("kyss", Version("0"))

print(f"Kyss version: {local_kyss_version} vs {remote_kyss_version}")

if local_kyss_version < remote_kyss_version:
	if platform.system() == "Darwin":
		pip_conf = Path(sys.executable).parent / "pip.conf"
		if not pip_conf.is_file():
			pip_conf.write_text("[install]\nonly-binary = :all:\n")

	filename = urlparse(kyss_wheel).path.split("/")[-1]
	tmp_path = os.path.join(tempfile.gettempdir(), f"kyss-{remote_kyss_version}-py3-none-any.whl")
	with open(tmp_path, "wb") as f:
		response = http.request("GET", kyss_wheel, preload_content=False)
		if response.status != 200:
			print(f"Error downloading {url}: HTTP {response.status}")
		else:
			for chunk in response.stream(8192):
				print("ok")
				f.write(chunk)
			response.release_conn()

	subprocess.run([sys.executable, "-m", "pip", "install", f"{tmp_path}[DIST]"])
	os.unlink(tmp_path)

os.chdir("app")
sys.path.append(os.getcwd())

kyss_config = configparser.ConfigParser()
kyss_config.read("kyss.cfg")

from kyss import kyss
kysspy = kyss.Kyss(config, kyss_config)
kysspy.start()
