import os
import re
import sys
import json
import stat
import lzma
import time
import psutil
import shutil
import locale
import appdirs
import hashlib
import zipfile
import platform
import humanize
import xmltodict
import subprocess
import datetime as dt

from io import BytesIO
from queue import Queue
from os import path as p
from os.path import join as d
from dateutil import parser
from threading import Thread

from kyss.module import KyssModule
from kyss.config import KyssConfig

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
		return "Ryzom.app/Contents/MacOS/Ryzom"

	if platform.system() == "Linux":
		return "ryzom_client"

	return "ryzom_client_r.exe"

def getConfiguratorName():
	if platform.system() == "Darwin":
		return "Ryzom.app/Contents/MacOS/Ryzom"

	if platform.system() == "Linux":
		return "ryzom_configuration_qt"

	return "ryzom_configuration_qt_r.exe"


def getPatcherName():
	if platform.system() == "Darwin":
		return "RyzomClientPatcher"

	if platform.system() == "Linux":
		return "ryzom_client_patcher"
	
	return "ryzom_client_patcher.exe"

def getShardName(name, default="Atys"):
		domains = {"ryzom_live" : "Atys", "ryzom_dev" : "Yubo", "ryzom_test" : "Gingo", "ryzom_staging" : "Rendor", "ryzom_beta": "Atys <span style='color: orange'>(Beta Test)</span>"}
		if name in domains:
			return domains[name]
		return default


