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
import traceback

class KyssUtils:
	
	def __init__(self, id="Kyss"):
		self.id = id

	def isdir(self, *args):
		return os.path.isdir(os.path.join(*args))
	
	def isfile(self, *args):
		return os.path.isfile(os.path.join(*args))
	
	def join(self, *args):
		return os.path.join(*args)

	### Print utilities
	def c(self, name):
		codes = {"red": "31", "green": "32", "yellow": "33", "blue": "34", "magenta": "35", "cyan": "36", "white": "37", "reset": "39"}
		return "\033["+codes[name]+"m"

	def tb(self, log, module=None):
		log = log.encode("utf-8")
		if not module:
			module = self.id
		print(self.c("yellow"), "[{}]".format(module), self.c("white"), "{}".format(log), self.c("reset"))

		
	def log(self, log, module=None, function="", tb=""):
		log = log.encode("utf-8")
		if not module:
			module = self.id
		print(self.c("yellow"), "[{}:{}]".format(module, function), self.c("green"), "{}".format(log), self.c("reset"))
		
	def warning(self, log, module=None, function="", tb=""):
		log = log.encode("utf-8")
		if not module:
			module = self.id
		print(self.c("magenta"), "[{}:{}]".format(module, function), log, self.c("reset"))

	def error(self, log, module=None, function="", tb=""):
		log = log.encode("utf-8")
		if not module:
			module = self.id
		if tb.strip():
			print(self.c("red"), "="*74, "\n", "[{}:{}]".format(module, function), log, "\n", self.c("white"), tb, self.c("red"), "\n", "="*74, self.c("reset"))
		else:
			print(self.c("red"), "="*74, "\n", "[{}:{}]".format(module, function), log, "\n", "="*74, self.c("reset"))
