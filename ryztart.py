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
#
import os
import sys
import shutil
import appdirs
import argparse

if platform.system() == "Darwin" and not os.path.isdir(".git"):
	USER_DIR=appdirs.user_data_dir("Ryztart", "", roaming=True)
	if not os.path.isdir(USER_DIR+"/app"):
		shutil.copytree("app", USER_DIR+"/app/")
	os.chdir(USER_DIR+"/app")
else:
	os.chdir("app")
sys.path.append(os.getcwd())

import kyssInit
argparser = argparse.ArgumentParser()
kyssinit = kyssInit.KyssInit(argparser)
kyssinit.updateKyssPy()
kyssinit.startKyssPy()
