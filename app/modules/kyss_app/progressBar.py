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
from kyssUtils import kyssUtils as k

try:
	import tkinter as tk
	from PIL import ImageTk, Image
except:
	tkAvailable = False
else:
	tkAvailable = True

if tkAvailable:
	class KyssProgressBar(tk.Tk):
		
		def __init__(self, callback, params):
			tk.Tk.__init__(self)
			self.title("Kyss Self Updater")
			
			# Image
			img = ImageTk.PhotoImage(Image.open("data"+os.sep+"installer.jpg"))
			label = tk.Label(self, image=img, bd=0)
			label.image = img
			label.pack(side="top")
			
		
			self.frame = tk.Frame(self, bg="#222")
			self.frame.pack(side="top", fill="both", expand=True)
			
			canvas = tk.Canvas(self.frame, bg="#070707", highlightthickness=0)
			canvas.pack(side="top")
			self.active = True
			self.lastValue = -1
			self.parent = self.frame
			self.width = width = img.width()
			self.height = height = 80
			color = "#ffffff"
			
			canvas.configure(height=height, width=width)
			fill_out = canvas.create_rectangle(0, 0, 0, height, fill="#333", outline=color)
			canvas.coords(fill_out, (15, 15, width-15, 35))
			self.fill_rec = canvas.create_rectangle(0, 10, 0, 10+height, fill=color, outline=color)
			self.info = canvas.create_text(width/2, 10+height/2, font="Lucida 9", text="Preparing self update...", fill="white")
			self.value = 0
			self.canvas = canvas

			self.after(100, lambda: callback(self, params))
			self.mainloop()
		
		def setValue(self, value, message=""):
			if not self.active:
				return
			
			if value == self.lastValue:
				return
				
			# Something bad...
			if value > 100:
				return
			
			self.lastValue = value
			self.canvas.coords(self.fill_rec, (15, 15, ((self.width-15)*value)/100, 35))
			self.canvas.delete(self.info)
			self.info = self.canvas.create_text(self.width/2, 10+self.height/2, font="Lucida 9", text=message, fill="white")
			self.parent.update()
			#print(k.c("green")+"{}%".format(value)+k.c("green"), message, k.c("reset"))

			if value == 100:
				self.finish()
		
		def finish(self):
			self.destroy()
			self.quit()


else:
	import subprocess
	try:
		result = subprocess.run(["zenity", "--help"], capture_output=True)
		ZenityAvailable = True
	except:
		ZenityAvailable = False
		
	if ZenityAvailable:
		class KyssProgressBar():
			def __init__(self, callback, params):
				self.p = subprocess.Popen(["zenity", "--progress", "--percentage=0", "--text=Updating...", "--auto-close=1", "--title=Kyss Self Updater"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
				callback(self, params)
			
			def setValue(self, value, message=""):
				self.p.stdin.write(('%d\n' % value).encode())
				self.p.stdin.write(('# %s\n' % message).encode())
				try:
					self.p.stdin.flush()
				except:
					pass
				print(k.c("green")+"{}%".format(value)+k.c("green"), message, k.c("reset"))
			
			def finish(self):
				pass
	else:
		class KyssProgressBar():
			def __init__(self, callback, params):
				callback(self, params)
			
			def setValue(self, value, message=""):
				print(k.c("green")+"{}%".format(value)+k.c("green"), message, k.c("reset"))

			def finish(self):
				pass

