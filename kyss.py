import os
import sys
import time
import gitlab
import shutil
import hashlib
import platform
import subprocess
import configparser


### Read the config of app
config = configparser.ConfigParser()
try:
	config.read("data/app.ini")
except Exception as e:
	print(c("magenta"), "No app.ini. Using default values")
params = dict(config.items("kyss"))
default_params = {"name": "My Kyss App", "author": "Me", "version_major": "0", "version_minor": "1",
	"windows_gui": "", "linux_gui": "qt", "webview_geometry": "1000x600", "branch": "master"}
for n,v in default_params.items():
	if not n in params:
		params[n] = v

### Print utilities
def c(name):
	codes = {"red": "31", "green": "32", "yellow": "33", "blue": "34", "magenta": "35", "cyan": "36", "white": "37", "reset": "39"}
	return "\033["+codes[name]+"m"
	
def log(log):
	print(c("green"), "[Kyss]", log, c("reset"))

def warning(log):
	print(c("magenta"), "[Kyss]", log, c("reset"))

def error(log):
	print(c("red"), "[Kyss]", log, c("reset"))

try:
	import tkinter as tk
	tkAvailable = True
except:
	tkAvailable = False

if tkAvailable:

	class KyssProgressBar(tk.Tk):
		
		def __init__(self, callback):
			print("init progress bar")
			tk.Tk.__init__(self)
			self.title("Kyss Self Updater")
			self.frame = tk.Frame(self, bg="#222")
			self.frame.pack(side="top", fill="both", expand=True)
			
			canvas = tk.Canvas(self.frame, bg="#070707", highlightthickness=0)
			canvas.pack(side="top")
			self.active = True
			self.lastValue = -1
			self.parent = self.frame
			self.width = width = 420
			self.height = height = 80
			color = "#ffffff"
			
			canvas.configure(height=height, width=width)
			fill_out = canvas.create_rectangle(0, 0, 0, height, fill="#333", outline=color)
			canvas.coords(fill_out, (15, 15, width-15, 35))
			self.fill_rec = canvas.create_rectangle(0, 10, 0, 10+height, fill=color, outline=color)
			self.info = canvas.create_text(width/2, 10+height/2, font="Lucida 9", text="Preparing installation...", fill="white")
			self.value = 0
			self.canvas = canvas

			self.after(100, lambda: callback(self))
			self.mainloop()
		
		def setValue(self, value, message=""):
			if not self.active:
				return
			
			if value == self.lastValue:
				return
			
			self.lastValue = value
			self.canvas.coords(self.fill_rec, (15, 15, ((self.width-15)*value)/100, 35))
			self.canvas.delete(self.info)
			self.info = self.canvas.create_text(self.width/2, 10+self.height/2, font="Lucida 9", text=message, fill="white")
			self.parent.update()
			print(c("green")+"{}%".format(value)+c("green"), message, c("reset"))

			if value == 100:
				self.destroy()
				self.quit()

