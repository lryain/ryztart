import os
import sys
import shutil
import hashlib
import gitlab

class SelfUpdater():

	def __init__(self, progress, colors):
		self.progress = progress
		self.colors = colors
	
	def log(self, log):
		print(self.colors("green"), "[SelfUpdater]", log, self.colors("reset"))

	def warning(self, log):
		print(self.colors("magenta"), "[SelfUpdater]", log, self.colors("reset"))

	def error(self, log):
		print(self.colors("red"), "[SelfUpdater]", log, self.colors("reset"))


	
	def run(self):
		if os.path.isdir(os.path.abspath(os.path.dirname(sys.argv[0]))+"/.git"):
			self.progress.setValue(101, "DEVELOPER GIT PROJECT\n-- no update --")
			self.progress.stop()
			return

		gl = gitlab.Gitlab("https://gitlab.com")
		project = gl.projects.get(19710616)

		files_infos = project.files.raw("files.info", ref="master").decode("utf-8").split("\n")
		files_hashes = project.files.raw("files.sha1", ref="master").decode("utf-8").split("\n")
		#with open("files.info") as f:
		#	files_infos = f.read().split("\n")
		#with open("files.sha1") as f:
		#	files_hashes = f.read().split("\n")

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
						os.remove(infos[0]+".tmp")
				elif need_log:
					self.log("OK")

				# Update modification time
				stats = os.stat(infos[0])
				os.utime(infos[0], (int(infos[2]), int(infos[2])))
				stats = os.stat(infos[0])
			done += 1

		self.progress.setValue(101, "-- updated --")
		self.progress.stop()
