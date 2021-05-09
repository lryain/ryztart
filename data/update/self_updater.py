import os
import sys
import time
import json
import shutil
import hashlib
import urllib3
import certifi
import platform

def c(name):
	codes = {"red": "31", "green": "32", "yellow": "33", "blue": "34", "magenta": "35", "cyan": "36", "white": "37", "reset": "39"}
	return "\033["+codes[name]+"m"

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

	def getTranslations(self, lang, src, default=None):
		if default:
			i18n_sentences = default.copy()
		else:
			i18n_sentences = {}
		if src[:8] == "https://": # downloadable file
			http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED", ca_certs=certifi.where())
			response = http.request("GET", src, preload_content=False)
			if response.status == 200:
				for line in response.read().decode("utf-8").split("\n"):
					if line:
						i18n_fullname, i18n_sentence = line.split("\t", 2)
						i18n_module, i18n_name = i18n_fullname.split(".")
						if not i18n_module in i18n_sentences:
							i18n_sentences[i18n_module] = {}
						if i18n_sentence != "[]":
							i18n_sentences[i18n_module][i18n_name] = i18n_sentence[1:-1]
		return i18n_sentences
		
	def run(self, kyss=None):
		if os.path.isdir(os.path.abspath(os.path.dirname(sys.argv[0]))+"/.git"):
			if kyss:
				# In dev mode, download the translations
				and "wk" in kyss.langs:
					wk_sentences = self.getTranslations("wk", kyss.langs["wk"])
			
				for lang, src in kyss.langs.items():
					if lang != "wk" and lang != "default":
						i18n_sentences = self.getTranslations("wk", src, wk_sentences)
						for i18n_module, i18n_lines in i18n_sentences.items():
							i18n_path = os.path.join("data", "i18n", lang)
							if not os.path.isdir(i18n_path):
								os.makedirs(i18n_path)
							with open(i18n_path+os.sep+i18n_module+".data", "w") as f:
								f.write(json.dumps(i18n_lines))
		return False

		# The Gitlab way to update Kyss App
		files_infos = []
		files_hashes = []
		if self.params["update_url"] == "https://gitlab.com":
			import gitlab
			try:
				gl = gitlab.Gitlab("https://gitlab.com")
				project = gl.projects.get(self.params["update_project"])
			
				files_infos = project.files.raw("files.info", ref=self.params["update_branch"]).decode("utf-8").split("\n")
				files_hashes = project.files.raw("files.sha1", ref=self.params["update_branch"]).decode("utf-8").split("\n")
			except:
				self.error("Gitlab not available")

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
		return True