import os
import sys
import time
import shutil
import hashlib
import platform
import subprocess
from subprocess import PIPE, Popen

def c(name):
	codes = {"red": "31", "green": "32", "yellow": "33", "blue": "34", "magenta": "35", "cyan": "36", "white": "37", "reset": "39"}
	return "\033["+codes[name]+"m"


class KyssZenityProgress():

		def open(self):
			self.p = Popen(["zenity", "--progress", "--percentage=0", "--text=Updating..", "--auto-close=1", "--title=Kyss Self Updater"], stdin=PIPE, stdout=PIPE)
		
		def checkAvailability(self):
			result = subprocess.run(["zenity", "--help"], capture_output=True)
			return result.returncode == 0
		
		def setValue(self, value, message=""):
			self.p.stdin.write(('%d\n' % value).encode())
			self.p.stdin.write(('# %s\n' % message).encode())
			self.p.stdin.flush()
			print(c("green")+"{}%".format(value)+c("green"), message, c("reset"))
		
		def setLabel(self, text):
			self.setValue(50, text)
		
		def stopIn(self, timer=""):
			self.setValue(100)
			print("finished")

		def wait(self):
			self.p.wait()


class KyssPrintProgress():
				
	def setValue(self, value, message):
		print(c("green")+"{}%".format(value)+c("green"), message, c("reset"))
	
	def stopIn(self, timer):
		print("finished")
	
	def wait(self):
		pass


class KyssUpdater():

	def __init__(self, params, progress):
		self.params = params
		self.progress = progress
	
	def log(self, log):
		print(c("green"), "[SelfUpdater]", log, c("reset"))

	def warning(self, log):
		print(c("magenta"), "[SelfUpdater]", log, c("reset"))

	def error(self, log):
		print(c("red"), "[SelfUpdater]", log, c("reset"))

	
	def run(self):
		if os.path.isdir(os.path.abspath(os.path.dirname(sys.argv[0]))+"/.git"):
			self.progress.setValue(50, "DEVELOPER GIT PROJECT\n-- no update --")
			return

		# The Gitlab way to update Kyss App
		if self.params["update_url"] == "https://gitlab.com":
			import gitlab
			gl = gitlab.Gitlab("https://gitlab.com")
			project = gl.projects.get(self.params["update_project"])
			
			files_infos = project.files.raw("files.info", ref=self.params["update_branch"]).decode("utf-8").split("\n")
			files_hashes = project.files.raw("files.sha1", ref=self.params["update_branch"]).decode("utf-8").split("\n")
		else:
			files_infos = []
			files_hashes = []

		files_sha1 = {}
		for files_hash in files_hashes:
			sline = files_hash.split(" ")
			if len(sline) == 3:
				files_sha1[sline[2]] = sline[0]

		total = len(files_infos)
		done = 0
		for file_info in files_infos:
			infos = file_info.split(" ")
			self.progress.setValue(round((100*done)/total), "Updating File {}...".format(infos[0]))

			if len(infos) > 2 and infos[0][-4:] != ".tmp" and not "__pycache__" in infos[0]:
				need_log = False
				local_sha1 = ""
				if os.path.isfile(infos[0]):
					stats = os.stat(infos[0])
					if int(infos[1]) != stats.st_size or int(infos[2]) != stats.st_mtime:
						if int(infos[1]) != stats.st_size:
							self.warning("{} size error: {} vs {}...".format(infos[0], stats.st_size, infos[1]))
						else:
							self.warning("{} mtime error: {} vs {}...".format(infos[0], stats.st_mtime, infos[2]))
						
						with open(infos[0], "rb") as f:
							local_sha1 = hashlib.sha1(f.read()).hexdigest()
						need_log = True
				else:
					local_sha1 = "no file"
				
				if local_sha1 and infos and infos[0] in files_sha1 and local_sha1 != files_sha1[infos[0]]:
					self.error("{} Sha1 differs, updating...".format(infos[0]))
					
					dirname = os.path.dirname(infos[0])
					if not os.path.isdir(dirname):
						os.makedirs(dirname)

					with open(infos[0]+".tmp","wb") as f:
						project.files.raw(infos[0], ref="master", streamed=True, action=f.write)

					with open(infos[0]+".tmp", "rb") as f:
						downloaded_sha1 = hashlib.sha1(f.read()).hexdigest()
					
					if downloaded_sha1 == files_sha1[infos[0]]:
						self.log("Patched successfuly!")
						shutil.copyfile(infos[0]+".tmp", infos[0])
					else:
						#Todo: manage this error better
						self.error("Patched corrumpted...")
					try:
						os.remove(infos[0]+".tmp")
					except:
						pass
				elif need_log:
					self.log("OK")

				# Update modification time
				stats = os.stat(infos[0])
				os.utime(infos[0], (int(infos[2]), int(infos[2])))
				stats = os.stat(infos[0])
			done += 1