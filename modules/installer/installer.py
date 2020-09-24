import os
import sys
import platform
import glob
import hashlib
import xml.etree.ElementTree as ET
import lzma
import appdirs
import threading
import subprocess
import configparser

from os import path as p

from module import Module, ConfigIni

XML_VERSION = 0
XML_FILESIZE = 1
XML_7ZFILESIZE = 2
XML_FILETIME = 3
XML_PATCHSIZE = 4

def toRyzomPatchHex(xml_version):
	final = ""
	for i in range(5):
		h = hex(xml_version[5+i]).split("x")[-1].zfill(8)
		final += h[6:8]+h[4:6]+h[2:4]+h[0:2]
	return final


def getClientName():
	if platform.system() == "Darwin":
		client_name = "ryzom_client"
	elif platform.system() == "Linux":
		client_name = "ryzom_client"
	else:
		client_name = "ryzom_client_r.exe"
	return client_name

class ClientInstaller(Module):

	def _removePatchFromList(self, filename):
		i = 0
		keep_to_patch = 0
		for i in range(len(self.patches_to_do)):
			if filename == self.patches_to_do[i][0]:
				self.patches_to_do[i][0] = ""
			if self.patches_to_do[i][0] != "":
				keep_to_patch += 1
		return keep_to_patch

	def downloadAndInstallFile(self, patch_live_url, eid, filename, patches, last_version, destination, unpack_to=""):
		self.pool_sema.acquire()
		keep_to_patch = 1
		download = patches == []
		if patches:
			print("File need patches")
			
			rd = (144-255) / len(patches)
			vd = (238-165) / len(patches)
			bd = (144-0) / len(patches)
			
			r = 255
			v = 165
			b = 0
			self.setE("installer_status_%d" % eid, "<span style='color: orange'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
			for patch in patches:
				url = patch_live_url+"%05d/%s_%05d.patch" % (int(patch[XML_VERSION]), os.path.splitext(filename)[0], int(patch[XML_VERSION]))
				content = self.downloadFile(url);
				if content == None:
					self.setE("installer_status_%d" % eid, "<span style='color: red'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
					download = True
					break
					
				with open(destination+"/unpack/"+filename+".patch", "wb") as f:
					f.write(content)
				
				if os.path.isfile(destination+"/unpack/"+filename):
					os.remove(destination+"/unpack/"+filename)
				result = subprocess.call(["modules/installer/ryzom_client_patcher", "-p", destination+"/unpack/"+filename+".patch", "-s", destination+"/data/"+filename, "-d", destination+"/unpack/"+filename])
				if result == 0:
					os.remove(destination+"/unpack/"+filename+".patch")
					os.remove(destination+"/data/"+filename)
					os.rename(destination+"/unpack/"+filename, destination+"/data/"+filename)
					if not unpack_to:
						#self.setE("installer_status_%d" % eid, "<span style='color: lightgreen'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
						self.setE("installer_status_%d" % eid, "<span style='color: rgb(%d,%d,%d)'>&#9632;</span><span class='tooltip'>%s</span>" % (round(r), round(v), round(b), filename))

					print("File patched successfully to version: %s", patch[XML_VERSION])
				else:
					print("ERRRRRRRRRRRRORRRR in patch !!!!!")
					self.setE("installer_status_%d" % eid, "<span style='color: red'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
					download = True
					break
				r += rd
				v += vd
				b += bd

		if download:
			self.setE("installer_status_%d" % eid, "<span style='color: orange'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
			print("Download complete file")
			url = patch_live_url+"%05d/%s.lzma" % (int(last_version[XML_VERSION]), filename)
			print(url)
			content = self.downloadFile(url);
			if content == None:
				self.setE("installer_status_%d" % eid, "<span style='color: red'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
				return
			
			with open(destination+"/unpack/"+filename, "wb") as f:
				f.write(lzma.decompress(content))

			with open(destination+"/unpack/"+filename, "rb") as f:
				local_sha1 = hashlib.sha1(f.read()).hexdigest()
			
			if local_sha1 == toRyzomPatchHex(last_version): #Nice! The file are correct, move it on data
				print("NICE for "+filename)
				os.replace(destination+"/unpack/"+filename, destination+"/data/"+filename)
				if not unpack_to:
					self.setE("installer_status_%d" % eid, "<span style='color: lightgreen'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
					keep_to_patch = self._removePatchFromList(filename)
			else:
				# Todo: manage error message
				print("[%s]-[%s]" % (local_sha1, toRyzomPatchHex(last_version)))
				self.setE("installer_status_%d" % eid, "<span style='color: red'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
				unpack_to = False
			print(eid, self.workers)
			self.workers[eid] = None


		if unpack_to:
			print("unpack %s to %s" % (filename, unpack_to))
			result = subprocess.call(["modules/installer/ryzom_client_patcher", "-u", destination+"/data/"+filename, "-d", destination+unpack_to[1:]])
			if result == 0:
				print("unpack ok")
				self.setE("installer_status_%d" % eid, "<span style='color: lightgreen'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
				keep_to_patch = self._removePatchFromList(filename)
			else:
				print("BAD !!!!!", result)
				self.setE("installer_status_%d" % eid, "<span style='color: red'>&#9632;</span><span class='tooltip'>%s</span>" % filename)

		self.pool_sema.release()
		print("keep", self.patches_to_do)
		if not keep_to_patch:
			self._setReadyToPlay()

	def _setReadyToPlay(self):
		self.setE("installer-button", "PLAY")
		self.setupE("installer-button", "onclick", "function() {{ pywebview.api.run('installer', 'Play', '') }}")
		self.setE("installer-infos", "Ryzom is up to date")


	def getPatchList(self, domain):
		# Get the patch version
		patch_live_url = self.getPatchLiveUrl(domain)
		url = patch_live_url + "%s.version" % domain
		
		patch_version = int(self.downloadFile(url).decode("utf-8").split(" ")[0])
		#self.setE("installer-infos", "Last Ryzom ({}) version = {}".format(domain, patch_version))
		xml = self.downloadFile(patch_live_url+"%05d/ryzom_%05d_debug.xml" % (patch_version, patch_version))
		root = ET.fromstring(xml)
		total_files = 0
		files = {}
		for x in root.findall("_Files/_Files"):
			versions = []
			for v in x.findall("_Versions"):
				values = []
				for val in v:
					values.append(int(val.get("value")))
				versions.append(values)
			files[x[0].get("value")] = versions
			total_files += 1
		
		unpack_files = {} #Get bnp to unpack
		for x in root.findall("_Categories/_Category"):
			bnp_name = ""
			for v in x.findall("_Files"):
				bnp_name = v.get("value")

			for v in x.findall("_UnpackTo"):
				unpack_files[bnp_name[:-4]+"_.ref"] = v.get("value") #Unpack .ref files, not the bnps
		
		return (patch_version, files, total_files, unpack_files)

	def getPatchLiveUrl(self, domain):
		if domain == "ryzom_dev":
			return "https://yubo.ryzom.com/patch_live/"
		return "https://gingo.ryzom.com/patch_live/"


	def udpateFiles(self, domain):
		self.id = "installer"
		self.pool_sema = threading.BoundedSemaphore(value=10)
		self.setE("installer-infos", "")
		for filename, patches_needed, version, unpack_to in self.patches_to_do:
			if filename:
				self.addToE("installer-infos", "<div id='installer_status_%d' class='installer-file' style='float: left'>&#9633;<span class='tooltip'>%s</span></div>" % (len(self.workers), filename[:-4]))
				worker = threading.Thread(name = "Thread#%s" % filename, target=self.downloadAndInstallFile, args=(self.getPatchLiveUrl(domain), len(self.workers), filename, patches_needed, version, self.patch_destination, unpack_to))
				self.workers.append(worker)
				worker.start()

	def checkNeedUpdate(self, destination, domain):
		self.id = "installer"
		if not os.path.isdir(destination+"/data"):
			os.makedirs(destination+"/data")

		if not os.path.isdir(destination+"/unpack"):
			os.makedirs(destination+"/unpack")
		
		# Get local patch version
		#print(self.modules["Ryzomcfg"].getCfg(destination+"/client_default.cfg").printAll())
		
		patch_version, files, total_files, unpack_files = self.getPatchList(domain)
		self.workers = []
		i = len(files.items())+1
		patches_to_do = []
		
		ryzom_platforms = {"Linux": "linux", "Darwin" : "osx", "Windows": "win"}
		ryzom_architectures = {"Linux": ("32", "64"), "Windows": ("32", "64"), "Darwin": ("", "")}
		
		if platform.system() == "Darwin":
			exedll_name = "exedll_osx_.ref"
		elif platform.machine() == "x86_64":
			exedll_name = "exedll_"+ryzom_platforms[platform.system()]+"64_.ref"
		else:
			exedll_name = "exedll_"+ryzom_platforms[platform.system()]+"32_.ref"
	
		total_size = 0
		all_files = files.items()
		
		self.setE("installer-infos", self.getTemplate("progression"))
		self.setupE("installer-progress", "style.width", "\"{}px\"".format(total_files))
			
		for filename, versions in all_files:
			i -= 1
			self.setupE("installer-progress-bar", "style.width", "\"{}px\"".format(total_files-i))
			version = versions[-1]
			total_size += version[2]
			if (filename[:6] != "exedll" or filename == exedll_name) and not filename in ("fonts.bnp", "packedsheets.bnp", "cfg.bnp", "examples.bnp", "user.bnp"):
				#print(i, filename, version[2])
				destination_file = destination+"/data/%s" % filename
				if not os.path.isfile(destination_file): # create an empty file who will be patched
					f = open(destination_file, "wb")
					f.close()

				print(destination_file)
				stats = os.stat(destination_file)
				
				if filename[-4:] == ".ref" or version[1] != stats.st_size or version[3] != stats.st_mtime: # something wrong with this file (size, mtime or both)
					with open(destination+"/data/%s" % filename, "rb") as f:
						local_sha1 = hashlib.sha1(f.read()).hexdigest()
					have_version = None
					vers = versions[-1]
					remote_sha1 = toRyzomPatchHex(vers)
					
					if remote_sha1 == local_sha1: # in this case, mtime are different but it's the same file. So, we update the mtime
						os.utime(destination+"/data/%s" % filename, (version[3], version[3]))
						print("Same sha1")
						continue
					
					for v in range(len(versions) - 1): # get the version of the file (if possible)
						vers = versions[v]
						remote_sha1 = toRyzomPatchHex(vers)
						if remote_sha1 == local_sha1:
							have_version = v+1
							break
					
					patches_needed = []

					if have_version:
						print("Have version: %s" % versions[have_version-1][XML_VERSION])
						size_of_all_patches = 0
						for v in range(len(versions)-have_version):
							print(versions[have_version+v][XML_VERSION], end=", ")
							patches_needed.append(versions[have_version+v])
							size_of_all_patches += int(versions[have_version+v][XML_PATCHSIZE])
						
						if int(versions[-1][XML_7ZFILESIZE]) < size_of_all_patches: # The sum of all patches are higher than the 7z file. So don't use patchs!
							print("Better download complete file")
					else:
						print("File not found in versions: %s" % filename)
					
					unpack_to = ""
					if filename in unpack_files:
						unpack_to = unpack_files[filename]
	
					patches_to_do.append([filename, patches_needed, versions[-1], unpack_to])
		
		if patches_to_do:
			self.patches_to_do = patches_to_do
			self.patch_destination = destination
			self.setE("installer-button", "UPDATE")
			self.setupE("installer-button", "onclick", "function() {{ pywebview.api.run('installer', 'Update', '{}') }}".format(domain))
			self.setE("installer-infos", "{} files need update".format(len(patches_to_do)))
		else:
			self._setReadyToPlay()

	def _stop(self):
		return
		for worker in self.workers:
			if worker:
				worker.StopAsked = True
	
	def printAllSha1(self, dirs):
		# This would print all the files and directories
		for file in dirs:
			if file[-4:] == ".bnp":
				BUF_SIZE = 655360000
				sha1 = hashlib.sha1()
				with open(path+"/"+file, "rb") as f:
					while True:
						data = f.read(BUF_SIZE)
						if not data:
							break
						sha1.update(data)
				print("%s = %s" % (file, sha1.hexdigest()))

	def getDomainFromClientCfg(self, filename):
		domain = "ryzom_live"
		if os.path.isfile(filename):
			with open(filename) as f:
				lines = f.read().split("\n")
				app_line = ""
				mode = ""
				for line in lines:
					if mode == "application":
						app_line += line
						mode = "end"
					elif mode == "end":
						app_line += line
						break
					elif line[:11] == "Application":
						mode = "application"
						print(line)
						app_line = line
				if app_line:
					domain = app_line.split("\"")[1]
		return domain

	def checkInstallation(self, path):
		client_name = getClientName()
		return os.path.isdir(path+"/cfg/") and os.path.isdir(path+"/data/") and os.path.isfile(path+"/client_default.cfg") and os.path.isfile(path+"/"+client_name)


class Installer(Module):

	def getUsedZones(self):
		self.clientIntaller = ClientInstaller()
		return {"main": 99}

	def getDomainName(self, name):
		domains = {"ryzom_live" : "Atys", "ryzom_dev" : "Yubo", "ryzom_test" : "Gingo"}
		if name in domains:
			return domains[name]
		return "Atys"
		
	def selectServer(self, domain):
		print("domain", domain)
		ini_path = appdirs.user_data_dir("Ryzom", "", roaming=False)
		if os.path.isfile(ini_path+"/ryzom.ini"): # Ryztart ini
			ryzom_path = self.config.get(domain, "location")
			self.showE("installer-add-server")
		elif os.path.isfile(ini_path+"/ryzom_installer.ini"): # Ryzom installer ini
			ryzom_path = self.config.get("common", "installation_directory")+"/"+domain
			self.hideE("installer-add-server")
		self.ryzom_path = ryzom_path
		if domain in ("ryzom_live", "ryzom_dev", "ryzom_test"):
			self.setupE("installer-selected-server", "value", "\"{}\"".format(domain))
			self.clientIntaller.checkNeedUpdate(ryzom_path, domain)

	def call_SelectServer(self, domain):
		self.selectServer(domain)

	def call_SelectRyzomPath(self, args):
		print("ok")
		file_types = ("All Files (*.*)", )
		result = self.openFolderDialog()
		print(result)
		self.setup(result[0])
	
	def call_Update(self, domain):
		self.clientIntaller.udpateFiles(domain)
	
	def call_Play(self, args):
		print("START PLAYING")
		self.setE("installer-infos", "Ryzom are running...<br />")
		self.hideE("installer-add-server")
		self.hideE("installer-servers")
		self.hideE("installer-button")
		print(self.ryzom_path)
		os.chdir(self.ryzom_path)
		
		# TODO : Use Ryzom Cfg module
		if os.path.isfile("client.cfg"):
			with open("client.cfg", "r") as client:
				lines = client.read()
				lines.replace("PatchWanted = \"1\";", "")
				lines += "\nPatchWanted = \"0\";"
			with open("client.cfg", "w") as client:
				client.write(lines)
		else:
			with open("client.cfg", "w") as client:
				client.write("RootConfigFilename = \"{}\";\nPatchWanted = \"0\";".format(self.ryzom_path))
		
		client_name = getClientName()
		subprocess.call(["./"+client_name])
		print("STOP PLAYING")
		self.setE("installer-infos", "Ryzom not running...<br />")
		self.showE("installer-add-server")
		self.showE("installer-servers")
		self.showE("installer-button")
	
	def setup(self, ryzom_path=""):
		self.log("setup Installer")
		tmpl = self.getTemplate("main", button_label="CHECKING...")
		self.setHtml("main", tmpl)
		self.log(tmpl)
		self.setE("installer-infos", "Looking for Ryzom installation...<br />")
		missing_installation = "Ryzom not found!"
		if ryzom_path:
			print("added", ryzom_path)
			# Check if it's a correct path
			clientIntaller = ClientInstaller()
			if clientIntaller.checkInstallation(ryzom_path):
				print("Correct")
				domain = clientIntaller.getDomainFromClientCfg(ryzom_path+"/client.cfg")
				# TODO : save informations in ryzom_installer.ini
				path = appdirs.user_data_dir("Ryzom", "", roaming=False)
				self.config = ConfigIni(path+"/ryzom.ini")
				self.config.set(domain, "location", ryzom_path)
				self.config.set("latest", "domain", domain)
				self.config.save()
			else:
				print("BAD")
				self.setHtml("popup-content", self.getTemplate("not_valid_path"))
				self.showE("popup")
				missing_installation = "Not valid Ryzom folder"

		path = appdirs.user_data_dir("Ryzom", "", roaming=False)
		
		if os.path.isfile(path+"/ryzom.ini"): # Ryztart ini
			self.config = ConfigIni(path+"/ryzom.ini")
			if self.config.get("latest", "domain") and self.config.getSections():
				domains = {}
				for domain in self.config.getSections():
					if domain[0:6] == "ryzom_":
						domains[self.getDomainName(domain)] = domain

				servers_tmpl = self.getTemplate("servers", servers=domains)
				selected_domain = self.config.get("latest", "domain")
				ryzom_intallation_path = self.config.get(selected_domain, "location")
				
				self.setE("installer-servers", servers_tmpl)
				self.selectServer(selected_domain)
				missing_installation = ""
		
		elif os.path.isfile(path+"/ryzom_installer.ini"): # Ryzom installer ini
			print("installer ini found")
		
			self.config = ConfigIni(path+"/ryzom_installer.ini")
			ryzom_intallation_path = self.config.get("common", "installation_directory")

			if ryzom_intallation_path and os.path.isdir(ryzom_intallation_path):
				#self.addHtml("main", "Ryzom installation path found : %s<br />" % ryzom_intallation_path)
				#self.selectServer("ryzom_live")
				servers_tmpl = self.getTemplate("servers", servers={"Atys" : "ryzom_live", "Yubo" : "ryzom_dev"})
				self.setE("installer-servers", servers_tmpl)
				missing_installation = ""
		
		if missing_installation:
				self.setE("installer-infos", self.getTemplate("ryzom_not_found"))
				self.setE("installer-warning", missing_installation)
				self.setE("installer-button", "NEW INSTALLATION")
		
		
		
		
		
		return





		# Look for Server installations
		servers={}
		for root, dirs, files in os.walk(self.ryzom_intallation_path):
			for i in dirs:
				print(p.join(root, i, "client_default.cfg"))
				if p.isfile(p.join(root, i, "client_default.cfg")):
					versions = [(p.basename(x).replace(".version", ""), x) for x in glob.glob(p.join(root, i, "unpack", "ryzom_*.version"))]
					if versions:
						servers[i] = versions
		if servers:
			html += "<h3>List of Servers</h3>"
			for server, apps in servers.items():
				html += "<h5>%s</h5><ul>" % server
				for app in apps:
					with open(app[1]) as f:
						version = f.read().split(" ")[0]
					html += "<li>%s (%s)</li>" % (app[0], version)
				html += "</ul>"


		ryzom_path = appdirs.user_data_dir("Ryzom", "", roaming=True)
		# Look for profiles
		profiles={}
		with os.scandir(self.ryzom_intallation_path) as it:
			for entry in it:
				if entry.is_dir():
					config_file = p.join(self.ryzom_intallation_path, entry.name, "client.cfg")
					if p.isdir(p.join(self.ryzom_intallation_path, entry.name, "save")) and  p.isfile(config_file):
						with open(config_file) as f:
							lines = f.read().split("\n")
							app_line = ""
							mode = ""
							for line in lines:
								if mode == "application":
									app_line += line
									mode = "end"
								elif mode == "end":
									app_line += line
									break
								elif line[:11] == "Application":
									mode = "application"
									print(line)
									app_line = line
							if app_line:
								profiles[entry.name] = app_line.split("\"")[1]
		sorted(profiles.keys())
		if profiles:
			html += "<h3>List of Profiles</h3>"
			for profile in sorted(profiles.keys()):
				html += "<h5>%s in server %s</h5>" % (profile, profiles[profile])

		else:
			html += "Path for Ryzom not found<br />"

		self.addHtml("main", html)
		self.log("Done")

