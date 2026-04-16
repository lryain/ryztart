import os
import sys
import glob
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
		url = "https://kyss.ryzom.com/file/v4.0/files%2Ftkinter-3.8.zip"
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
	pp = Path(sys.executable).parent
	rm_dirs = [pp / "kyss", pp / "webview"]
	rm_files = glob.glob(str(pp / "pywebview-*.egg-info"))+glob.glob(str(pp / "lib/python3.9/site-packages/kyss-*.egg-info"))
	for rm_dir in rm_dirs:
		if rm_dir.exists():
			print(f"Remove {rm_dir}...")
			shutil.rmtree(rm_dir)

	for rm_file in rm_files:
		if rm_file.exists():
			print(f"Remove {rm_file}...")
			os.remove(rm_file)

kyss_wheel = "https://kyss.ryzom.com/whl/v4.0"
tmp_path = os.path.join(tempfile.gettempdir(), f"kyss-4.0-py3-none-any.whl")
with open(tmp_path, "wb") as f:
	response = http.request("GET", kyss_wheel, preload_content=False)
	if response.status != 200:
		print(f"Error downloading {kyss_wheel}: HTTP {response.status}")
	else:
		for chunk in response.stream(8192):
			f.write(chunk)
		response.release_conn()

subprocess.run([sys.executable, "-m", "pip", "install", f"{tmp_path}[DIST]"])
os.unlink(tmp_path)

if platform.system() == "Darwin":
	from kyss.installer_macos import sign_and_clean
	sign_and_clean(Path(sys.executable).parent.parent)

print("[KYSS] >>> Restart")