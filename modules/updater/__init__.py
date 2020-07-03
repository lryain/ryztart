import os
import sys
import pkgutil
import gitlab
import base64
import locale
import datetime
from pathlib import Path

from module import Module

locale.setlocale(locale.LC_ALL, locale.getdefaultlocale())

class Updater(Module):

	def getUsedZones(self):
		return {"footer": 1}

	def _updateModule(self, project, name):
		for item in items:
			content = ""
			destination = ""
			
			if item["path"] == "modules/"+name+"/__init__.py":
				print(name)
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
		print(last_local_commit_date)
		last_commit_time = datetime.datetime.fromisoformat(last_local_commit_date)
		if not last_local_commit_date:
			commits = project.commits.list(ref="master")[1:]
		else:
			commits = project.commits.list(since=last_local_commit_date)[:-1]
	
		if not commits:
			self.log("Up to date !")
			self.setHtml("footer", "Up to date !<br />%s" % last_commit_time.strftime('%x %X'))#last_local_commit_date)
		else:
			self.setConfig("repository", "last_commit_date", commits[0].committed_date)

		return

		updated_files = {}
		for commit in commits:
			for line in project.files.raw(".last_commited_files", ref=commit.id).decode("utf-8").split("\n"):
				if line:
					updated_files[line[3:]] = line[:3].strip()
		print(updated_files)
		
		
		return
		
		commits = project.commits.list(ref="master")
		print(commits[1])
		last_remote_commit = commits[0].id

		print(commits)
		items = project.repository_tree(ref="master")
		for item in items:
			if item["name"] == ".last_commited_files":
				file_info = project.files.get(item["name"], ref="master")
				print(file_info)

		
		
		if last_local_commit != last_remote_commit:
			# Update all files
			try:
				items = project.repository_tree(path="modules", ref="master", recursive=True)
			except:
				items = []
			
			for item in items:
				print(item)
				spath = item["path"].split("/")
			
				if spath[0] == "modules":
					print("Updating module: %s" % item)
					#self._updateModule(project, item["path"])
