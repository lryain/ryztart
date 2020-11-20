import os
import sys
import traceback
import tkinter as tk
from tkinter import filedialog
from PIL import ImageTk, Image
from self_updater import c

class KyssProgressBar(tk.Canvas):
	
	def __init__(self, parent, width, height, color):
		tk.Canvas.__init__(self, parent, bg="#070707", highlightthickness=0)
		self.active = True
		self.lastValue = -1
		self.parent = parent
		self.width = width
		self.height = height
		
		self.configure(height=height, width=width+50)
		self.fill_out = self.create_rectangle(0, 0, 0, height, fill="#333", outline=color)
		self.coords(self.fill_out, (5, 15, self.width, 35))
		self.fill_rec = self.create_rectangle(0, 10, 0, 10+height, fill=color, outline=color)
		self.text = self.create_text(width+25, 12+height/2, text="0 %", font="Lucida 10 bold", fill="orange")
		self.info = self.create_text(width/2, 10+height/2, font="Lucida 10 bold", text="Updating...", fill="white")
		self.value = 0

	def setValue(self, value, infos=""):
		if not self.active:
			return
		
		if value == self.lastValue:
			return
		
		self.lastValue = value
		if value >= 100:
			print("["+c("cyan")+"="*round((68*value)/100)+"]")
		else:
			total = round((68*value)/100)
			print("["+c("cyan")+"="*+total+">"+" "*(68-total)+"]")
		self.coords(self.fill_rec, (5, 15, (self.width*value)/100, 35))
		self.delete(self.text)
		self.text = self.create_text(self.width+25, 12+self.height/2, text="{} %".format(value), font="Lucida 10 bold", fill="orange")
		self.delete(self.info)
		self.info = self.create_text(self.width/2, 10+self.height/2, font="Lucida 10 bold", text=infos, fill="white")
		self.parent.update()
		if value == 101:
			self.active = False
			self.parent.root.createEndPage(infos)
			return
		elif value == 102:
			self.active = False
			self.parent.root.createEndInstallPage()
			self.stop()
			return

	def stop(self):
		print("STOOOOOPPP")
		print(c("green")+"[{}:{}]".format("ppl", traceback.format_stack()[-2].strip().split("\n")[0].split(" ")[-1])+c("yellow"), "stop", c("reset"))
		self.parent.root.after(1000, self.parent.root.destroy)
	

class KyssTkWindow(tk.Tk):

	def __init__(self, params=None):
		tk.Tk.__init__(self)
		default_params = {
			"title": "My App",
			"geometry": "600x580",
			"bg": "black",
			"bg_image": "data/installer.jpg",
			"text_1": "Welcome to Installer",
			"text_2": "",
		}

		if params:
			self.params = params
		else:
			self.params = default_params
		
		for n,v in default_params.items():
			if not n in self.params:
				self.params[n] = v
	

	def _findXCenter(self, canvas, item):
		coords = canvas.bbox(item)
		return 300 - ((coords[2] - coords[0]) / 2)

	def _clearFrame(self):
		for widget in self.frame.winfo_children():
			widget.destroy()
			
	def create(self):
		print(c("green")+"[KyStart Installer]", c("yellow")+"Create window", c("reset"))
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
		canvas.insert(lbl, 24, self.params["text_1"])
		xOffset = self._findXCenter(canvas, lbl)
		canvas.move(lbl, xOffset, 10)

		lbl = canvas.create_text(0, 0, font="Helvetica 16", fill="#bbb", anchor=tk.NW)
		canvas.insert(lbl, 24, self.params["text_2"])
		xOffset = self._findXCenter(canvas, lbl)
		canvas.move(lbl, xOffset, 50)
		
		self.canvas = canvas
		
		self.frame = tk.Frame(self, bg="#222")
		self.frame.pack(side="top", fill="both", expand=True)

	def createWelcomePage(self, update_obj):
		self.update_obj = update_obj
		label = tk.Label(self.frame, height=4, text="Press next to start installation", fg="white", bg="#222", bd=0)
		label.pack(side="top", expand=True)

		frame = tk.Frame(self.frame, bg="#070707")
		frame.pack(side="top", fill="both", expand=True)

		but = tk.Button(frame, text="Next", command=lambda: self.createFileChooser())
		but.pack(padx="10", side="right")

		but = tk.Button(frame, text="Cancel", command=lambda: sys.exit())
		but.pack(padx="10", side="right")
	
	def createFileChooser(self):
		self._clearFrame()

		label = tk.Label(self.frame, text="Choose a path where install RyZtart:", fg="white", bg="#222", bd=0)
		label.pack(side="top", expand=True)

		frame = tk.Frame(self.frame, bg="#222")
		frame.pack(side="top", fill="both", padx="10", expand=True)

		entry = tk.Entry(frame, fg="white", bg="#222")
		entry.insert(0, os.path.expanduser("~"+os.sep+"ryztart"))
		entry.pack(side="left", fill="both", pady=10, expand=True)

		def updateEntry(dirname):
			entry.delete(0, "end")
			entry.insert(0, dirname+os.sep+"ryztart")

		but = tk.Button(frame, text="Select", command=lambda: updateEntry(filedialog.askdirectory(initialdir=os.path.expanduser("~"))))
		but.pack(padx="10", side="right")

		frame = tk.Frame(self.frame, bg="#070707")
		frame.pack(side="top", fill="both", expand=True)
		
		but = tk.Button(frame, text="Next", command=lambda: self.createProgressBar(entry.get()))
		but.pack(padx="10", side="right")

		but = tk.Button(frame, text="Cancel", command=lambda: sys.exit())
		but.pack(padx="10", side="right")

	def createProgressBar(self, install_dir=""):
		label = tk.Label(self.frame, text="Installing RyZtart...", fg="white", bg="#222", bd=0)
		label.pack(side="top", expand=True)
		
		self.frame.root = self
		progress = KyssProgressBar(self.frame, 535, 30, "#07b")
		progress.pack(side="top", fill="both", expand=True)

		frame = tk.Frame(self.frame, bg="#070707")
		frame.pack(side="top", fill="both", expand=True)

		but = tk.Button(frame, text="Cancel", command=lambda: sys.exit())
		but.pack(padx="10", side="right")
		return progress

	def createEndInstallPage(self, install_dir=""):
		self._clearFrame()
		
		label = tk.Label(self.frame, text="Congratulations!", fg="white", bg="#222", bd=0)
		label.pack(side="top", expand=True)
		label = tk.Label(self.frame, text="\o/   RYZTART INSTALLED   \o/", fg="orange", bg="#222", bd=0)
		label.pack(side="top", expand=True)

		frame = tk.Frame(self.frame, bg="#070707")
		frame.pack(side="top", fill="both", expand=True)

		but = tk.Button(frame, text="Quit", command=lambda: sys.exit())
		but.pack(padx="10", side="right")

	def createEndPage(self, message=""):
		self._clearFrame()
		
		label = tk.Label(self.frame, text="Patch System", fg="white", bg="#222", bd=0)
		label.pack(side="top", expand=True)
		label = tk.Label(self.frame, text=message, fg="orange", bg="#222", bd=0)
		label.pack(side="top", expand=True)
		frame = tk.Frame(self.frame, bg="#070707")
		frame.pack(side="top", fill="both", expand=True)

		but = tk.Button(frame, text="Start", command=lambda: self.window.destroy())
		but.pack(padx="10", side="right")
