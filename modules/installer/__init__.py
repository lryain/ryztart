import os
import sys
import appdirs

from module import Module

class Installer(Module):
	def getUsedZones(self):
		return {"main": 1}
		
	def setup(self):
		# Check the Ryzom Installer installation path
		ryzom_path = appdirs.user_data_dir("Ryzom")
		self.setHtml("main", "Checking Ryzom Path: %s" % ryzom_path)
			
	
	def stop(self):
		self.check = False
	


instance = Installer()