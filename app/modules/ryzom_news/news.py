import os
import sys
from pyquery import PyQuery as pq
from kyssModule import KyssModule

class RyzomNews(KyssModule):
	
	def getUsedZones(self):
		return {"main": 100}
	
	def setup(self):
		self.log("Setup News")
		html = pq("https://app.ryzom.com/app_releasenotes/index.php?lang="+self.getLang())
		body = html(".ryzom-ui-body")
		self.setZone("main", body.html())
		
		KyssModule.setup(self)