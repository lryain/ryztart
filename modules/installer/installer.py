import os
import sys
import re
import platform
import glob
import json
import stat
import shutil
import hashlib
import xml.etree.ElementTree as ET
import lzma
import appdirs
import subprocess
import configparser
import humanize

from os import path as p
from queue import Queue
from threading import Thread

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

	def _init(self):
		self.download_queue = Queue(0)
		self.unpack_queue = Queue(0)
		
		self.download_worker = Thread(target=self._downloadFilesFromQueue)
		self.unpack_worker = Thread(target=self._unpackFilesFromQueue)
		
		self.download_worker.setDaemon(True)
		self.unpack_worker.setDaemon(True)

		self.download_worker.start()
		self.unpack_worker.start()
	
	
	def _downloadFilesFromQueue(self):
		self.log("Starting Thread DownloadWorker")
		while True:
			eid, patch_live_url, filename, patches, last_version, destination, unpack_to = self.download_queue.get()
			self.log("Downloading {}".format(filename))
			print(patch_live_url, filename, patches, last_version, destination, unpack_to)
			self._downloadAndInstallFile(patch_live_url, eid, filename, patches, last_version, destination, unpack_to)
			self.download_queue.task_done()
	
	def _unpackFilesFromQueue(self):
		self.log("Starting Thread UnpackWorker")
		while True:
			unpack = self.unpack_queue.get()
			url = unpack
			filename = unpack
			self.log("Unpacking {}".format(unpack))
			self.unpack_queue.task_done()

	def _setReadyToPlay(self):
		self.setE("installer-button", "PLAY")
		self.setupE("installer-button", "onclick", "function() {{ pywebview.api.run('installer', 'Play', '') }}")
		self.setE("installer-infos", "Ryzom is up to date")

	def _getPatchLiveUrl(self, domain):
		if domain == "ryzom_dev":
			return "https://yubo.ryzom.com/patch_live/"
		return "https://gingo.ryzom.com/patch_live/"

	def _getPatchList(self, domain):
		# Get the patch version
		patch_live_url = self._getPatchLiveUrl(domain)
		url = patch_live_url + "%s.version" % domain
		
		patch_version = int(self.downloadFile(url).decode("utf-8").split(" ")[0])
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

	def _downloadAndInstallFile(self, patch_live_url, eid, filename, patches, last_version, destination, unpack_to=""):
		download = patches == []
		print(patches)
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
				if not unpack_to:
					os.replace(destination+"/unpack/"+filename, destination+"/data/"+filename)
					self.setE("installer_status_%d" % eid, "<span style='color: lightgreen'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
					keep_to_patch = self._removePatchFromList(filename)
			else:
				# Todo: manage error message
				print("[%s]-[%s]" % (local_sha1, toRyzomPatchHex(last_version)))
				self.setE("installer_status_%d" % eid, "<span style='color: red'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
				unpack_to = False


		if unpack_to:
			print("unpack %s to %s" % (filename, unpack_to))
			if filename[-4:] == ".ref":
				result = subprocess.call(["modules/installer/ryzom_client_patcher", "-u", destination+"/unpack/"+filename, "-d", destination+os.sep+"unpack"])
			else:
				result = subprocess.call(["modules/installer/ryzom_client_patcher", "-u", destination+"/unpack/"+filename, "-d", destination+unpack_to[1:]])
			if result == 0:
				print("unpack ok")
				if filename[-4:] == ".ref":
					list_unpack_files = {}
					for unpacked_file in os.listdir(destination+os.sep+"unpack"):
						if unpacked_file[-4:] == ".ref":
							continue
						with open(destination+os.sep+"unpack"+os.sep+unpacked_file, "rb") as f:
							local_sha1 = hashlib.sha1(f.read()).hexdigest()
							list_unpack_files[unpacked_file] = local_sha1
						print("Move", destination+os.sep+"unpack"+os.sep+unpacked_file, destination+unpack_to[1:]+unpacked_file)
						os.replace(destination+os.sep+"unpack"+os.sep+unpacked_file, destination+unpack_to[1:]+unpacked_file)
					with open(destination+os.sep+"data"+os.sep+filename ,"w") as f:
						json.dump(list_unpack_files, f)
							
				self.setE("installer_status_%d" % eid, "<span style='color: lightgreen'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
				keep_to_patch = self._removePatchFromList(filename)
			else:
				print("BAD !!!!!", result)
				self.setE("installer_status_%d" % eid, "<span style='color: red'>&#9632;</span><span class='tooltip'>%s</span>" % filename)


	def checkNeedUpdate(self, destination, domain):
		self.id = "installer"
		if not p.isdir(destination+os.sep+"data"):
			os.makedirs(destination+os.sep+"data")

		if not p.isdir(destination+os.sep+"unpack"):
			os.makedirs(destination+os.sep+"unpack")
		
		patch_version, files, total_files, unpack_files = self._getPatchList(domain)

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
	
		if platform.system() == "Linux" and not p.isfile(destination+os.sep+"libopenal.so.1"):
			shutil.copyfile("modules/installer/libopenal.so.1."+platform.machine(), destination+os.sep+"libopenal.so.1")
		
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
				destination_file = destination+os.sep+"data"+os.sep+"%s" % filename
				if not p.isfile(destination_file): # create an empty file who will be patched
					f = open(destination_file, "wb")
					f.close()

				stats = os.stat(destination_file)
				
				if filename[-4:] == ".ref":
					unpack_to = unpack_files[filename]

					uncorrect_file = False

					with open(destination+os.sep+"data"+os.sep+filename ,"rb") as f:
						try:
							list_unpack_files = json.load(f)
						except:
							list_unpack_files = []
						else:
							for unpack_file, remote_sha1 in list_unpack_files.items():
								if p.isfile(destination+unpack_to[1:]+unpack_file):
									with open(destination+unpack_to[1:]+unpack_file, "rb") as f:
										local_sha1 = hashlib.sha1(f.read()).hexdigest()
										if local_sha1 != remote_sha1:
											print(unpack_file, remote_sha1, local_sha1)
											uncorrect_file = True
								else:
									print(unpack_file, remote_sha1)
									uncorrect_file = True
					
					if not list_unpack_files or uncorrect_file:
						patches_to_do.append([filename, [], versions[-1], unpack_to])
	
				elif version[1] != stats.st_size or version[3] != stats.st_mtime: # something wrong with this file (size, mtime or both)
					with open(destination+os.sep+"data"+os.sep+"%s" % filename, "rb") as f:
						local_sha1 = hashlib.sha1(f.read()).hexdigest()
					have_version = None
					vers = versions[-1]
					remote_sha1 = toRyzomPatchHex(vers)
					
					if remote_sha1 == local_sha1: # in this case, mtime are different but it's the same file. So, we update the mtime
						os.utime(destination+os.sep+"data"+os.sep+"%s" % filename, (version[3], version[3]))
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
	
	def udpateFiles(self, domain):
		self.id = "installer"
		self.setE("installer-infos", "")
		eid = 0
		for filename, patches_needed, version, unpack_to in self.patches_to_do:
			if filename:
				self.addToE("installer-infos", "<div id='installer_status_{}' class='installer-file' style='float: left'>&#9633;<span class='tooltip'>{}</span></div>".format(eid, filename[:-4]))
				self.download_queue.put((eid, self._getPatchLiveUrl(domain), filename, patches_needed, version, self.patch_destination, unpack_to))
				eid += 1
		self.download_queue.join()
		self.log("Download finished !");
		self._setReadyToPlay()
	










	
	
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

	def checkInstallation(self, path):
		client_name = getClientName()
		return p.isdir(path+"/cfg/") and p.isdir(path+"/data/") and p.isfile(path+"/client_default.cfg") and p.isfile(path+"/"+client_name)


	def _removePatchFromList(self, filename):
		i = 0
		keep_to_patch = 0
		for i in range(len(self.patches_to_do)):
			if filename == self.patches_to_do[i][0]:
				self.patches_to_do[i][0] = ""
			if self.patches_to_do[i][0] != "":
				keep_to_patch += 1
		return keep_to_patch







class Installer(Module):

	def _init(self):
		self.servers = None
		self.profiles = None
		self.clientIntaller = ClientInstaller()
		self.ryzom_roaming_path = appdirs.user_data_dir("Ryzom", "", roaming=True)
		self.ryzom_user_path = appdirs.user_data_dir("Ryzom", "", roaming=False)
		self.config = ConfigIni(self.ryzom_roaming_path+"/ryzom.ini")
		self.version = int(self.config.get("latest", "version", "1"))
		if self.version < 2:
			self.config.reset()
			self.config.set("latest", "version", str(INI_LAST_VERSION))
	
	def getUsedZones(self):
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
		if p.exists(path+os.sep+"client_default.cfg") and p.exists(path+os.sep+"unpack"):
			versions = []
			for x in glob.glob(path+os.sep+"unpack"+os.sep+"ryzom_*.version"):
				with open(x) as f:
					versions.append((p.basename(x).replace(".version", ""), f.read()))
			return versions
		return None

	def getDomainFromClientCfg(self, filename, default="ryzom_live"):
		domain = default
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



	def updatePathInformations(self, shard, selected_path, versions):
		if versions != None and p.isdir(selected_path):
			disk_usage = shutil.disk_usage(selected_path)
			total_space = humanize.naturalsize(disk_usage.total, binary=True)
			free_space = humanize.naturalsize(disk_usage.free, binary=True)

			if versions == None or len(versions) == 0:
				self.setE("installer-"+shard+"-message", "This path seems not contain a ryzom installation<br />Change or use this path for new installation (free space : {} / {})".format(free_space, total_space))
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
			self.setE("installer-"+shard+"-message", "This path don't exists and will be created")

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
		print(profiles)
		if not profiles:
			profiles = {server+"_0": (server+"_0", "Default", "")}
	
		profiles = self.templatize(profiles, ("folder_id", "name", "args"))
		profiles.append({"_id_": "[ADD]", "folder_id": "", "name": "-- Add New Profile --", "args": ""})
		self.selected_profile = profiles[0]["_id_"]
		self.setE("installer-select-profiles", self.getTemplateV2("profiles", {"profiles": profiles}))
		self.showE("installer-select-profiles")			
		self.setupE("installer-selected-server", "value", "\"{}\"".format(shard))
		self.clientIntaller.checkNeedUpdate(server, domain)
		self.selected_domain = domain

	def call_SelectServer(self, domain):
		self.selectServer(domain)

	def call_SelectProfile(self, profile):
		if profile == "[ADD]":
			print("ADDING NEW PROFILE")
		else:
			self.selected_profile = int(profile)

	def call_SelectRyzomPath(self, shard):
		file_types = ("All Files (*.*)", )
		result = self.openFolderDialog()
		print(result)
		if result and len(result) > 0:
			selected_path = result[0]
		else:
			selected_path = self.getE("installer-"+shard+"-path")["value"]
			if not selected_path:
				selected_path = self.ryzom_user_path
		self.setupE("installer-"+shard+"-path", "value", "\""+selected_path.replace("\"", "\\\"").replace("\\", "\\\\")+"\"")
		versions = self.getDomainVersionsFromPath(selected_path)
		self.updatePathInformations(shard, selected_path, versions)
	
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
				print(i, attrs["data-name"], domain)
				self.config.set(pi, "id", attrs["data-id"])
				self.config.set(pi, "domain", self.getDomainName(self.getShardName(attrs["data-domain"]))) # sanitize the domain
				self.config.set(pi, "name", attrs["data-name"])
				self.config.set(pi, "args", attrs["data-args"])
				i += 1

		# check missing profiles
		for domain in ("ryzom_live", "ryzom_dev", "ryzom_test"):
			if not domain in selected_profiles:
				print("missing domain {}".format(domain))
				server = self.getShardName(domain)
				pi = "profile_"+server.lower()+"_0"
				self.config.set(pi, "id", server.lower()+"_0")
				self.config.set(pi, "domain", domain)
				self.config.set(pi, "name", "Default")
				self.config.set(pi, "args", "")
		self.config.save()
		self.setup()

	def call_Update(self, domain):
		self.clientIntaller.udpateFiles(domain)
	
	def call_Play(self, args):
		print("START PLAYING")
		self.setE("installer-infos", "Ryzom are running...<br />")
		self.hideE("installer-add-server")
		self.hideE("installer-servers")
		self.hideE("installer-button")
		
		
		print(self.selected_domain)
		
		shard = self.getShardName(self.selected_domain)
		ryzom_path = self.config.get(shard, "location")
		retval = os.getcwd()
		os.chdir(ryzom_path)
		profile = self.config.get("profile_{}".format(self.selected_profile))
		print("profile_{}".format(self.selected_profile))
		# TODO : Use Ryzom Cfg module
		if self.selected_profile != "":
			client_cfg = self.ryzom_roaming_path+os.sep+profile["id"]+"/client.cfg";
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
				client.write("RootConfigFilename = \"{}\";\nPatchWanted = \"0\";".format(ryzom_path))
		
		Module.window.minimize()
		client_name = getClientName()
		
		print(profile)
		
		args = ["./"+client_name]
		
		if self.selected_profile != "":
			args.append("--profile")
			args.append(profile["id"])
			if "args" in profile:
				for arg in profile["args"].split(" "):
					args.append(arg)
	
		print(args)
		
		if platform.system() == "Linux": # maybe on macos too
			# made client exectuable
			st = os.stat(client_name)
			os.chmod(client_name, st.st_mode | stat.S_IEXEC)
			
		subprocess.call(args)
		
		os.chdir(retval)
		Module.window.restore()
		print("STOP PLAYING")
		self.setE("installer-infos", "Ryzom not running...<br />")
		#self.showE("installer-add-server")
		self.showE("installer-servers")
		self.showE("installer-button")
	
	def setup(self):
		self.log("Setup...")
		self.hideE("popup")
		ryzom_default_path = self.ryzom_user_path
		
		## Load saved servers and profiles from ryzom.ini
		servers = self.getServersFromIni()
		profiles = self.getProfilesFromIni()
		
		self.log("We have {} servers : {}".format(len(servers), servers))
		self.log("We have {} profiles : {}".format(len(profiles), profiles))
		
		if not servers or not "Atys" in servers:
			self.setHtml("popup-content", self.getTemplate("found_servers"))
			ryzom_intallation_path = ""
			if p.isfile(ryzom_default_path+os.sep+"ryzom_installer.ini"):
				self.log("ryzom_installer.ini found at {}".format(ryzom_default_path))
				config = ConfigIni(ryzom_default_path+os.sep+"ryzom_installer.ini")
				ryzom_intallation_path = config.get("common", "installation_directory")
			
			if ryzom_intallation_path:
				self.setE("installer-message", "Installation directory  <strong>{}</strong> found in ryzom_installer.ini<br />".format(ryzom_intallation_path))
			else:
				self.setE("installer-message", "No ryzom_installer.ini or missing installation directory<br />")
				ryzom_intallation_path = ryzom_default_path

			for server in ("Atys", "Yubo", "Gingo"):
				path = ryzom_intallation_path+os.sep+self.getDomainName(server)
				versions = self.getDomainVersionsFromPath(path)
				if not versions and ryzom_intallation_path != ryzom_default_path:
					self.addToE("installer-message", "<strong>{}</strong> installation not found or not valid. Using default one.<br />".format(path))
					path = ryzom_default_path+os.sep+self.getDomainName(server)
					versions = self.getDomainVersionsFromPath(path)
				self.setupE("installer-"+server.lower()+"-path", "value", "\""+path.replace("\\", "\\\\")+"\"")
				self.updatePathInformations(server.lower(), path, versions)

			self.showE("popup")
			return
		
		elif not profiles:
			found_profiles = []
			found_profiles_ids = []
			i = 0
			if p.isfile(ryzom_default_path+os.sep+"ryzom_installer.ini"):
				self.log("ryzom_installer.ini found at {}".format(ryzom_default_path))
				config = ConfigIni(ryzom_default_path+os.sep+"ryzom_installer.ini")
				if config.get("profiles", "size"):
					profiles_size = int(config.get("profiles", "size"))
				else:
					profiles_size = 0
				self.log("Found {} profiles: ".format(profiles_size))
				for i in range(profiles_size):
					profile_name = "profile_{}".format(i)
					profile_id = config.get(profile_name, "id")
					server = config.get(profile_name, "server")
					profile = {"i": i, "id": profile_id, "name": config.get(profile_name, "name"), "checked": "checked=\"checked\"", "args": config.get(profile_name, "arguments")}
					root = self.ryzom_roaming_path
					config_file = p.join(root, profile_id, "client.cfg")
					print("Server", p.join(root, profile_id, "save"))
					domain = self.getDomainFromClientCfg(config_file)
					profile["shard"] = self.getShardName(domain)
					profile["domain"] = domain
					found_profiles.append(profile)
					found_profiles_ids.append(profile_id)
					
			#Check folders
			folders = {}
			for ryzom_roaming_folder in os.listdir(self.ryzom_roaming_path):
				if not ryzom_roaming_folder in found_profiles_ids and p.isdir(self.ryzom_roaming_path+os.sep+ryzom_roaming_folder):
					config_file = p.join(self.ryzom_roaming_path, ryzom_roaming_folder, "client.cfg")
					if p.isfile(config_file):
						i += 1
						domain = self.getDomainFromClientCfg(config_file)
						if ryzom_roaming_folder.isnumeric():
							profile = {"i": i, "id": ryzom_roaming_folder, "shard": self.getShardName(domain), "checked": "checked=\"checked\"", "domain": domain, "name": ryzom_roaming_folder, "args": ""}
						else:
							profile = {"i": i, "id": ryzom_roaming_folder, "shard": self.getShardName(domain), "checked": "", "domain": domain, "name": "/"+ryzom_roaming_folder, "args": ""}
						folders[profile["name"]] = profile
						found_profiles_ids.append(ryzom_roaming_folder)
			
			for server, server_path in servers.items():
				profile_id = p.basename(server_path)
				if not profile_id in found_profiles_ids and p.isdir(server_path):
					config_file = p.join(server_path, "client.cfg")
					if p.isfile(config_file):
						i += 1
						domain = self.getDomainFromClientCfg(config_file)
						profile = {"i": i, "id": profile_id, "shard": self.getShardName(domain), "checked": "", "domain": domain, "name": "/"+profile_id, "args": ""}
						folders[profile["name"]] = profile

			found_foldersA = []
			found_foldersB = []
			for profile in sorted(folders.keys()):
				if profile[0] != "/":
					found_foldersA.append(folders[profile])
				else:
					found_foldersB.append(folders[profile])
			found_folders = found_foldersA + found_foldersB

			self.setHtml("popup-content", self.getTemplateV2("found_profiles", {"profiles": found_profiles, "folders": found_folders, "cycle": self.t_cycle}))
			self.showE("popup")
			return

		tmpl = self.getTemplateV2("main", {"button_label": "Checking..."})
		self.setHtml("main", tmpl)
		print("---", self.templatize(servers))
		servers_tmpl = self.getTemplateV2("servers", {"servers": self.templatize(servers)})
		self.setE("installer-servers", servers_tmpl)
		return self.selectServer("Atys")



