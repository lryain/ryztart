import os
import sys
import re
import platform
import glob
import hashlib
import xml.etree.ElementTree as ET
import lzma
import appdirs
import threading
import subprocess
import configparser
import humanize

from os import path as p

from module import Module, ConfigIni

INI_LAST_VERSION = 2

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
				url = patch_live_url+"%05d/%s_%05d.patch" % (int(patch[XML_VERSION]), p.splitext(filename)[0], int(patch[XML_VERSION]))
				content = self.downloadFile(url);
				if content == None:
					self.setE("installer_status_%d" % eid, "<span style='color: red'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
					download = True
					break
					
				with open(destination+"/unpack/"+filename+".patch", "wb") as f:
					f.write(content)
				
				if p.isfile(destination+"/unpack/"+filename):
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
		if not p.isdir(destination+"/data"):
			os.makedirs(destination+"/data")

		if not p.isdir(destination+"/unpack"):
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
				if not p.isfile(destination_file): # create an empty file who will be patched
					f = open(destination_file, "wb")
					f.close()

				stats = os.stat(destination_file)
				
				if filename[-4:] == ".ref" or version[1] != stats.st_size or version[3] != stats.st_mtime: # something wrong with this file (size, mtime or both)
					with open(destination+"/data/%s" % filename, "rb") as f:
						local_sha1 = hashlib.sha1(f.read()).hexdigest()
					have_version = None
					vers = versions[-1]
					remote_sha1 = toRyzomPatchHex(vers)
					
					if remote_sha1 == local_sha1: # in this case, mtime are different but it's the same file. So, we update the mtime
						os.utime(destination+"/data/%s" % filename, (version[3], version[3]))
						print("Same sha1", filename)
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
		if p.isfile(filename):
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
		return p.isdir(path+"/cfg/") and p.isdir(path+"/data/") and p.isfile(path+"/client_default.cfg") and p.isfile(path+"/"+client_name)


class Installer(Module):

	def _init(self):
		self.servers = None
		self.profiles = None
		path = appdirs.user_data_dir("Ryzom", "", roaming=False)
		self.config = ConfigIni(path+"/ryzom.ini")
		self.version = int(self.config.get("latest", "version", "1"))
		if self.version < 2:
			self.config.reset()
			self.config.set("latest", "version", str(INI_LAST_VERSION))
	
	def getUsedZones(self):
		self.clientIntaller = ClientInstaller()
		return {"main": 99}

	def getShardName(self, name, default="Atys"):
		domains = {"ryzom_live" : "Atys", "ryzom_dev" : "Yubo", "ryzom_test" : "Gingo"}
		if name in domains:
			return domains[name]
		return default
	
	def getDomainName(self, name, default="ryzom_live"):
		shards = {"Atys": "ryzom_live", "Yubo": "ryzom_dev", "Gingo": "ryzom_test"}
		if name in shards:
			return shards[name]
		return default
		
	
	def getDomainVersionsFromPath(self, path):
		if p.isfile(path+"/client_default.cfg") and p.isdir(path+"/unpack"):
			versions = []
			for x in glob.glob(path+"/unpack/ryzom_*.version"):
				with open(x) as f:
					versions.append((p.basename(x).replace(".version", ""), f.read()))
			return versions
		return None

	def updatePathInformations(self, shard, selected_path):
		versions = self.getDomainVersionsFromPath(selected_path)
		print(versions)
		# Unix only
		if p.isdir(selected_path):
			stats = os.statvfs(selected_path)
			total_space = humanize.naturalsize(stats.f_frsize*stats.f_blocks)
			free_space = humanize.naturalsize(stats.f_frsize*stats.f_bavail)
			print(stats.f_frsize*stats.f_bavail)

			# Todo : check installation path
			#clientIntaller = ClientInstaller()
			#if clientIntaller.checkInstallation(ryzom_path):

			if versions == None:
				self.setE("installer-"+shard+"-message", "This path seems not contain a ryzom installation. Check this or let him for a new installation (free space : {} / {}".format(free_space, total_space))
			elif len(versions) == 1:
				version = versions[0]
				self.setE("installer-"+shard+"-message", "This path contain a {} installation with version {}".format(version[0], version[1].split(" ")[0]))
			else:
				for version in versions:
					if self.getShardName(version[0]).lower() == shard:
						self.setE("installer-"+shard+"-message", "This path contain a {} installation with version {}".format(version[0], version[1].split(" ")[0]))
						return
				self.setE("installer-"+shard+"-message", "This path contain a {} installation with version {}".format(version[0], version[1].split(" ")[0]))
		else:
			self.setE("installer-"+shard+"-message", "This path is not correct")

	def getServersFromIni(self):
		if not self.servers:
			self.servers = {}
			sections = self.config.getSections()
			for server in ("Atys", "Yubo", "Gingo"):
				if server in sections:
					self.servers[server] = self.config.get(server, "location")
		return self.servers

	def getProfilesFromIni(self, filter_domain=""):
		if not self.profiles:
			self.profiles = {}
			sections = self.config.getSections()
			for section in sections:
				if section[:8] == "profile_":
					domain = self.config.get(section, "domain")
					if not domain in self.profiles:
						self.profiles[domain] = {}
					profile = self.config.get(section)
					self.profiles[domain][section[8:]] = (profile["id"], profile["name"], profile["args"])

		if filter_domain and filter_domain in self.profiles:
			return self.profiles[filter_domain]
		return self.profiles

	def selectServer(self, shard):
		domain = self.getDomainName(shard)
		print("domain", domain)
		servers = self.getServersFromIni()
		if not shard in servers:
			shard = "Atys"
		
		server = servers[shard]
		profiles = self.getProfilesFromIni(domain)
		
		if len(profiles) > 1:
			self.setE("installer-select-profiles", self.getTemplateV2("profiles", {"profiles": self.templatize(profiles, ("folder_id", "name", "args"))}))
		self.setupE("installer-selected-server", "value", "\"{}\"".format(shard))
		self.clientIntaller.checkNeedUpdate(server, domain)

	def call_SelectServer(self, domain):
		self.selectServer(domain)
		self.selected_domain = domain

	def call_SelectProfile(self, profile):
		self.selected_profile = int(profile)

	def call_SelectRyzomPath(self, shard):
		file_types = ("All Files (*.*)", )
		result = self.openFolderDialog()

		if result and len(result) > 1:
			selected_path = result[0]
		else:
			selected_path = self.getE("installer-"+shard+"-path")["value"]
			if not selected_path:
				selected_path = appdirs.user_data_dir("Ryzom", "", roaming=False)
		self.setupE("installer-"+shard+"-path", "value", "\""+selected_path.replace("\"", "\\\"")+"\"")
		self.updatePathInformations(shard, selected_path)
	
	def call_ValidateRyzomPaths(self, args):
		for server in ("Atys", "Yubo", "Gingo"):
			server_path = self.getE("installer-"+server.lower()+"-path")["value"]
			if p.isdir(server_path):
				self.config.set(server, "location", server_path)
		self.config.save()
		self.setup()
	
	
	def call_SelectRyzomProfiles(self, args):
		selected_profiles = {}
		i = 0
		for element in self.getElements(".installer-profile"):
			if element["checked"]:
				domain = element["attributes"]["data-domain"]
				if not domain in selected_profiles:
					selected_profiles[domain] = {}
				pi = "profile_{}".format(i)
				attrs = element["attributes"]
				self.config.set(pi, "id", attrs["data-id"])
				self.config.set(pi, "domain", attrs["data-domain"])
				self.config.set(pi, "name", attrs["data-name"])
				self.config.set(pi, "args", attrs["data-args"])
				i += 1
		self.config.save()
		
	
	def call_Update(self, domain):
		self.clientIntaller.udpateFiles(domain)
	
	def call_Play(self, args):
		print("START PLAYING")
		self.setE("installer-infos", "Ryzom are running...<br />")
		self.hideE("installer-add-server")
		self.hideE("installer-servers")
		self.hideE("installer-button")
		
		
		print(self.selected_domain)
		os.chdir(self.ryzom_path)
		return 
		# TODO : Use Ryzom Cfg module
		if self.selected_profile != "":
			client_cfg = appdirs.user_data_dir("Ryzom", "", roaming=True)+"/"+self.profiles[self.selected_profile][0]+"/client.cfg";
		else:
			client_cfg = "client.cfg";

		if p.isfile(client_cfg):
			with open(client_cfg, "r") as client:
				lines = client.read()
				lines = lines.replace("\nPatchWanted", "\n//PatchWanted")
				lines += "\nPatchWanted = \"0\";"
			with open(client_cfg, "w") as client:
				client.write(lines)
		else:
			with open("client.cfg", "w") as client:
				client.write("RootConfigFilename = \"{}\";\nPatchWanted = \"0\";".format(self.ryzom_path))
		
		Module.window.minimize()
		client_name = getClientName()
		print(self.selected_profile, self.profiles)
		if self.selected_profile != "":
			print("./"+client_name, "--profile", self.profiles[self.selected_profile][0], self.profiles[self.selected_profile][3])
			subprocess.call(["./"+client_name, "--profile", self.profiles[self.selected_profile][0]]+self.profiles[self.selected_profile][3].split(" "))
		else:
			print("./"+client_name)
			subprocess.call(["./"+client_name])
		Module.window.restore()
		print("STOP PLAYING")
		self.setE("installer-infos", "Ryzom not running...<br />")
		#self.showE("installer-add-server")
		self.showE("installer-servers")
		self.showE("installer-button")
	
	def setup(self):
		self.log("Setup...")
		path = appdirs.user_data_dir("Ryzom", "", roaming=False)
		
		servers = self.getServersFromIni()
		profiles = self.getProfilesFromIni()
		
		if not servers :
			self.setHtml("popup-content", self.getTemplate("found_servers"))
			if p.isfile(path+"/ryzom_installer.ini"):
				self.log("ryzom_installer.ini found at {}".format(path))
				config = ConfigIni(path+"/ryzom_installer.ini")
				ryzom_intallation_path = config.get("common", "installation_directory")
				
				if ryzom_intallation_path and p.isdir(ryzom_intallation_path):
					dirs = os.listdir(ryzom_intallation_path)
					servers = {}
					versions = {}
					for dirname in dirs:
						root = ryzom_intallation_path+"/"+dirname
						if p.isdir(root):
							domain_name = self.getShardName(dirname, "")
							if domain_name != "":
								if p.isfile(root+ "/client_default.cfg"):
									versions[domain_name] = [(p.basename(x).replace(".version", ""), x) for x in glob.glob(root+"/unpack/ryzom_*.version")]
									servers[domain_name] = (root, dirname)
				for server in ("Atys", "Yubo", "Gingo"):
					if server in servers:
						self.setupE("installer-"+server.lower()+"-path", "value", "\""+servers[server][0]+"\"")
						self.updatePathInformations(server.lower(), servers[server][0])
			else:
				self.log("no ryzom_installer.ini")
				self.setupE("installer-atys-path", "value", "\"\"")
				for server in ("Atys", "Yubo", "Gingo"):
					self.setupE("installer-"+server.lower()+"-path", "value", "\""+self.htmlEncode(path+os.sep+self.getDomainName(server))+"\"")
					self.updatePathInformations(server.lower(), path)
				

		elif not profiles:
			profiles = []
			if p.isfile(path+"/ryzom_installer.ini"):
				config = ConfigIni(path+"/ryzom_installer.ini")
				profiles_size = int(config.get("profiles", "size"))
				self.log("Found {} profiles: ".format(profiles_size))
				clientInstaller = ClientInstaller()
				for i in range(profiles_size):
					profile_name = "profile_{}".format(i)
					profile_id = config.get(profile_name, "id")
					profile = {"i": i, "id": profile_id, "name": config.get(profile_name, "name"), "server": config.get(profile_name, "server"), "args": config.get(profile_name, "arguments")}
					root = appdirs.user_data_dir("Ryzom", "", roaming=True)
					config_file = root + profile_id + "/client.cfg"
					if p.isdir(root+"/save"):
						domain = clientInstaller.getDomainFromClientCfg(config_file)
						profile["domain"] = domain
					profiles.append(profile)
				self.setHtml("popup-content", self.getTemplateV2("found_profiles", {"profiles": profiles, "cycle": self.t_cycle}))

		else:
			tmpl = self.getTemplateV2("main", {"button_label": "Checking..."})
			self.setHtml("main", tmpl)
			print("---", self.templatize(servers))
			servers_tmpl = self.getTemplateV2("servers", {"servers": self.templatize(servers)})
			self.setE("installer-servers", servers_tmpl)
			return self.selectServer("Atys")

		self.showE("popup")
		