else:
	try:
		result = subprocess.run(["zenity", "--help"], capture_output=True)
		ZenityAvailable = True
	except:
		ZenityAvailable = False
		
	if ZenityAvailable:
		class KyssProgressBar():
			def __init__(self, doSelfUpdate):
				self.p = subprocess.Popen(["zenity", "--progress", "--percentage=0", "--text=Updating...", "--auto-close=1", "--title=Kyss Self Updater"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
				doSelfUpdate(self)
			
			def setValue(self, value, message=""):
				self.p.stdin.write(('%d\n' % value).encode())
				self.p.stdin.write(('# %s\n' % message).encode())
				self.p.stdin.flush()
				print(c("green")+"{}%".format(value)+c("green"), message, c("reset"))
	else:
		class KyssProgressBar():
			def __init__(self, doSelfUpdate):
				doSelfUpdate(self)
			
			def setValue(self, value, message=""):
				print(c("green")+"{}%".format(value)+c("green"), message, c("reset"))


def doSelfUpdate(progress):
	# The Gitlab way to update Kyss App
	files_infos = []
	files_hashes = []
	if params["update_url"] == "https://gitlab.com":
		import gitlab
		try:
			gl = gitlab.Gitlab("https://gitlab.com")
			project = gl.projects.get(params["update_project"])
			files_infos = project.files.raw("files.info", ref=params["update_branch"]).decode("utf-8").split("\n")
			files_hashes = project.files.raw("files.sha1", ref=params["update_branch"]).decode("utf-8").split("\n")
		except:
			error("Gitlab not available")

	files_sha1 = {}
	for files_hash in files_hashes:
		sline = files_hash.split(" ")
		if len(sline) == 3:
			files_sha1[sline[2]] = sline[0]

	total = len(files_infos)
	done = 0
	for file_info in files_infos:
		infos = file_info.split(" ")
		done += 1
		progress.setValue(round((100*done)/total), "Updating File {}...".format(infos[0]))
		time.sleep(0.001)
		continue
		if len(infos) > 2 and infos[0][-4:] != ".tmp" and not "__pycache__" in infos[0]:
			need_log = False
			local_sha1 = ""
			if os.path.isfile(infos[0]):
				stats = os.stat(infos[0])
				if int(infos[1]) != stats.st_size or int(infos[2]) != stats.st_mtime:
					if int(infos[1]) != stats.st_size:
						warning("{} size error: {} vs {}...".format(infos[0], stats.st_size, infos[1]))
					else:
						warning("{} mtime error: {} vs {}...".format(infos[0], stats.st_mtime, infos[2]))
					
					with open(infos[0], "rb") as f:
						local_sha1 = hashlib.sha1(f.read()).hexdigest()
					need_log = True
			else:
				local_sha1 = "no file"
			
			if local_sha1 and infos and infos[0] in files_sha1 and local_sha1 != files_sha1[infos[0]]:
				error("{} Sha1 differs, updating...".format(infos[0]))
				
				dirname = os.path.dirname(infos[0])
				if not os.path.isdir(dirname):
					os.makedirs(dirname)

				with open(infos[0]+".tmp","wb") as f:
					project.files.raw(infos[0], ref="master", streamed=True, action=f.write)

				with open(infos[0]+".tmp", "rb") as f:
					downloaded_sha1 = hashlib.sha1(f.read()).hexdigest()
				
				if downloaded_sha1 == files_sha1[infos[0]]:
					log("Patched successfuly!")
					shutil.copyfile(infos[0]+".tmp", infos[0])
				else:
					#Todo: manage this error better
					error("Patched corrumpted...")
				try:
					os.remove(infos[0]+".tmp")
				except:
					pass
			elif need_log:
				log("OK")

			# Update modification time
			stats = os.stat(infos[0])
			os.utime(infos[0], (int(infos[2]), int(infos[2])))
			stats = os.stat(infos[0])
		done += 1


def startWebApp(params):
	import webview
	from app import App

	app = App()
	min_width, min_height = params["webview_geometry"].split("x")
	size = app.getConfig("app", "size")
	if size:
		width, height = size.split("x")
	else:
		width, height = min_width, min_height
	
	
	try:
		window = webview.create_window(params["name"], icon="data/icon", js_api=app, width=int(width), height=int(height), min_size=(int(min_width), int(min_height)))
	except:
		window = webview.create_window(params["name"], js_api=app, width=int(width), height=int(height), min_size=(int(min_width), int(min_height)))

	app.initWebview(webview, window)
	app.loadModules()

	window.loaded += app.onLoaded
	window.closed += app.onClosed
	window.closing += app.onClosing

	if platform.system() == "Windows":
		webview.start(app.call_Refresh, http_server=True, gui=params["windows_gui"], debug=True)
	else:
		webview.start(app.call_Refresh, http_server=True, gui=params["linux_gui"], debug=True)
	app.stopModules()
	app.exit()
	print(c("red"), "Bye...")


if os.path.isdir(os.path.abspath(os.path.dirname(sys.argv[0]))+"/.gist"):
	log("DEV MODE : NO SELF PATCH")
else:
	kpb = KyssProgressBar(doSelfUpdate)


from args_parser import KyssArgsParser
from module import Module

Module.setAppInfos(params["name"], params["author"], params["version_major"]+"."+params["version_minor"])
#Module.mainThread = threading.currentThread()
argsParser = KyssArgsParser().parse()
argsParser.add_argument("--install", type=int, choices=[0, 1], help="start installation process if enabled", default=0)
Module.args = argsParser.parse_args()

print(Module.args)
from modules.installer.installer import KyssInstaller
installer = KyssInstaller()

if Module.args.install == 1:
	print(c("cyan"), "-=== START INSTALLATION", c("reset"))
	self.window.startInstallation(lambda progress, install_dir : installer.install(self.packages, self.progress, install_dir))
else:
	print(c("cyan"), "-=== CHECK INSTALLATION", c("reset"))
	if config.has_section("packages"):
		packages = dict(config.items("packages"))
		if config.has_section("packages-"+platform.system().lower()):
			for k,v in dict(config.items("packages-"+platform.system().lower())).items():
				if "/" in k:
					k = k.replace("/","[")+"]"
				packages[k] = v

		installer.check(packages, kpb, os.getcwd())

kpb.quit()
startWebApp(params)

sys.exit(1)







### Load SelfUpdater and progress bars
from self_updater import KyssUpdater, c

class KyssZenityProgress():
		def open(self):
			self.p = Popen(["zenity", "--progress", "--percentage=0", "--text=Updating..", "--auto-close=1", "--title=Kyss Self Updater"], stdin=PIPE, stdout=PIPE)
		
		def checkAvailability(self):
			result = subprocess.run(["zenity", "--help"], capture_output=True)
			return result.returncode == 0
		
		def setValue(self, value, message=""):
			self.p.stdin.write(('%d\n' % value).encode())
			self.p.stdin.write(('# %s\n' % message).encode())
			self.p.stdin.flush()
			print(c("green")+"{}%".format(value)+c("green"), message, c("reset"))
		
		def setLabel(self, text):
			self.setValue(50, text)
		
		def stopIn(self, timer=""):
			self.setValue(100)
			print("finished")

		def wait(self):
			self.p.wait()

class Kyss():
	
	# Each Kyss App can have an app.ini with list of parameters and packages to download
	def __init__(self):
		self.parser = argparse.ArgumentParser()
		self.config = configparser.ConfigParser()

		self.params = {}
		self.packages = {}

		try:
			self.config.read("data/app.ini")
		except Exception as e:
			print(c("magenta"), "No app.ini. Using default values")
		
		if self.config.has_section("kyss"):
			self.params = dict(self.config.items("kyss"))

		if self.config.has_section("langs"):
			self.langs = dict(self.config.items("langs"))

		if self.config.has_section("packages"):
			self.packages = dict(self.config.items("packages"))

		if self.config.has_section("packages-"+platform.system().lower()):
			for k,v in dict(self.config.items("packages-"+platform.system().lower())).items():
				if "/" in k:
					k = k.replace("/","[")+"]"
				self.packages[k] = v


		default_params = {"name": "My Kyss App", "author": "Me", "version_major": "0", "version_minor": "1",
			"windows_gui": "", "linux_gui": "qt", "webview_geometry": "1000x600", "branch": "master"}
		for n,v in default_params.items():
			if not n in self.params:
				self.params[n] = v
		
		self.parser.add_argument("--install", type=int, choices=[0, 1], help="start installation process if enabled", default=0)
		self.args = self.parser.parse_args()
	
	
	def setValue(self, value, message):
		print(c("green")+"{}%".format(value)+c("green"), message, c("reset"))
	
	def stopIn(self, timer):
		print("finished")

	def setLabel(self, text):
		pass

	def stopIn(self, delay=1000):
		pass
	
	def wait(self):
		pass
	
	def createProgressBar(self):
		# First, try TK
		try:
			import modules.installer.window as InstallerWindow
		except Exception as e:
			print(c("yellow"), "No TK: ", e)
			self.window = None
			# Second try with Zenity (Windows and Linux only)
			progressBar = KyssZenityProgress()
			if progressBar.checkAvailability():
				progressBar.open()
				return progressBar
			# Finaly use self
			return self
		else:
			self.window = InstallerWindow.KyssTkWindow(self.params)
			self.window.create()
			print(c("cyan"), "Using TK progress bar")
			return self.window.createProgressBar()

	def doSelfUpdate(self):
		updater = KyssUpdater(self.params, self.progress)
		updater.run(self)
		print(c("cyan"), "-=== INIT MAIN MODULE", c("reset"))
		try:
			from args_parser import KyssArgsParser
			from module import Module

			Module.setAppInfos(self.params["name"], self.params["author"], self.params["version_major"]+"."+self.params["version_minor"])
			Module.mainThread = threading.currentThread()
			Module.args = KyssArgsParser().parse(self.parser)
		except Exception as e:
			print(c("yellow"), "Can't init module: ", e)
			self.progress.setValue(99, "Please restart {}".format(self.params["name"]))
			return
		
		from modules.installer.installer import KyssInstaller
		installer = KyssInstaller()
		
		if self.window and self.args.install == 1:
			print(c("cyan"), "-=== START INSTALLATION", c("reset"))
			self.window.startInstallation(lambda progress, install_dir : installer.install(self.packages, self.progress, install_dir))
		#elif self.window:
		#	self.window.quit()
		else:
			print(c("cyan"), "-=== CHECK INSTALLATION", c("reset"))
			installer.check(self.packages, self.progress, os.getcwd()) 
			
			
	def startSelfUpdate(self):
		if self.window:
			self.window.after(100, lambda: self.doSelfUpdate())
			self.window.mainloop()
		else:
			self.doSelfUpdate()

	def startWebApp(self):
		import webview
		from app import App

		if self.window:
			self.window.quit()
		
		app = App()
		min_width, min_height = self.params["webview_geometry"].split("x")
		size = app.getConfig("app", "size")
		if size:
			width, height = size.split("x")
		else:
			width, height = min_width, min_height
		
		
		try:
			window = webview.create_window(self.params["name"], icon="data/icon", js_api=app, width=int(width), height=int(height), min_size=(int(min_width), int(min_height)))
		except:
			window = webview.create_window(self.params["name"], js_api=app, width=int(width), height=int(height), min_size=(int(min_width), int(min_height)))

		app.initWebview(webview, window, self)
		app.loadModules()

		window.loaded += app.onLoaded
		window.closed += app.onClosed
		window.closing += app.onClosing

		if platform.system() == "Windows":
			webview.start(app.call_Refresh, http_server=True, gui=self.params["windows_gui"], debug=True)
		else:
			webview.start(app.call_Refresh, http_server=True, gui=self.params["linux_gui"], debug=True)
		app.stopModules()
		app.exit()
		print(c("red"), "Bye...")

	def start(self):
		print(c("cyan"), "-=== CREATE PROGRESS BAR", c("reset"))
		self.progress = self.createProgressBar()
		
		print(c("cyan"), "-=== SELF UPDATE AND CHECK INSTALL", c("reset"))
		self.startSelfUpdate() # Only usefull if TK are available

		print(c("cyan"), "-=== START WEBVIEW APP", c("reset"))
		self.startWebApp()