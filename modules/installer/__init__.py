import os
import shutil
import configparser

if os.path.isfile(".ryztart.pyv"):
	with open(".ryztart.pyv", "r") as f:
		ryztart_version = int(f.read())
else:
	ryztart_version = 0


if os.path.isfile("data/update/ryztart.pyv"):
	with open("data/update/ryztart.pyv", "r") as f:
		ryztart_latest_version = int(f.read())
	
	if ryztart_latest_version > ryztart_version:
		print("[Kyss] Self Updating ryztart.py")
		shutil.copy2("data/update/ryztart.py", "ryztart.py")
		shutil.copy2("data/update/ryztart.pyv", ".ryztart.pyv")

if os.path.isfile(".self_updater.pyv"):
	with open(".self_updater.pyv", "r") as f:
		self_updater_version = int(f.read())
else:
	self_updater_version = 0

if os.path.isfile("data/update/self_updater.pyv"):
	with open("data/update/self_updater.pyv", "r") as f:
		self_updater_latest_version = int(f.read())
	
	if self_updater_latest_version > self_updater_version:
		print("[Kyss] Self Updating self_updater.py")
		shutil.copy2("data/update/self_updater.py", "self_updater.py")
		shutil.copy2("data/update/self_updater.pyv", ".self_updater.pyv")


if os.path.isfile(".kyss.pyv"):
	with open(".kyss.pyv", "r") as f:
		kyss_version = int(f.read())
else:
	kyss_version = 0

if os.path.isfile("data/update/kyss.pyv"):
	with open("data/update/kyss.pyv", "r") as f:
		kyss_latest_version = int(f.read())
	
	if kyss_latest_version > kyss_version:
		print("[Kyss] Self Updating kyss.py")
		shutil.copy2("data/update/kyss.py", "kyss.py")
		shutil.copy2("data/update/kyss.pyv", ".kyss.pyv")
