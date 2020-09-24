import os
import sys
import platform
import glob
import hashlib
import xml.etree.ElementTree as ET
import lzma
import threading
import subprocess

from os import path as p

from module import Module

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

class Installer(Module):

	def getUsedZones(self):
		return {"main": 1}

	def downloadAndInstallFile(self, eid, filename, patches, last_version, destination, unpack_to=""):
		self.pool_sema.acquire()
	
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
				print("ici")
				url = self.patch_live_path+"%05d/%s_%05d.patch" % (int(patch[XML_VERSION]), os.path.splitext(filename)[0], int(patch[XML_VERSION]))
				content = self.downloadFile(url);
				if content == None:
					self.setE("installer_status_%d" % eid, "<span style='color: red'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
					download = True
					break
					
				with open(destination+"/unpack/"+filename+".patch", "wb") as f:
					f.write(content)
				
				if os.path.isfile(destination+"/unpack/"+filename):
					os.remove(destination+"/unpack/"+filename)
				print("A")
				result = subprocess.call(["modules/installer/ryzom_client_patcher", "-p", destination+"/unpack/"+filename+".patch", "-s", destination+"/data/"+filename, "-d", destination+"/unpack/"+filename])
				print("B")
				if result == 0:
					print("C")
					os.remove(destination+"/unpack/"+filename+".patch")
					os.remove(destination+"/data/"+filename)
					os.rename(destination+"/unpack/"+filename, destination+"/data/"+filename)
					print("D")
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
			url = self.patch_live_path+"%05d/%s.lzma" % (int(last_version[XML_VERSION]), filename)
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
			else:
				# Todo: manage error message
				print("[%s]-[%s]" % (local_sha1, toRyzomPatchHex(last_version)))
				self.setE("installer_status_%d" % eid, "<span style='color: red'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
				unpack_to = False
			
			self.workers[eid] = None

		if unpack_to:
			result = subprocess.call(["modules/installer/ryzom_client_patcher", "-u", destination+"/data/"+filename, "-d", destination+unpack_to[1:]])
			if result == 0:
				print("unpack ok")
				self.setE("installer_status_%d" % eid, "<span style='color: lightgreen'>&#9632;</span><span class='tooltip'>%s</span>" % filename)
			else:
				print("BAD !!!!!", result)
				self.setE("installer_status_%d" % eid, "<span style='color: red'>&#9632;</span><span class='tooltip'>%s</span>" % filename)

	
		self.pool_sema.release()


	def installRyzom(self, destination, domain="live"):
		if not os.path.isdir(destination+"/data"):
			os.makedirs(destination+"/data")

		if not os.path.isdir(destination+"/unpack"):
			os.makedirs(destination+"/unpack")
		
		# Get the patch version
		self.patch_live_path = "https://yubo.ryzom.com/patch_live/"
		
		# Get local patch version
		#print(self.modules["Ryzomcfg"].getCfg(destination+"/client_default.cfg").printAll())
		
		url = self.patch_live_path + "ryzom_%s.version" % domain
		patch_version = int(self.downloadFile(url).decode("utf-8").split(" ")[0])
		print("WE NEED : %d" % patch_version)
		xml = self.downloadFile(self.patch_live_path+"%05d/ryzom_%05d_debug.xml" % (patch_version, patch_version))
		root = ET.fromstring(xml)
		files = {}
		for x in root.findall("_Files/_Files"):
			versions = []
			for v in x.findall("_Versions"):
				values = []
				for val in v:
					values.append(int(val.get("value")))
				versions.append(values)
			files[x[0].get("value")] = versions
		
		unpack_files = {} #Get bnp to unpack
		for x in root.findall("_Categories/_Category"):
			bnp_name = ""
			for v in x.findall("_Files"):
				bnp_name = v.get("value")

			for v in x.findall("_UnpackTo"):
				unpack_files[bnp_name[:-4]+"_.ref"] = v.get("value") #Unpack .ref files, not the bnps

		self.pool_sema = threading.BoundedSemaphore(value=10)

		self.addHtml("main", "Download and install: <br />")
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

		for filename, versions in files.items():
			i -= 1
			if (filename[:6] != "exedll" or filename == exedll_name) and not filename in ("fonts.bnp", "packedsheets.bnp", "cfg.bnp", "examples.bnp", "user.bnp"):
				#print(i, filename)
				version = versions[-1]
				destination_file = destination+"/data/%s" % filename
				if not os.path.isfile(destination_file): # create an empty file who will be patched
					f = open(destination_file, "wb")
					f.close()
						
				stats = os.stat(destination_file)
				
				if filename[-4:] == ".ref" or version[1] != stats.st_size or version[3] != stats.st_mtime: # something wrong with this file (size, mtime or both)
					print()
					print("="*80)
					print(filename)
					print("="*80)
					with open(destination+"/data/%s" % filename, "rb") as f:
						local_sha1 = hashlib.sha1(f.read()).hexdigest()
					print(local_sha1)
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
							patches_needed = []
					else:
						print("File not found in versions")
					
					unpack_to = ""
					if filename in unpack_files:
						unpack_to = unpack_files[filename]
					print(unpack_files, filename)
					self.addHtml("main", "<div id='installer_status_%d' class='installer-file' style='float: left'>&#9633;<span class='tooltip'>%s</span></div>" % (len(self.workers), filename[:-4]))
					worker = threading.Thread(name = "Thread#%s" % filename, target=self.downloadAndInstallFile, args=(len(self.workers), filename, patches_needed, versions[-1], destination, unpack_to))
					self.workers.append(worker)
					worker.start()
		print("OOOOOOOOOOOOOOOOOOK", platform.machine())
	
	def _stop(self):
		return
		for worker in self.workers:
			if worker:
				worker.StopAsked = True
	
	def setup(self):
		self.installRyzom("/FastGames/Ryzom/ryzom_dev", "dev")
		
		return
		
		
		
		path = p.expanduser("~/.local/share/Ryzom/ryzom_live/data")
		dirs = os.listdir( path )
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
				
		self.log("setup")
		html = "Looking for Ryzom installations...<br />"
		self.addHtml("main", html)
		self.system = platform.system()

		self.ryzom_path = ""
		if self.system == "Linux":
			path = p.expanduser("~/.local/share/Ryzom")
			if p.isdir(path):
				self.ryzom_path = path

		if self.ryzom_path:
			html = "Found Ryzom path at %s<br />" % self.ryzom_path

			# Look for Server installations
			servers={}
			for root, dirs, files in os.walk(self.ryzom_path):
				for i in dirs:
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


			# Look for profiles
			profiles={}
			with os.scandir(self.ryzom_path) as it:
				for entry in it:
					if entry.is_dir():
						config_file = p.join(self.ryzom_path, entry.name, "client.cfg")
						if p.isdir(p.join(self.ryzom_path, entry.name, "save")) and  p.isfile(config_file):
							print("ok")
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