class RyzomClientInstaller(KyssModule):

	def _init(self):
		self.html_id = "ryzom_installer"

		self.download_queue = Queue(0)
		self.uncompress_queueA = Queue(0)
		self.uncompress_queueB = Queue(0)
		self.writedisk_queue = Queue(0)

		self.download_worker = Thread(target=self._downloadFilesFromQueue)
		self.uncompress_workerA = Thread(target=self._uncompressFilesFromQueueA)
		self.uncompress_workerB = Thread(target=self._uncompressFilesFromQueueB)
		self.writedisk_worker = Thread(target=self._writediskFilesFromQueue)

		self.download_worker.setDaemon(True)
		self.uncompress_workerA.setDaemon(True)
		self.uncompress_workerB.setDaemon(True)
		self.writedisk_worker.setDaemon(True)

		self.download_worker.start()
		self.uncompress_workerA.start()
		self.uncompress_workerB.start()
		self.writedisk_worker.start()

		self.ryzom_platforms = {"Linux": "linux", "Darwin" : "osx", "Windows": "win"}

		if platform.system() == "Darwin":
			exedll_name = "exedll_osx.bnp"
		elif platform.machine().endswith("64"):
			exedll_name = "exedll_"+self.ryzom_platforms[platform.system()]+"64.bnp"
		else:
			exedll_name = "exedll_"+self.ryzom_platforms[platform.system()]+"32.bnp"
		
		self.unpackables = ("fonts.bnp", "packedsheets.bnp", "cfg.bnp", exedll_name)
	
	
	def setMain(self, main):
		self.main = main

	def _downloadFilesFromQueue(self):
		while True:
			eid, patch_live_url, filename, patches, last_version, destination, unpack_to = self.download_queue.get()
			self.log("Downloading {}...".format(filename))
			self.setE("#-status", self._("dowloading")+" <span style='color: #ffffff'>{}</span>".format(filename))
			self.setupE("#-status_%d" % eid, "style.backgroundColor", "\"white\"")
			self._downloadAndInstallFile(eid, patch_live_url, filename, patches, last_version, destination, unpack_to)
			self.download_queue.task_done()

	def _uncompressFiles(self, eid, destination, filename, compressed, wanted_sha1, unpack_to, mtime):
		self.log("Uncompressing {}...".format(filename))
		self.setE("#-status", self._("uncompressing")+" <span style='color: #ffffff'>{}</span>...".format(filename))
		self.setupE("#-status_%d" % eid, "style.backgroundColor", "\"yellow\"")
		uncompressed = lzma.decompress(compressed)
		local_sha1 = hashlib.sha1(uncompressed).hexdigest()
		if local_sha1 == wanted_sha1:
			self.log("Same sha1 {}".format(filename))
			self.writedisk_queue.put((eid, destination, filename, uncompressed, unpack_to, mtime))
		else:
			self.error("Bad sha1 {}".format(filename))


	def _uncompressFilesFromQueueA(self):
		while True:
			eid, destination, filename, compressed, wanted_sha1, unpack_to, mtime = self.uncompress_queueA.get()
			self._uncompressFiles(eid, destination, filename, compressed, wanted_sha1, unpack_to, mtime)
			self.uncompress_queueA.task_done()

	def _uncompressFilesFromQueueB(self):
		while True:
			eid, destination, filename, compressed, wanted_sha1, unpack_to, mtime = self.uncompress_queueB.get()
			self._uncompressFiles(eid, destination, filename, compressed, wanted_sha1, unpack_to, mtime)
			self.uncompress_queueB.task_done()

	def _writediskFilesFromQueue(self):
		self.need_finish = 2
		while True:
			eid, destination, filename, uncompressed, unpack_to, mtime = self.writedisk_queue.get()
			self.log("Writing {}".format(filename))
			self.setE("#-status", self._("writing_to_disk")+" <span style='color: #ffffff'>{}</span>...".format(filename))
			self.setupE("#-status_%d" % eid, "style.backgroundColor", "\"lightgreen\"")
			if not unpack_to:
				with open(d(destination, "data", filename), "wb") as f:
					f.write(uncompressed)
				os.utime(d(destination, "data", filename), (mtime, mtime))
			else:
				self.log("Unpack {}".format(filename))
				self.setE("#-status", self._("unpacking")+" <span style='color: #ffffff'>{}</span>...".format(filename))
				with open(d(destination, "unpack", filename), "wb") as f:
					f.write(uncompressed)
				self._unpackFile(destination, filename, unpack_to)
				os.utime(d(destination, "unpack" , filename), (mtime, mtime))
			self.setupE("#-status_%d" % eid, "style.backgroundColor", "\"green\"")
			self.writedisk_queue.task_done()

	def _setReadyToPlay(self, domain):
		self.main.setState("waiting")
		self.setE("#-button", "<img style='margin:0;width:32px' src='file:data/icons/play_black.svg' /><span style='line-height: 15px'>"+self._("play")+"</span>")
		self.setE("#-tooltip", self._("start_play_ryzom"))
		self.setupE("#-button", "onclick", "function() { pywebview.api.run('"+self.html_id+"', 'Play'); return false }")
		self.setE("#-infos", "{} - ".format(getShardName(domain))+self._("ryzom_uptodate")+" {}".format(self.patch_version))
		self.main.updateClientsRunning()

	def _getPatchLiveUrl(self, domain):
		if domain == "ryzom_dev":
			return "https://yubo.ryzom.com/patch_live/"
			
		if domain == "ryzom_test":
			return "https://gingo.ryzom.com/patch_live/"
			
		if domain == "ryzom_staging":
			return "https://rendor.ryzom.com/patch_live/"
			
		return "https://dl.ryzom.com/patch_live/"

	def _getPatchVersion(self, domain, destination):
		patch_live_url = self._getPatchLiveUrl(domain)
		url = patch_live_url + "%s.version" % domain
		if not p.isdir(d(destination, "unpack")):
			os.makedirs(d(destination, "unpack"))

		dist_version = self.downloadFile(url)
		if dist_version:
			try:
				return int(dist_version.decode("utf-8").split(" ")[0])
			except:
				self.error("bad remote version")
		return 0
	
	def _getLocalPatchVersion(self, domain, destination):
		if p.isfile(d(destination, "unpack", domain+".version")):
			with open(d(destination, "unpack", domain+".version"), "rb") as f:
				try:
					return int(f.read().decode("utf-8").split(" ")[0])
				except:
					self.error("bad local version")
		return -1

	def _getPatchList(self, domain, destination):
		# Get the patch version
		patch_live_url = self._getPatchLiveUrl(domain)

		self.log("Patch Version : {}".format(self.patch_version))
		self.log("Downloading version xml...")
		xml = self.downloadFile(patch_live_url+"%05d/ryzom_%05d_debug.xml" % (self.patch_version, self.patch_version))
		if not xml:
			return ({}, [])
		self.log("Downloading idx...")
		patch_version = self.downloadFile(patch_live_url+"%05d/ryzom_%05d.idx" % (self.patch_version, self.patch_version))
		if patch_version:
			with open(d(destination, "unpack", "ryzom_%05d.idx" % self.patch_version), "wb") as f:
				f.write(patch_version)

		self.log("Getting bnp versions from xml...")
		
		root = xmltodict.parse(xml)
		total_files = 0
		files = {}
		for x in root["xml"]["_Files"]["_Files"]:
			versions = []
			all_versions = x["_Versions"]
			if type(all_versions) != list:
				all_versions = [all_versions]

			for v in all_versions:

				values = []
				for valname, val in v.items():
					if valname == "_HashKey":
						for hashval in val:
							values.append(int(hashval["@value"]))
					else:
						values.append(int(val["@value"]))
				versions.append(values)

			files[x["_FileName"]["@value"]] = versions
			total_files += 1

		self.log("Getting unpack informations from xml...")
		unpack_files = {} #Get bnp to unpack
		for x in root["xml"]["_Categories"]["_Category"]:
			bnp_name = ""
			all_files = x["_Files"]
			if type(all_files) != list:
				all_files = [all_files]
			for v in all_files:
				bnp_name = v["@value"]

			if "_UnpackTo" in x:
				unpack_files[bnp_name] = x["_UnpackTo"]["@value"] #Unpack .ref files, not the bnps
		self.log("All done!")
		return (files, unpack_files)

	def _checkDownloadedFileContent(self, filename, downloaded):
		self.total_downloaded += downloaded
		percent = (100*self.total_downloaded) / self.total_to_download
		if filename and percent % 10 == 0:
			self.setE("#-status", self._("downloading")+" <span style='color: #ffffff'>{}</span>".format(filename))
		self.setupE("#-file_progress", "style.width", "\"{}%\"".format(round(percent)))

	def _checkDownloadedAllFiles(self, downloaded):
		self.total_downloaded += downloaded
		percent = (100*self.total_downloaded) / self.total_to_download
		self.setupE("#-progress", "style.width", "\"{}%\"".format(round(percent)))

	def _downloadAndInstallFile(self, eid, patch_live_url, filename, patches, last_version, destination, unpack_to=""):
		download = patches == []
		if patches:
			self.total_downloaded = 0
			self.total_to_download = len(patches)
			self.setE("#-status", self._("patching")+" <span style='color: #ffffff'>{}</span>".format(filename))
			for patch in patches:
				url = patch_live_url+"%05d/%s_%05d.patch" % (int(patch[XML_VERSION]), p.splitext(filename)[0], int(patch[XML_VERSION]))
				content = self.downloadFile(url)
				if content == None:
					#TODO: self.setE("#_status_%d" % eid, "<span style='color: red'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
					download = True
					break

				with open(destination+"/unpack/"+filename+".patch", "wb") as f:
					f.write(content)

				if p.isfile(destination+"/unpack/"+filename):
					os.remove(destination+"/unpack/"+filename)

				if platform.system() == "Windows":
					dest = destination.encode("utf-8").decode("cp1252")
				else:
					dest = destination
				
				result = subprocess.run([dest+"/"+getPatcherName(), "-p", dest+"/unpack/"+filename+".patch", "-s", dest+"/data/"+filename, "-d", dest+"/unpack/"+filename], capture_output=True)
				if result.returncode == 0:
					try:
						os.remove(destination+"/unpack/"+filename+".patch")
						os.remove(destination+"/data/"+filename)
						os.rename(destination+"/unpack/"+filename, destination+"/data/"+filename)
						os.utime(destination+"/data/"+filename, (last_version[XML_FILETIME], last_version[XML_FILETIME]))
					except:
						self.error("Error in patch")
						download = True
						break
					self.log("File patched successfully to version {}{}{}".format(self.color("white"), patch[XML_VERSION], self.color("reset")))
					self._checkDownloadedFileContent("", 1)
				else:
					self.error("Error in patch")
					download = True
					break
			self.setupE("#-status_%d" % eid, "style.backgroundColor", "\"green\"")

		if download:
			url = patch_live_url+"%05d/%s.lzma" % (int(last_version[XML_VERSION]), filename)
			self.total_downloaded = 0
			self.total_to_download = int(last_version[XML_7ZFILESIZE])
			content = self.downloadFile(url, "GET", lambda x: self._checkDownloadedFileContent(filename, x))
			if content == None:
				#TODO: self.setE("#_status_%d" % eid, "<span style='color: red'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
				return

			if self.uncompress_queueA.empty():
				self.uncompress_queueA.put((eid, destination, filename, content, toRyzomPatchHex(last_version), unpack_to, last_version[XML_FILETIME]))
			else:
				self.uncompress_queueB.put((eid, destination, filename, content, toRyzomPatchHex(last_version), unpack_to, last_version[XML_FILETIME]))

	def _unpackFile(self, destination, filename, unpack_to):
		try:
			if unpack_to:
				if not p.isdir(d(destination, "unpack", "tmp")):
					os.makedirs(d(destination, "unpack", "tmp"))
				if platform.system() == "Windows":
					dest = destination.encode("utf-8").decode("cp1252")
				else:
					dest = destination
				result = subprocess.call([d(dest, getPatcherName()), "-u", d(dest, "unpack", filename), "-d", d(dest, "unpack" , "tmp")])
			else:
				if platform.system() == "Windows":
					dest = destination.encode("utf-8").decode("cp1252")
				else:
					dest = destination
				result = subprocess.call([d(dest, getPatcherName()), "-u", d(dest, "unpack", filename), "-d", dest+unpack_to[1:]])
		except:
			self.error("Can't unpack {}".format(filename))
			result = 1

		if result == 0:
			filename_no_ext, filename_ext = p.splitext(filename)
			if filename in self.unpackables:
				for unpacked_file in os.listdir(d(destination, "unpack", "tmp")):
					if not p.isfile(d(destination, "unpack", "tmp", unpacked_file)):
						continue
					unpacked_filename, unpacked_file_ext = p.splitext(unpacked_file)
					if not p.isdir(destination+unpack_to[1:]):
						os.makedirs(destination+unpack_to[1:])
					self.log("Move {} to {}".format(d(destination, "unpack", "tmp", unpacked_file), destination+unpack_to[1:]+unpacked_file))
					try:
						os.replace(d(destination, "unpack", "tmp", unpacked_file), destination+unpack_to[1:]+unpacked_file)
					except:
						self.error(d(destination, "unpack", "tmp" ,unpacked_file))
						pass
					if platform.system() == "Linux": # maybe on macos too
						if unpacked_file == getClientName():
							# made client exectuable
							st = os.stat(destination+unpack_to[1:]+unpacked_file)
							os.chmod(destination+unpack_to[1:]+unpacked_file, st.st_mode | stat.S_IEXEC)
		else:
			#TODO: self.setE("#_status_%d" % eid, "<span style='color: red'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
			pass

	def checkNeedUpdate(self, destination, domain, force=False):
		if not (self.download_queue.empty() and self.uncompress_queueA.empty() and self.uncompress_queueB.empty() and self.writedisk_queue.empty()):
			return
		
		if self.main.state == "checking":
			self.error("Allready checking")
			return
		
		self.main.setState("checking")
		self.setE("#-button", self._("please_wait"))
		
		patcher_exe = d(destination, getPatcherName())
		if not p.isfile(patcher_exe):
			if platform.machine().endswith("64"):
				client_zip = self.downloadFile("https://dl.ryzom.com/client_"+self.ryzom_platforms[platform.system()]+"64.zip")
			else:
				client_zip = self.downloadFile("https://dl.ryzom.com/client_"+self.ryzom_platforms[platform.system()]+"32.zip")
			if client_zip:
				filebytes = BytesIO(client_zip)
				myzipfile = zipfile.ZipFile(filebytes)
				myzipfile.extractall(destination)
			if platform.system() == "Linux":
				# made patcher exectuable
				st = os.stat(patcher_exe)
				os.chmod(patcher_exe, st.st_mode | stat.S_IEXEC)

		self.log("Cheking update in folder {} for {}".format(destination, domain))
		if not p.isdir(destination):
			os.makedirs(destination)
		
		# Check if need patch or not
		self.patch_version = self._getPatchVersion(domain, destination)
		self.local_version = self._getLocalPatchVersion(domain, destination)

		self.log("Remote patch version: {}, Local patch version: {}".format(self.patch_version, self.local_version))
		if (self.patch_version == self.local_version and not force) or self.main.state == "running":
			self._setReadyToPlay(domain)
			return


		files, unpack_files = self._getPatchList(domain, destination)

		patch_live_url = self._getPatchLiveUrl(domain)

		self.workers = []
		i = len(files.items())+1
		patches_to_do = []
		
		if platform.system() == "Windows":
			if not p.isfile(d(destination, "platforms", "qwindows.dll")) and p.isfile(d(destination, "qwindows.dll")):
				if not p.isdir(d(destination, "platforms")):
					os.makedirs(d(destination, "platforms"))
				shutil.copyfile(d(destination, "qwindows.dll"), d(destination ,"platforms" ,"qwindows.dll" ))
		
		total_size = 0
		all_files = files.items()
		
		self.setE("#-infos", self.getTemplateV2("ryzom_installer:progression"))
		self.warning(self.getTemplateV2("ryzom_installer:progression"))

		total_files = len(all_files)
		i = 0
		
		# Clean unpack
		self.log("Cleaning unpack...")
		for filename in os.listdir(d(destination, "unpack")):
			if p.isfile(d(destination, "unpack", filename)) and not filename in self.unpackables and filename != "%s.version" % domain and filename != "ryzom_%05d.idx" % self.patch_version:
				try:
					os.remove(d(destination, "unpack", filename))
				except:
					self.warning("Can't delete {} in unpack/".format(filename))
		self.log("done!")

		self.log("Start checking of files...")
		for filename, versions in all_files:
			i += 1
			version = versions[-1]
			total_size += version[2]
			filename_no_ext, filename_ext = p.splitext(filename)
			if (filename[:6] != "exedll" or filename in self.unpackables) and filename_ext != ".ref":
				self.setupE("#-progress-text", "innerText", "\""+self._("checking")+" {}...\"".format(filename))
				self.setupE("#-progress-bar", "style.width", "\"{}%\"".format(round((100 * i) / total_files)))
				if filename in self.unpackables:
					if p.isfile(d(destination, "unpack", filename)):
						os.utime(d(destination, "unpack", filename), (version[XML_FILETIME], version[XML_FILETIME]))
						uncorrect_file = False
					else:
						uncorrect_file = True

					unpack_to = unpack_files[filename]
					# Download lastest sha1
					sha1 = self.downloadFile(patch_live_url+"%05d/%s.sha1" % (self.patch_version, filename_no_ext))
					if sha1:
						for h in sha1.decode("utf-8").split("\n"):
							if not h:
								continue
							sh = h.split(" ")
							if len(sh) == 3:
								remote_sha1 = sh[0]
								unpack_file = sh[2]
								if p.isfile(d(destination+unpack_to[1:], unpack_file)):
									with open(d(destination+unpack_to[1:], unpack_file), "rb") as f:
										local_sha1 = hashlib.sha1(f.read()).hexdigest()
										if local_sha1 != remote_sha1:
											uncorrect_file = True
								else:
									self.log("File not found: {}".format(d(destination+unpack_to[1:], unpack_file)))
									uncorrect_file = True
								
					versions = files[filename]
					if uncorrect_file:
						self.warning("{} need patch...".format(filename))
						patches_to_do.append([filename, [], versions[-1], unpack_to])
				else:
					destination_file = d(destination, "data", filename)

					vers = versions[-1]
					remote_sha1 = toRyzomPatchHex(vers)
					unpack_to = ""
					if filename in unpack_files:
						unpack_to = unpack_files[filename]
					
					if not p.isfile(destination_file):
						self.log("File not found : {}".format(destination_file))
						patches_to_do.append([filename, [], versions[-1], unpack_to])
					else:
						stats = os.stat(destination_file)
						if version[1] != stats.st_size or version[XML_FILETIME] != stats.st_mtime: # something wrong with this file (size, mtime or both)
							with open(d(destination, "data" , filename), "rb") as f:
								local_sha1 = hashlib.sha1(f.read()).hexdigest()
							have_version = None
							
							if remote_sha1 == local_sha1: # in this case, mtime are different but it's the same file. So, we update the mtime
								os.utime(d(destination, "data", filename), (version[XML_FILETIME], version[XML_FILETIME]))
								continue
							
							for v in range(len(versions) - 1): # get the version of the file (if possible)
								vers = versions[v]
								remote_sha1 = toRyzomPatchHex(vers)
								if remote_sha1 == local_sha1:
									self.log("Found the version of this file: {}".format(vers[XML_VERSION]))
									have_version = v+1
									break
							
							patches_needed = []

							if have_version:
								size_of_all_patches = 0
								for v in range(len(versions)-have_version):
									patches_needed.append(versions[have_version+v])
									size_of_all_patches += int(versions[have_version+v][XML_PATCHSIZE])
								
								if int(versions[-1][XML_7ZFILESIZE]) < size_of_all_patches: # The sum of all patches are higher than the 7z file. So don't use patchs!
									self.log("Too much patchs, better download full file")
								else:
									self.log("This file need {} patches".format(len(patches_needed)))
							else:
								self.warning("File not found in versions")

							patches_to_do.append([filename, patches_needed, versions[-1], unpack_to])
		
		current_version = 99999
		total_patches = 0
		for ptodo in patches_to_do:
			total_patches += len(ptodo[1])
			if ptodo[2] and ptodo[2][0] < current_version:
				current_version = ptodo[2][0]

		self.patch_destination = destination
		if patches_to_do:
			with open(d(self.patch_destination, "show_eula"), "w") as f:
				f.write("1")
			
			self.patches_to_do = patches_to_do
			self.setE("#-button", self._("update"))
			self.setE("#-tooltip", self._("need_update"))
			self.main.setState("need_update")
			patch_change = "to v{}".format(self.patch_version)
			if current_version < self.patch_version:
				patch_change = "from v{} ".format(current_version)+patch_change
			self.setE("#-infos", ("<span class='message'>"+self._("patching")+" {}</span><br />{} "+self._("files_need_update")+". {} "+self._("patches_to_do")).format(patch_change, len(patches_to_do), total_patches))
			self.setupE("#-button", "onclick", "function() {{ pywebview.api.run('{}', 'Update', '{}'); return false }}".format(self.html_id, domain))
		else:
			if self.patch_version != self.local_version:
				with open(d(destination, "unpack", domain+".version"), "wb") as f:
					f.write("{} {}".format(self.patch_version, self.patch_version).encode("utf-8"))
			self._setReadyToPlay(domain)
	
	def udpateFiles(self, domain):
		if not p.isdir(d(self.patch_destination, "data")):
			os.makedirs(d(self.patch_destination, "data"))

		if not p.isdir(d(self.patch_destination, "unpack")):
			os.makedirs(d(self.patch_destination, "unpack"))
		
		self.setE("#-infos", "<div id='"+self.html_id+"-status'></div><div id='"+self.html_id+"-file_progress'></div><div id='"+self.html_id+"-slots'></div>")
		eid = 0
		for filename, patches_needed, version, unpack_to in self.patches_to_do:
			if filename:
				self.addToE("#-slots", "<div id='{}-status_{}' class='{}-bnpslot'><span class='tooltip'>{}</span></div>".format(self.html_id, eid, self.html_id,  filename[:-4]))
				self.download_queue.put((eid, self._getPatchLiveUrl(domain), filename, patches_needed, version, self.patch_destination, unpack_to))
				eid += 1
		self.addToE("#-slots", "<div style='clear: both'></div>")
		self.download_queue.join()
		self.uncompress_queueA.join()
		self.uncompress_queueB.join()
		self.writedisk_queue.join()
		self.log("Update finished !")
		
		with open(self.patch_destination+"/unpack/%s.version" % domain, "w") as f:
			f.write("{} {}".format(self.patch_version, self.patch_version))
		self._setReadyToPlay(domain)




