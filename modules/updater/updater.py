import os
import sys
import pkgutil
import shutil
import gitlab
import base64
import locale
import datetime
import hashlib
from pathlib import Path

from module import Module

locale.setlocale(locale.LC_ALL, "")

class Updater(Module):

	def getUsedZones(self):
		return {"footer": 1}

	def _updateFile(self, project, name, state):
		# TODO : Manage state
		return
		if not Module.args.skip_update == 1:
			self.log("UPDATING [%s] '%s'" % (state, name))
			try:
				file_info = project.files.get(name, ref="master")
				content = base64.b64decode(file_info.content)
				if file_info.content_sha256 == hashlib.sha256(content).hexdigest():
					self.log("	hash is valid => writing")
					with open(name, "wb") as f:
						f.write(content)
					
			except Exception as e:
				print("Error: %s" % e)
			self.log("	DONE")
		else:
			self.log("SKIPING UPDATE OF [%s] '%s'" % (state, name))
	
		return
		
		
		for item in items:
			content = ""
			destination = ""
			
			if item["path"] == "modules/"+name+"/__init__.py":
				try:
					file_info = project.repository_blob(item["id"])
					content = base64.b64decode(file_info["content"])
					if file_info["size"] == len(content):
						destination = "modules/"+name+"/__init__.py"
				except Exception as e:
					print("Error: %s" % e)
			
			elif item["path"] == "modules/module.py" and not self.updated_module_file:
				try:
					file_info = project.repository_blob(item["id"])
					content = base64.b64decode(file_info["content"])
					if file_info["size"] == len(content):
						destination = "modules/module.py"
						self.updated_module_file = True
				except Exception as e:
					print("Error: %s" % e)
			
			if destination:
				with open(destination, "wb") as f:
					f.write(content)

	def updateModules(self):
		if os.path.isdir(os.path.abspath(os.path.dirname(sys.argv[0]))+"/.git"):
			self.log("DEVELOPER GIT PROJECT")
			self.log("-- no update --")
			return

		try:
			Module.modules["Updater"] = self
			gl = gitlab.Gitlab("https://gitlab.com")
			project = gl.projects.get(19710616)
			
			files_infos = project.files.raw("files.info", ref="master").decode("utf-8").split("\n")
			files_hashes = project.files.raw("files.sha1", ref="master").decode("utf-8").split("\n")
			
			files_sha1 = {}
			for files_hash in files_hashes:
				sline = files_hash.split(" ")
				if len(sline) == 3:
					files_sha1[sline[2]] = sline[0]
			
			for file_info in files_infos:
				infos = file_info.split(" ")
				if infos[0][-4:] != ".tmp":
					local_sha1 = ""
					if os.path.isfile(infos[0]):
						stats = os.stat(infos[0])
						if int(infos[1]) != stats.st_size or int(infos[2]) != stats.st_mtime:
							if int(infos[1]) != stats.st_size:
								print("{} Have bad size, checking sha1...".format(infos[0]), end=" ")
							else:
								print("{} Have bad mtime, checking sha1...".format(infos[0]), end=" ")
							
							with open(infos[0], "rb") as f:
								local_sha1 = hashlib.sha1(f.read()).hexdigest()
					else:
						local_sha1 = "no file"
							
					if local_sha1 and local_sha1 != files_sha1[infos[0]]:
						print("{} Sha1 differs, updating...".format(infos[0]), end=" ")
						
						with open(infos[0]+".tmp","wb") as f:
							project.files.raw(infos[0], ref="master", streamed=True, action=f.write)

						with open(infos[0]+".tmp", "rb") as f:
							downloaded_sha1 = hashlib.sha1(f.read()).hexdigest()
						
						print("checking...", end=" ")
						if downloaded_sha1 == files_sha1[infos[0]]:
							print("GOOD!")
							shutil.copyfile(infos[0]+".tmp", infos[0])
						else:
							print("ERROR! keeping old file!")
						os.remove(infos[0]+".tmp")
					else:
						print("File is ok")
					# Update modification time
					os.utime(infos[0], (int(infos[2]), int(infos[2])))

		except Exception as inst:
			print("Error in update!", sys.exc_info())
