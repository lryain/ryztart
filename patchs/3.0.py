import os

# Clean files
for file in ["AppRun", "app/kyss.py", "app/data/app.ini"]:
	if os.path.isfile(".."+os.sep+file):
		os.remove(".."+os.sep+file)
