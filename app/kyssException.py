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
### Exception Handler. Pretty print and send report
#

import sys
import datetime
import traceback
import configparser
from urllib import parse, request

class KyssExceptionHandler:
	
	def __init__(self):
		config = configparser.ConfigParser()
		try:
			config.read("data/app.ini")
			self.report_errors = config.get("kyss", "report_errors")
		except Exception as e:
			print("No app.ini, no report")
			self.report_errors = ""
			
	
	def run(self, exc_type, exc_value, exc_traceback):
		if issubclass(exc_type, KeyboardInterrupt):
			sys.__excepthook__(exc_type, exc_value, exc_traceback)
			return
		
		infos = traceback.format_exception(exc_type, exc_value, exc_traceback)
		print("\033[31m=== ERROR: Kyss exception log ===\n\033[34m{}\n\033[36m{}\033[32m".format(datetime.datetime.now(), infos[-1]), end="")
		for info in infos[1:-1]:
			print("\033[31m"+info, end="")
		print("\033[31m=================================\033[39m")

		with open("../errors.log", "a+") as f:
			f.write(("="*72)+"\n{}\n{}\n".format(datetime.datetime.now(), infos[-1]))
			for info in infos[1:-1]:
				f.write(info)
		
		if self.report_errors:
			params = parse.urlencode({"date": datetime.datetime.utcnow(), "error": "".join(infos[1:])})
			headers = {"Content-type": "application/x-www-form-urlencoded", "Accept": "text/plain"}
			req = request.Request(self.report_errors, params.encode("utf-8"), headers)
			response = request.urlopen(req)
