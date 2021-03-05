import os
import sys
import traceback
import tkinter as tk
from tkinter import filedialog, StringVar
from PIL import ImageTk, Image

class KyssProgressBar(tk.Canvas):
	
	def __init__(self, parent, width, height, color):
		print("init progress bar")
		tk.Canvas.__init__(self, parent, bg="#070707", highlightthickness=0)
		self.active = True
		self.lastValue = -1
		self.parent = parent
		self.width = width
		self.height = height
		
		self.configure(height=height, width=width+50)
		self.fill_out = self.create_rectangle(0, 0, 0, height, fill="#333", outline=color)
		self.coords(self.fill_out, (15, 15, self.width, 35))
		self.fill_rec = self.create_rectangle(0, 10, 0, 10+height, fill=color, outline=color)
		self.text = self.create_text(width+25, 12+height/2, text="0 %", font="Lucida 10 bold", fill="orange")
		self.info = self.create_text(width/2, 10+height/2, font="Lucida 10 bold", text="Preparing installation...", fill="white")
		self.value = 0

	def setValue(self, value, infos=""):
		if not self.active:
			return
		
		if value == self.lastValue:
			return
		
		self.lastValue = value
		#if value >= 100:
		#	print("["+c("cyan")+"="*round((68*value)/100)+"]")
		#else:
		#	total = round((68*value)/100)
		#	print("["+c("cyan")+"="*+total+">"+" "*(68-total)+"]")
		self.coords(self.fill_rec, (15, 15, (self.width*value)/100, 35))
		self.delete(self.text)
		self.text = self.create_text(self.width+25, 12+self.height/2, text="{} %".format(value), font="Lucida 10 bold", fill="orange")
		self.delete(self.info)
		self.info = self.create_text(self.width/2, 10+self.height/2, font="Lucida 10 bold", text=infos, fill="white")
		self.parent.update()
		if value == 100:
			self.stopIn(500)

	def setLabel(self, text):
		self.label.set(text)

	def stopIn(self, delay=1000):
		self.parent.root.after(delay, self.parent.root.destroy)


