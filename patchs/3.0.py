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
	kyss_dir = Path(sys.executable).parent / "lib/python3.9/site-packages/kyss/"
	kyss_egg_info = Path(sys.executable).parent / "lib/python3.9/site-packages/kyss-3.0-py3.9.egg-info"
	if kyss_dir.exists():
		print(f"Remove {kyss_dir}...")
		shutil.rmtree(kyss_dir)

	if kyss_egg_info.exists():
		print(f"Remove {kyss_egg_info}...")
		os.remove(kyss_egg_info)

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
	# Sign all .so files ad-hoc after install
	site_packages = Path(sys.executable).parent / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages"
	for so in site_packages.rglob("*.so"):
		subprocess.run(["codesign", "--force", "--sign", "-", str(so)], check=False)
	subprocess.run(["xattr", "-rd", "com.apple.quarantine", str(site_packages)], check=False)

print("[KYSS] >>> Restart")