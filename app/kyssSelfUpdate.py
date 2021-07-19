########################################################################
#     ┏┓┏━┓━━━━━━━━━━━━━
#     ┃┃┃┏┛━━━━━━━━━━━━━
#     ┃┗┛┛━┏┓━┏┓┏━━┓┏━━┓
#     ┃┏┓┃━┃┃━┃┃┃━━┫┃━━┫
#     ┃┃┃┗┓┃┗━┛┃┣━━┃┣━━┃
#     ┗┛┗━┛┗━┓┏┛┗━━┛┗━━┛
#     ━━━━━┏━┛┃━━━━━━━━━
#     ━━━━━┗━━┛━━━━━━━━━
#     
# This file is part of the Kyss project (https://gitlab.com/ulukyn/kyss).
# Copyright (c) 2020 Nuno Gonçalves (Ulukyn).
# 
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, version 3.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
# General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <http://www.gnu.org/licenses/>.
#

import os
import json
import shutil
import hashlib
import urllib3
import certifi


from kyssUtils import KyssUtils
k = KyssUtils("KyssSelfUpdate")

class KyssSelfUpdate:
	
	def run(self, progress, params, packages, installer, install_dir):
		if not "update_project" in params:
			self.error("No project for update system")
			return
		project_name = params["update_project"]
	
		if not "update_branch" in params:
			branch_name = "main"
		else:
			branch_name = params["update_branch"]
			
		if not install_dir:
			install_dir = os.path.abspath(os.getcwd()+os.sep+"..")
		k.log("SelfUpdating in folder : {}".format(install_dir))
		files_infos = []
		files_hashes = []
		files_rm = []
		if params["update_url"] == "https://gitlab.com":
			k.log("Getting files from gitlab {}/{}".format(project_name, branch_name))
			import gitlab
			try:
				gl = gitlab.Gitlab("https://gitlab.com")
				project = gl.projects.get(project_name)
				files_infos = project.files.raw("files.info", ref=branch_name).decode("utf-8").split("\n")
				files_hashes = project.files.raw("files.sha1", ref=branch_name).decode("utf-8").split("\n")
				files_rm = project.files.raw("files.rm", ref=branch_name).decode("utf-8").split("\n")
			except:
				k.error("Gitlab not available")

		for filename in files_rm:
			if os.path.isfile(filename):
				progress.setValue(10, "Removing File {}...".format(filename))
				k.log("Removing {}...".format(filename))
				os.remove(filename)
			elif os.path.isdir(filename):
				os.rmdir(filename)

		files_sha1 = {}
		for files_hash in files_hashes:
			sline = files_hash.split(" ")
			if len(sline) == 2:
				files_sha1[sline[1]] = sline[0]

		total = len(files_infos)
		processed = 0 
		for file_info in files_infos:
			infos = file_info.split(" ")
			processed += 1
			
			if len(infos) > 2 and infos[0][-4:] != ".tmp" and not "__pycache__" in infos[0] and infos[0] != "kyss.py" and infos[0] != "kyss.py.bak":
				need_log = False
				update_it = False
				if os.path.isfile(infos[0]):
					stats = os.stat(infos[0])
					if int(infos[1]) != stats.st_size or int(infos[2]) != stats.st_mtime:
						if int(infos[1]) != stats.st_size:
							k.log("{} size diff: {} vs {}...".format(infos[0], stats.st_size, infos[1]))
							update_it = True
				else:
					update_it = True

				if update_it and infos and infos[0] in files_sha1:
					progress.setValue(round((90*processed)/total), "Updating File {}...".format(infos[0]))
					k.log("Updating {}...".format(infos[0]))
					
					dirname = os.path.dirname(infos[0])
					if dirname and not os.path.isdir(dirname):
						k.log("Creating folder {}".format(dirname))
						os.makedirs(dirname)

					try:
						with open(infos[0]+".tmp","wb") as f:
							# It's gitlab path, please keep "/" and don't use os.sep
							project.files.raw("app/"+infos[0], ref=branch_name, streamed=True, action=f.write)
					except:
						continue

					with open(infos[0]+".tmp", "rb") as f:
						downloaded_sha1 = hashlib.sha1(f.read()).hexdigest()
					
					if downloaded_sha1 == files_sha1[infos[0]]:
						k.log("Patched successfuly!")
						shutil.copyfile(infos[0]+".tmp", infos[0])
					else:
						#Todo: manage this error better
						k.error("Patched corrumpted...")
					
					try:
						os.remove(infos[0]+".tmp")
					except:
						pass

				# Update modification time
				stats = os.stat(infos[0])
				os.utime(infos[0], (int(infos[2]), int(infos[2])))
				stats = os.stat(infos[0])
		k.log("Starting Installer '{}' checking...".format(installer))
		installer.check(packages, progress, install_dir)


	def getTranslations(self, lang, src, default=None):
		if default:
			i18n_sentences = default.copy()
		else:
			i18n_sentences = {}
		if src[:8] == "https://": # downloadable file
			http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED", ca_certs=certifi.where())
			try:
				response = http.request("GET", src, preload_content=False)
			except:
				return
			if response.status == 200:
				mode = "single"
				for line in response.read().decode("utf-8").replace("\r", "").split("\n"):
					if line:
						if mode == "single":
							i18n_fullname, i18n_sentence = line.split("\t", 2)
							if "." in i18n_fullname:
								i18n_module, i18n_name = i18n_fullname.split(".")
							else:
								i18n_module = ""
								i18n_name = i18n_fullname
							if i18n_sentence[-1] == "]":
								if not i18n_module in i18n_sentences:
									i18n_sentences[i18n_module] = {}
								if i18n_sentence != "[]":
									i18n_sentences[i18n_module][i18n_name] = i18n_sentence[1:-1]
							else:
								mode = "multi"
						else:
							if line[-1] == "]":
								mode = "single"
								i18n_sentence += line[1:]
								i18n_sentence = i18n_sentence.replace("\\n", "\n")
								if not i18n_module in i18n_sentences:
									i18n_sentences[i18n_module] = {}
								if i18n_sentence != "[]":
									i18n_sentences[i18n_module][i18n_name] = i18n_sentence[1:-1]
							else:
								i18n_sentence += line[1:]
		return i18n_sentences


	def updateI18n(self, kyss):
		if "wk" in kyss.langs:
			wk_sentences = self.getTranslations("wk", kyss.langs["wk"])
		
		for lang, src in kyss.langs.items():
			if lang != "wk" and lang != "default":
				i18n_sentences = self.getTranslations("wk", src, wk_sentences)
				for i18n_module, i18n_lines in i18n_sentences.items():
					i18n_path = os.path.join("data", "i18n", lang)
					if not os.path.isdir(i18n_path):
						os.makedirs(i18n_path)
					if i18n_module:
						with open(i18n_path+os.sep+i18n_module+".data", "w") as f:
							f.write(json.dumps(i18n_lines))