class KyssTkWindow(tk.Tk):

	def __init__(self, params=None):
		tk.Tk.__init__(self)
		self.progress = None
		default_params = {
			"geometry": "600x580",
			"bg": "black",
			"bg_image": "data/installer.jpg",
			"welcome_text2": "",
		}
		if not "name" in params:
			params["name"] = "My Kyss App"
		default_params["title"] = "{} - Installation".format(params["name"])
		default_params["welcome_text1"] = "Welcome to {}".format(params["name"])
		default_params["install_text"] = "Installing {}...".format(params["name"])


		if params:
			self.params = params
		else:
			self.params = default_params
		
		for n,v in default_params.items():
			if not n in self.params:
				self.params[n] = v

	def report_callback_exception(self, exc, val, tb):
		sys.excepthook(exc, val, tb)
		sys.exit(1)
		
	def _findXCenter(self, canvas, item):
		coords = canvas.bbox(item)
		# TODO: use geometry params for width
		return 300 - ((coords[2] - coords[0]) / 2)

	def _clearFrame(self):
		for widget in self.frame.winfo_children():
			if widget == self.progress:
				widget.forget()
			else:
				widget.destroy()
			
	def create(self):
		#print(c("green")+"[Kyss Installer]", c("yellow")+"Create window", c("reset"))
		self.title(self.params["title"])

		self.geometry(self.params["geometry"])
		self.configure(bg=self.params["bg"])

		# Image
		img = ImageTk.PhotoImage(Image.open(self.params["bg_image"]))
		label = tk.Label(self, image=img, bd=0)
		label.image = img
		label.pack(side="top")
		
		# Text
		canvas = tk.Canvas(width=600, height=80, highlightthickness=0, bg="#000")
		canvas.pack(side="top")
		lbl = canvas.create_text(0, 0, font="Helvetica 24", fill="orange", anchor=tk.NW)
		canvas.insert(lbl, 24, self.params["welcome_text1"])
		xOffset = self._findXCenter(canvas, lbl)
		canvas.move(lbl, xOffset, 10)

		lbl = canvas.create_text(0, 0, font="Helvetica 16", fill="#bbb", anchor=tk.NW)
		canvas.insert(lbl, 24, self.params["welcome_text2"])
		xOffset = self._findXCenter(canvas, lbl)
		canvas.move(lbl, xOffset, 50)
		
		self.canvas = canvas
		
		self.frame = tk.Frame(self, bg="#222")
		self.frame.pack(side="top", fill="both", expand=True)


	def createProgressBar(self, text=""):
		self._clearFrame()

		label_text = StringVar()

		if not text:
			label_text.set(self.params["install_text"])
		else:
			label_text.set(text)

		label = tk.Label(self.frame, textvariable=label_text, fg="white", bg="#222", bd=0)
		label.pack(side="top", expand=True)
		
		self.frame.root = self
		if not self.progress:
			self.progress = KyssProgressBar(self.frame, 535, 30, "#07b")
		self.progress.pack(side="top", fill="both", expand=True)
		self.progress.label = label_text

		frame = tk.Frame(self.frame, bg="#070707")
		frame.pack(side="top", fill="both", expand=True)

		but = tk.Button(frame, text="Cancel", command=lambda: sys.exit())
		but.pack(padx="10", side="right")
		
		return self.progress


	def startInstallation(self, installer):
		self.installer = installer
		self._clearFrame()
		
		label = tk.Label(self.frame, height=4, text="Press next to start installation", fg="white", bg="#222", bd=0)
		label.pack(side="top", expand=True)

		frame = tk.Frame(self.frame, bg="#070707")
		frame.pack(side="top", fill="both", expand=True)

		but = tk.Button(frame, text="Next", command=lambda: self.startFileChoose())
		but.pack(padx="10", side="right")

		but = tk.Button(frame, text="Cancel", command=lambda: sys.exit())
		but.pack(padx="10", side="right")
	
	def startFileChoose(self):
		self._clearFrame()

		label = tk.Label(self.frame, text="Choose a path where install {}:".format(self.params["name"]), fg="white", bg="#222", bd=0)
		label.pack(side="top", expand=True)

		frame = tk.Frame(self.frame, bg="#222")
		frame.pack(side="top", fill="both", padx="10", expand=True)

		entry = tk.Entry(frame, fg="white", bg="#222")
		entry.insert(0, os.path.expanduser("~"+os.sep+self.params["name"]))
		entry.pack(side="left", fill="both", pady=10, expand=True)

		def openFileChooser(entry):
			initialdir = entry.get()
			if not os.path.isdir(initialdir):
				initialdir = os.sep.join(os.path.split(initialdir)[:-1])
				
			folder = filedialog.askdirectory(parent=self, initialdir=initialdir, title="Select", mustexist=tk.TRUE)
			entry.delete(0, "end")
			if folder:
				entry.insert(0, folder+os.sep+self.params["name"])
			else:
				entry.insert(0, os.path.expanduser("~"+os.sep+self.params["name"]))
		
		openFileChooser(entry)
		
		but = tk.Button(frame, text="Select", command=lambda: openFileChooser(entry))
		but.pack(padx="10", side="right")

		frame = tk.Frame(self.frame, bg="#070707")
		frame.pack(side="top", fill="both", expand=True)
		
		but = tk.Button(frame, text="Next", command=lambda: self.callInstaller(entry.get()))
		but.pack(padx="10", side="right")

		but = tk.Button(frame, text="Cancel", command=lambda: sys.exit())
		but.pack(padx="10", side="right")

	def callInstaller(self, install_dir):
		print("create progress bar")
		progress = self.createProgressBar()
		self.installer(progress, install_dir)
		self.showEndInstallPage()

	def showEndInstallPage(self):
		self._clearFrame()
		
		label = tk.Label(self.frame, text="Congratulations!", fg="white", bg="#222", bd=0)
		label.pack(side="top", expand=True)
		label = tk.Label(self.frame, text="\o/   "+self.params["name"].upper()+" INSTALLED   \o/", fg="orange", bg="#222", bd=0)
		label.pack(side="top", expand=True)

		frame = tk.Frame(self.frame, bg="#070707")
		frame.pack(side="top", fill="both", expand=True)

		but = tk.Button(frame, text="Quit", command=lambda: sys.exit())
		but.pack(padx="10", side="right")

	def showEndPage(self, text1="", text2=""):
		self._clearFrame()
		
		label = tk.Label(self.frame, text=text1, fg="white", bg="#222", bd=0)
		label.pack(side="top", expand=True)
		label = tk.Label(self.frame, text=text2, fg="orange", bg="#222", bd=0)
		label.pack(side="top", expand=True)
		frame = tk.Frame(self.frame, bg="#070707")
		frame.pack(side="top", fill="both", expand=True)

		but = tk.Button(frame, text="Start", command=lambda: self.root.destroy())
		but.pack(padx="10", side="right")
