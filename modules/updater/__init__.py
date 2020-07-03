import os
import sys
import pkgutil
import gitlab
import base64
from pathlib import Path

from module import Module

sys.path.append(os.path.dirname(__file__))

class Updater(Module):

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
		gl = gitlab.Gitlab("https://gitlab.com")
		project = gl.projects.get(19710616)
		items = project.repository_tree(ref="master")
		for item in items:
			if item["name"] == ".last_commited_files":
				file_info = project.files.blame(item["name"], ref="master")
				print(file_info)
				
				
		commits = project.commits.list(ref_name="master") 
		last_remote_commit = commits[0].id

		last_local_commit = self.getConfig("repository", "last_commit")
		if not last_local_commit:
			last_local_commit = commits[-1].id
		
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
