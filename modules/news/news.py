import os
import sys
from pyquery import PyQuery as pq
from module import Module

class News(Module):
	
	def getUsedZones(self):
		return {"main": 5}
	
	def setup(self):
		
		self.log("setup News")
		
		installer = self.getModule("installer")
		if installer and installer.config:
			html = pq("https://app.ryzom.com/app_releasenotes/index.php")
			body = html(".ryzom-ui-body")
			self.addHtml("main", body.html())