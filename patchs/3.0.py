import os
import sys
import platform

# Clean files
for file in ["AppRun", "app/kyss.py", "app/data/app.ini"]:
	if os.path.isfile(".."+os.sep+file):
		os.remove(".."+os.sep+file)

# Restart
if platform.system() == "Linux":
	os.execvp("../ryztart", ["ryztart"])
	sys.exit(0)