class RyzomInstaller(KyssModule):

	running_clients = []

	def _init(self):
		self.state = "waiting"
		self.first_login = True
		self.logged = False
		self.servers = None
		self.profiles = None
		#self.need_setup_main = False
		self.ryzom_roaming_path = appdirs.user_data_dir("Ryzom", "", roaming=True)
		self.ryzom_user_path = appdirs.user_data_dir("Ryzom", "", roaming=False)
		self.config = KyssConfig(d(self.ryzom_roaming_path, "ryzom.ini"))
		self.version = int(self.config.get("latest", "version", "1"))
		if self.version < 2:
			self.config.reset()
			self.config.set("latest", "version", str(INI_LAST_VERSION))
		self.clientInstaller = RyzomClientInstaller()
		self.clientInstaller.setMain(self)
		self.clientInstaller.config = self.config

	def setState(self, state):
		self.log("Set state to {}".format(state))
		self.state = state


	def getUsedZones(self):
		return {"header": 1, "main": 500, "menu": 100}

	def setWindow(self, window):
		KyssModule.setWindow(self, window)
		self.clientInstaller.setWindow(window)

	def getRunningClients(self):
		clients = []
		processName = getClientName()
		for proc in psutil.process_iter():
			try:
				if processName.lower() in proc.name().lower():
					clients.append((proc.pid, proc.name(), proc.cmdline(),))
			except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
				pass
		return clients

	def start(self):
		self.config.refresh()

		self.selected_profile = ""
		self.setE("#-select-profiles", "")
		self.hideE("#-select-profiles")

		cfg_ini = self.getModule("ryzom_config_ini")

		all_profiles = cfg_ini.getProfilesFromIni()
		
		profiles_atys = profiles_yubo = profiles_gingo = profiles_rendor = []
		if "Atys" in all_profiles:
			profiles_atys = self.templatize(all_profiles["Atys"], ("name", "shard", "folder"))
		if "Yubo" in all_profiles:
			profiles_yubo = self.templatize(all_profiles["Yubo"], ("name", "shard", "folder"))
		if "Gingo" in all_profiles:
			profiles_gingo = self.templatize(all_profiles["Gingo"], ("name", "shard", "folder"))
		if "Rendor" in all_profiles:
			profiles_rendor = self.templatize(all_profiles["Rendor"], ("name", "shard", "folder"))
				
		if profiles_atys:
			selected_profile = profiles_atys[0]["_id_"]
		else:
			selected_profile = ""
			
		self.setE("#-select-profiles", self.getTemplateV2("profiles", {
			"profiles_atys": profiles_atys,
			"profiles_yubo": profiles_yubo,
			"profiles_gingo": profiles_gingo,
			"profiles_rendor": profiles_rendor,
			"profiles_yubo?": len(profiles_yubo) > 0,
			"profiles_gingo?": len(profiles_gingo) > 0,
			"profiles_rendor?": len(profiles_rendor) > 0,
			}))
		self.showE("#-select-profiles")

		self.call_SelectProfile(selected_profile)



	def call_SelectShard(self, shard):
		cfg_ini = self.getModule("ryzom_config_ini")
		self.log("Selecting shard {}".format(shard))
		domain = cfg_ini.getDomainName(shard)
		servers = cfg_ini.getServersFromIni()

		if shard in servers and type(servers[shard]) == str:
			server_location = servers[shard]
		else:
			server_location = ""

		if not p.isdir(server_location):
			time.sleep(1)
			self.getModule("app").call_ShowMainPage("config")
			self.getModule("ryzom_config_ini").setup("servers")
			return

		if domain == "ryzom_live" and self.getConfig("mods", "beta_test") == "1":
			domain = "ryzom_beta"


		self.updateClientsRunning()
		
		if len(self.getRunningClients()) > 0:
			self.setE("#-infos", self._("patch_warning_client_running"))

		if platform.system() == "Darwin":
			self.server_location = server_location+"/Ryzom.app/Contents/Resources"
		else:
			self.server_location = server_location

		self.selected_shard = shard
		self.domain = domain
		self.log(self.server_location)

		self.clientInstaller.checkNeedUpdate(self.server_location, self.domain)
		self.setState("waiting")

	def call_SelectProfile(self, profile):
		self.log("Select profile {}".format(profile))
		self.selected_shortcut = ""
		self.setE("#-select-shortcuts", "")
		self.hideE("#-select-shortcuts")
		selected_shard = "Atys"
		cfg_ini = self.getModule("ryzom_config_ini")
		self.selected_profile = profile
		all_profiles = cfg_ini.getProfilesFromIni()
		for shard_name, shard_profiles in all_profiles.items():
			if profile in shard_profiles:
				selected_shard = shard_name

		shortcuts = cfg_ini.getShortcutsFromIni(profile, selected_shard, skip_disabled=True)
		
		if profile and shortcuts:
			shortcuts = self.templatize(shortcuts, ("name", "args"))
			if self.config.get(profile, "last_shortcut"):
				self.selected_shortcut = self.config.get(profile, "last_shortcut")
				self.log("Select last shortcut {}".format(self.selected_shortcut))
			elif shortcuts:
				self.selected_shortcut = shortcuts[0]["_id_"]
				self.log("Select shortcut {}".format(self.selected_shortcut))
			
			for i in range(len(shortcuts)):
				if shortcuts[i]["_id_"] == self.selected_shortcut:
					shortcuts[i]["selected"] = "selected=\"selected\""
				else:
					shortcuts[i]["selected"] = ""

			if len(shortcuts) > 0:
				self.setE("#-select-shortcuts", self.getTemplateV2("shortcuts", {"shortcuts": shortcuts}))
				self.showE("#-select-shortcuts")

		self.call_SelectShard(selected_shard)

	def call_SelectShortcut(self, shortcut):
		self.selected_shortcut = shortcut


	def call_Setup(self):
		self.setup()

	def call_Update(self, domain):
		if self.state == "updating" or self.state == "checking" or self.state == "running":
			return

		self.setE("#-button", self._("please_wait"))
		self.setState("updating")
		self.clientInstaller.udpateFiles(domain)

	def call_CheckNeedUpdate(self):
		self.clientInstaller.checkNeedUpdate(self.server_location, self.domain, True)

	def call_OpenLoginPopup(self, token):
		self.switchE("#-menu-content")

	def call_LogOut(self, token):
		self.logoutWindow = KyssModule.webview.create_window("Ryzom "+self._("logout"), url="https://me.ryzom.com/api/oauth/logout?access_token="+token)
		try:
			self.logoutWindow.events.loaded += self.onLoadedLogoutWindow
		except:
			self.logoutWindow.events.loaded += self.onLoadedLogoutWindow

	def call_LogIn(self):
		try:
			self.authWindow = KyssModule.webview.create_window("Ryzom "+self._("login"),  width=1024, height=650, icon="data/icon", url="https://me.ryzom.com/api/oauth/authorize?response_type=code&client_id=ryztart&redirect_uri=https%3A%2F%2Fme.ryzom.com%2Fapi%2Foauth%2Fcallback&scope=ryztart&state=ryztart&lang="+KyssModule.lang)
		except:
			self.authWindow = KyssModule.webview.create_window("Ryzom "+self._("login"),  width=1024, height=650,  url="https://me.ryzom.com/api/oauth/authorize?response_type=code&client_id=ryztart&redirect_uri=https%3A%2F%2Fme.ryzom.com%2Fapi%2Foauth%2Fcallback&scope=ryztart&state=ryztart&lang="+KyssModule.lang)

		try:
			self.authWindow.closed += self.onCloseAuthWindow
			self.authWindow.loaded += self.onLoadedAuthWindow
		except:
			self.authWindow.events.closed += self.onCloseAuthWindow
			self.authWindow.events.loaded += self.onLoadedAuthWindow

	
	def call_Play(self):
		cfg_ini = self.getModule("ryzom_config_ini")
		
		self.log("Selected [{}] [{}] [{}]".format(self.selected_shard, self.selected_profile, self.selected_shortcut))
		
		all_profiles = cfg_ini.getProfilesFromIni()
		profiles = {}
		for shard_name, shard_profiles in all_profiles.items():
			for profile_name, profile in shard_profiles.items():
				profiles[profile_name] = profile
		shortcuts = cfg_ini.getShortcutsFromIni(self.selected_profile)

		if self.selected_profile in profiles:
			self.config.set(self.selected_profile, "last_shortcut", self.selected_shortcut)
			self.config.save()
			folder = profiles[self.selected_profile][1]
			shard = profiles[self.selected_profile][2]
		else:
			folder = ""
			shard = "Atys"

		ryzom_path = self.config.get(shard, "location")
		if not ryzom_path:
			ryzom_path = self.config.get("Atys", "location")
		if not ryzom_path or not p.isdir(ryzom_path):
			time.sleep(1)
			self.getModule("app").call_ShowMainPage("config")
			self.getModule("ryzom_config_ini").setup("servers")
			return

		
		if self.selected_shortcut in shortcuts:
			args = shortcuts[self.selected_shortcut][1]
		else:
			args = ""
	
		cfg_ini.updateLangInProfile(shard, KyssModule.lang, folder)
	
		client_name = getClientName()
		client_args = [client_name]
		
		if folder != "":
			client_args.append("--profile")
			client_args.append(folder)

		user_args = args.split(" ")
		client_args += user_args

		self.running_clients = self.getRunningClients()
		for running_client in self.running_clients:
			if user_args[0] != "" and len(running_client[2]) > 3 and running_client[1] == folder and user_args[0] == running_client[2][3]:
				self.setE("#-infos", "<span class='error'>"+self._("account_already_connected")+"</span><br />".format(len(self.running_clients)+1))
				return

		shell = True
		if platform.system() == "Linux":
			# made client exectuable
			client_args[0] = d(ryzom_path, client_args[0])
			st = os.stat(ryzom_path+"/"+client_name)
			os.chmod(ryzom_path+"/"+client_name, st.st_mode | stat.S_IEXEC)
			shell = False
		elif platform.system() == "Darwin":
			shell = False

		client_args.append("--nopatch")
		client_args.append("1")

		# Check if require EULA and move it to profile folder
		if p.isfile(d(ryzom_path, "show_eula")):
			shutil.move(d(ryzom_path, "show_eula"), d(self.ryzom_roaming_path, folder, "show_eula"))

		self.log("Run in {}: {}".format(ryzom_path, " ".join(client_args)))

		self.updateClientsRunning()

		proc = subprocess.run(client_args, cwd=ryzom_path, shell=shell, capture_output=True)
		if proc.returncode != 0:
			self.setE("popup", self.getTemplateV2("error_running_ryzom", {"error": proc.stderr.decode()}))
			self.showE("popup")

		self.updateClientsRunning()

	def updateClientsRunning(self):
		self.running_clients = self.getRunningClients()
		if len(self.running_clients) == 0:
			self.setState("waiting")
			self.setE("#-infos", self._("ready_to_play")+"<br />")
		else:
			self.setState("running")
			self.setE("#-infos", self._("running_clients", len(self.running_clients))+"<br />")

	def call_Configure(self):
		cfg_ini = self.getModule("ryzom_config_ini")

		self.log("Selected [{}] [{}] [{}]".format(self.selected_shard, self.selected_profile, self.selected_shortcut))

		all_profiles = cfg_ini.getProfilesFromIni()
		profiles = {}
		for shard_name, shard_profiles in all_profiles.items():
			for profile_name, profile in shard_profiles.items():
				profiles[profile_name] = profile
		shortcuts = cfg_ini.getShortcutsFromIni(self.selected_profile)

		if self.selected_profile in profiles:
			self.config.set(self.selected_profile, "last_shortcut", self.selected_shortcut)
			self.config.save()
			folder = profiles[self.selected_profile][1]
			shard = profiles[self.selected_profile][2]
		else:
			folder = ""
			shard = "Atys"

		ryzom_path = self.config.get(shard, "location")
		if not ryzom_path:
			ryzom_path = self.config.get("Atys", "location")
		if not ryzom_path or not p.isdir(ryzom_path):
			time.sleep(1)
			self.getModule("app").call_ShowMainPage("config")
			self.getModule("ryzom_config_ini").setup("servers")
			return

		client_name = getConfiguratorName()
		client_args = [client_name]
		
		if folder != "":
			client_args.append("--profile")
			client_args.append(folder)
				
		shell = True
		if platform.system() == "Linux":
			# made client exectuable
			client_args[0] = d(ryzom_path, client_args[0])
			st = os.stat(d(ryzom_path, client_name))
			os.chmod(d(ryzom_path, client_name), st.st_mode | stat.S_IEXEC)
			shell = False
		elif platform.system() == "Darwin":
			shell = False

		subprocess.run(client_args, cwd=ryzom_path, shell=shell)

	def onCloseAuthWindow(self):
		rci = self.getModule("ryzom_config_ini")
		rci._init()
		self.setup()
	
	def onLoadedLogoutWindow(self):
		try:
			self.logoutWindow.destroy()
		except:
			pass
		self.setup()

	def onLoadedAuthWindow(self):
		while self.authWindow:
			try:
				url = self.authWindow.get_current_url()
			except KeyError:
				return
				
			if not url:
				return

			if url[:37] == "https://me.ryzom.com/api/oauth/bypass":
				try:
					self.authWindow.destroy()
					self.setConfig("me", "uid", "skip")
					self.setConfig("me", "token", "skip")
				except:
					pass
				self.setup()
			elif url[:38] == "https://me.ryzom.com/api/oauth/success":
				try:
					token = self.authWindow.get_current_url().split("=")[1]
				except KeyError:
					return
				
				userInfos = self.downloadFile("https://me.ryzom.com/api/oauth/user?access_token="+token)
				try:
					userInfos = json.loads(userInfos)
				except:
					pass
				self.setConfig("me", "uid", userInfos["id"])
				self.setConfig("me", "token", token)
				rci = self.getModule("ryzom_config_ini")
				rci.setup()
				try:
					self.authWindow.destroy()
				except:
					pass
			else:
				time.sleep(1)

	def setup(self):
		self.log("Setup Ryzom Installer")
		try:
			humanize.i18n.activate(locale.getdefaultlocale()[0])
		except:
			pass

		token = self.getConfig("me", "token")
		self.userInfos = {"name": "", "result": "ko", "message": "bad json"}
		if token and token != "skip":
			self.log("Getting access token...")
			userInfos = self.downloadFile("https://me.ryzom.com/api/oauth/user?access_token="+token)
			try:
				self.userInfos = json.loads(userInfos)
			except Exception as e:
				self.error(e)
				pass

		if self.userInfos["result"] == "ko" and  token != "skip":
			if self.first_login:
				self.first_login = False
				self.call_LogIn()
				return
		else:
			self.first_login = False

		self.running_clients = self.getRunningClients()
		if self.state == "updating" or self.state == "checking":
			self.warning("State are {}. Bypassing...".format(self.state))
			return
		elif len(self.running_clients) and self.state == "running":
			self.warning(f"{self.running_clients = }")
			self.warning("{} client(s) are running. Bypassing...".format(len(self.running_clients)))
			return
		elif self.state == "running":
			self.setState("waiting")

		rci = self.getModule("ryzom_config_ini")
		rci.config.refresh()
		## Load saved servers and profiles from ryzom.ini
		try:
			servers = rci.getServersFromIni()
		except:
			time.sleep(2)
			servers = rci.getServersFromIni()

		if self.userInfos["result"] == "ok":
			if self.userInfos["subscription"]:
				subtime = humanize.naturaldelta(parser.parse(self.userInfos["subscription"]["end"]) - dt.datetime.now())
			else:
				subtime = ""
			tmpl = self.getTemplateV2("header", {
				"username": self.userInfos["name"],
				"f2p?": self.userInfos["premium"] == "f2p",
				"premium?": self.userInfos["premium"] == "premium",
				"subtime": subtime,
				"sub?": self.userInfos["subscription"] and self.userInfos["subscription"]["type"] == "sub",
				"nosub?": self.userInfos["subscription"] and self.userInfos["subscription"]["type"] == "nosub",
				"logged?": True,
				"token" : token})
		else:
			tmpl = self.getTemplateV2("header", {
				"notlogged?": True,
			})

		self.setZone("header", tmpl)
		self.showZone("header")

		tmpl = self.getTemplateV2("main", {"button_label": self._("ryzom_client_installer.checking")})
		self.setZone("main", tmpl)

		servers_tmpl = self.getTemplateV2("servers", {"servers": self.templatize(servers)})
		#self.setE("#-select-servers", servers_tmpl)

		KyssModule.setup(self)
		return self.start()
