import os
import sys
import pkgutil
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
		Module.modules["Updater"] = self
		gl = gitlab.Gitlab("https://gitlab.com")
		project = gl.projects.get(19710616)
		last_local_commit_date = self.getConfig("repository", "last_commit_date")
		if not last_local_commit_date:
			last_local_commit_date = "2020-01-01"

		last_commit_time = datetime.datetime.fromisoformat(last_local_commit_date)
		if not last_local_commit_date:
			commits = project.commits.list(ref="master")[1:]
		else:
			commits = project.commits.list(since=last_local_commit_date)[:-1]
		print(commits)
		if not commits:
			self.log("Up to date !")
			self.setHtml("footer", "Up to date !<br />%s" % last_commit_time.strftime('%x %X'))#last_local_commit_date)
		else:
			self.setConfig("repository", "last_commit_date", commits[0].committed_date)

		updated_files = {}
		for commit in commits:
			try:
				last_commited_files = project.files.raw(".last_commited_files", ref=commit.id)
			except:
				continue
			for line in last_commited_files.decode("utf-8").split("\n"):
				if line and not line[3:] in (".last_commited_files", "VERSION"):
					updated_files[line[3:]] = line[:3].strip()
		
		for name, state in updated_files.items():
			self._updateFile(project, name, state)
