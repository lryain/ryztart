import os
import sys
import shutil
import zipfile
import certifi
import urllib3
import tempfile
import platform
import subprocess
from io import BytesIO
from pathlib import Path

http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED",  ca_certs=certifi.where())

# Clean files
for file in ["AppRun", "app/kyss.py", "app/data/app.ini"]:
	if os.path.isfile(".."+os.sep+file):
		os.remove(".."+os.sep+file)

if platform.system() == "Windows":
	if not os.path.isdir("../python/tcl/") or not os.path.isdir("../python/tkinter/"):
		http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED",  ca_certs=certifi.where())
		url = "https://kyss.ryzom.com/file/v4.0/files/tkinter-3.8.zip"
		try:
			response = http.request("GET", url, preload_content=False)
		except:
			pass
		else:
			filebytes = BytesIO(response.read())
			myzipfile = zipfile.ZipFile(filebytes)
			myzipfile.extractall("../python/")

if platform.system() == "Darwin":
	pip_conf = Path(sys.executable).parent / "pip.conf"
	if not pip_conf.is_file():
		pip_conf.write_text("[install]\nonly-binary = :all:\n")

kyss_wheel = "https://kyss.ryzom.com/whl/v4.0"
tmp_path = os.path.join(tempfile.gettempdir(), f"kyss-4.0-py3-none-any.whl")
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

os.chdir(Path(sys.executable).parent)
if platform.system() == "Windows":
	subprocess.Popen(["Ryztart.exe"], creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
	sys.exit(0)
if platform.system() == "Darwin":
	os.execv("Ryztart", ["Ryztart"])
else:
	print(os.listdir("."))
	os.execv("ryztart", ["ryztart"])

