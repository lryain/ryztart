import os
import sys
from pyquery import PyQuery as pq
from kyssModule import KyssModule

class RyzomNews(KyssModule):
	
	def getUsedZones(self):
		return {"main": 100}
	
	def setup(self):
		self.log("Setup News")
		try:
			ryztart_news = pq("https://app.ryzom.com/app_forum/index.php?page=post/view/205491?lang="+KyssModule.lang, headers={"user-agent": "Ryztart"})
		except:
			ryztart_news = ""
		else:
			body = ryztart_news(".post-body")
			ryztart_news = body.html()
		
		try:
			ryzom_news = pq("https://app.ryzom.com/app_releasenotes/index.php?lang="+KyssModule.lang+"&ryztart_version="+KyssModule.VERSION, headers={"user-agent": "Ryztart"})
		except:
			ryzom_news = ""
		else:
			body = ryzom_news(".ryzom-ui-body")
			ryzom_news = body.html()
		
		html = "<div style='display: flex;'><div style='flex: 1; padding: 0 10px 0 0;border-right: 1px solid #aaa'>"+ryztart_news+"</div></div><div style='flex: 1; padding: 0 0 0 5px;'>"+ryzom_news+"</div></div>"

		self.setZone("main", html)
		KyssModule.setup(self)