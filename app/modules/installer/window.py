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
import sys
import traceback
import tkinter as tk
from tkinter import filedialog, StringVar
from PIL import ImageTk, Image
from kyssUtils import kyssUtils as k

class KyssTkWindow(tk.Tk):

	def __init__(self, callback, params={}):
		tk.Tk.__init__(self)
		self.callback = callback
		self.progress = None
		default_params = {
			"name" :  "My Kyss App",
			"geometry": "600x580",
			"bg": "black",
			"bg_image": "data/installer.jpg",
			"welcome_text2": "",
		}

		if params:
			self.params = params
			for n,v in default_params.items():
				if not n in self.params:
					self.params[n] = v
		else:
			self.params = default_params

		self.params["title"] = "{} - Installation".format(self.params["name"])
		self.params["welcome_text1"] = "Welcome to {}".format(self.params["name"])
		self.params["install_text"] = "Installing {}...".format(self.params["name"])

		self.create()
		self.mainloop()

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
		self.configure(bg=self.params["bg"])

		# Image
		img = ImageTk.PhotoImage(Image.open(self.params["bg_image"]))
		label = tk.Label(self, image=img, bd=0)
		label.image = img
		label.pack(side="top")
		
		self.geometry("{}x{}".format(img.width(), img.height()+230))
		
		# Text
		canvas = tk.Canvas(width=img.width(), height=110, highlightthickness=0, bg="#000")
		canvas.pack(side="top")
		lbl = canvas.create_text(0, 0, font="Helvetica 24", fill="orange", anchor=tk.NW)
		canvas.insert(lbl, 24, self.params["welcome_text1"])
		xOffset = self._findXCenter(canvas, lbl)
		canvas.move(lbl, xOffset, 10)

		lbl = canvas.create_text(0, 0, font="Helvetica 16", fill="#bbb", anchor=tk.NW)
		canvas.insert(lbl, 24, self.params["welcome_text2"])
		xOffset = self._findXCenter(canvas, lbl)
		canvas.move(lbl, xOffset, 50)

		self.yOffset = 80
		height = 80
		color = "#1E90FF"
		self.width = width = img.width()
		fill_out = canvas.create_rectangle(0, self.yOffset, 0, self.yOffset+height, fill="#333", outline=color)
		canvas.coords(fill_out, (15, self.yOffset, width-15, self.yOffset+20))
		self.fill_rec = canvas.create_rectangle(0, 10, 0, 10+height, fill=color, outline=color)
		self.value = 0
		self.lastValue = 0
		
		self.canvas = canvas

		self.label_value = StringVar(value="Press next to start installation")
		label = tk.Label(self, height=2, textvariable=self.label_value, fg="white", bg="#222", bd=0)
		label.pack(side="top", fill="both", expand=True)
		
		self.frame = tk.Frame(self, bg="#222")
		self.frame.pack(side="top", fill="both", expand=True)

		frame = tk.Frame(self.frame, bg="#070707")
		frame.pack(side="top", fill="both", expand=True)

		but = tk.Button(frame, text="Next", command=lambda: self.startFileChoose())
		but.pack(padx="10", side="right")

		but = tk.Button(frame, text="Cancel", command=lambda: sys.exit())
		but.pack(padx="10", side="right")

	def setValue(self, value, message=""):
		# Something bad...
		if value > 100:
			return
		
		self.canvas.coords(self.fill_rec, (15, self.yOffset, ((self.width-15)*value)/100, self.yOffset+20))
		self.label_value.set(message)
		self.update()
		print(k.c("green")+"{}%".format(value)+k.c("green"), message, k.c("reset"))

	def startInstallation(self, installer):
		self.create()
		self.installer = installer

	
	def startFileChoose(self):
		self._clearFrame()
		
		self.label_value.set("Choose a path where install {}:".format(self.params["name"]))
		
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
				print(os.path.basename(os.path.dirname(folder)))
				if os.path.basename(folder) != self.params["name"]:
					folder += os.sep+self.params["name"]
				entry.insert(0, folder)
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
		self.callback(self, install_dir)
		self.showEndInstallPage()

	def showEndInstallPage(self):
		self._clearFrame()
		
		self.label_value.set("Congratulations!".format(self.params["name"]))
		
		label = tk.Label(self.frame, text="\o/   "+self.params["name"].upper()+" INSTALLED   \o/", fg="orange", bg="#222", bd=0)
		label.pack(side="top", expand=True)

		frame = tk.Frame(self.frame, bg="#070707")
		frame.pack(side="top", fill="both", expand=True)

		but = tk.Button(frame, text="Quit", command=lambda: self.destroy())
		but.pack(padx="10", side="right")

