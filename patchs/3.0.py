import os
import sys
import shutil
import zipfile
import certifi
import urllib3
import platform
from io import BytesIO

# Clean files
for file in ["AppRun", "app/kyss.py", "app/data/app.ini"]:
	if os.path.isfile(".."+os.sep+file):
		os.remove(".."+os.sep+file)

if platform.system() == "Linux":
	os.execvp("../ryztart", ["ryztart"])

elif platform.system() == "Windows":
	if not os.path.isdir("../python/tcl/") or not os.path.isdir("../python/tkinter/"):
		http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED",  ca_certs=certifi.where())
		url = "https://gitlab.com/kyss/kyss/-/raw/4.0/files/tkinter-3.8.zip?inline=false"
		try:
			response = http.request("GET", url, preload_content=False)
		except:
			pass
		else:
			filebytes = BytesIO(response.read())
			myzipfile = zipfile.ZipFile(filebytes)
			myzipfile.extractall("../python/")
