#!/usr/bin/env python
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
import urllib3
import certifi
import shutil

from kyss import KYSS_UPDATER_COUNT as local_updater_count

if not os.path.isdir(".."+os.sep+".git"):
	### Update Kyss ###
	shutil.copyfile("kyss.py", "kyss.py.bak")
	try:
		http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED",  ca_certs=certifi.where())
		response = http.request("GET", "https://gitlab.com/ulukyn/kyss/-/raw/main/kyss.py", timeout=0.5, preload_content=False)
		print(response.status)
	except:
		print("Can't update")
		pass
	else:
		if response.status == 200:
			pass
			with open("kyss.py", "wb") as f:
				f.write(response.read())
	try:
		from kyss import KYSS_UPDATER_COUNT, kyss_main
	except:
		shutil.copyfile("kyss.py.bak", "kyss.py")
		from kyss import KYSS_UPDATER_COUNT, kyss_main
else:
	from kyss import KYSS_UPDATER_COUNT, kyss_main

kyss_main(local_updater_count)
