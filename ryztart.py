import io
import sys
import os
import logging
import datetime
import platform
import colorama
import traceback
import configparser

from subprocess import Popen, PIPE
from urllib import parse, request
from contextlib import redirect_stdout

open("stdout.log", "w")
open("stderr.log", "w")

def redirect_stdout(log):
	global stdout_write
	with open("stdout.log","w+") as stdout:
		stdout.write(log)
	stdout_write(log)

def redirect_stderr(log):
	global stderr_write
	with open("stderr.log","w+") as stderr:
		stderr.write(log)
	stderr_write(log)

stdout_write = sys.stdout.write
stderr_write = sys.stderr.write
sys.stdout.write = lambda x: redirect_stdout(x)
sys.stderr.write = lambda x: redirect_stderr(x)

### Exception Handler. Pretty print and send report
class KyssExceptionHanlder:
	
	def __init__(self):
		config = configparser.ConfigParser()
		try:
			config.read("data/app.ini")
			self.report_errors = config.get("kyss", "report_errors")
		except Exception as e:
			print("No app.ini, no report")
			self.report_errors = ""
			
	
	def run(self, exc_type, exc_value, exc_traceback):
		if issubclass(exc_type, KeyboardInterrupt):
			sys.__excepthook__(exc_type, exc_value, exc_traceback)
			return
		
		infos = traceback.format_exception(exc_type, exc_value, exc_traceback)
		print("\033[31m=== ERROR: Kyss exception log ===\n\033[34m{}\n\033[35m{}\033[32m".format(datetime.datetime.now(), infos[-1]), end="")
		for info in infos[1:-1]:
			print("\033[31m"+info, end="")
		print("\033[31m=================================\033[39m")

		with open("errors.log", "a+") as f:
			f.write(("="*72)+"\n{}\n{}\n".format(datetime.datetime.now(), infos[-1]))
			for info in infos[1:-1]:
				f.write(info)
		
		if self.report_errors:
			params = parse.urlencode({"date": datetime.datetime.utcnow(), "error": "".join(infos[1:])})
			headers = {"Content-type": "application/x-www-form-urlencoded", "Accept": "text/plain"}
			req = request.Request(self.report_errors, params.encode("utf-8"), headers)
			response = request.urlopen(req)

sys.excepthook = KyssExceptionHanlder().run

### Build a nice sys.path
if os.path.isdir("python"):
	# It's an installation. Clean the sys.path. Only childs path or current dir can be used
	sys_path = []
	for path in sys.path:
		if path[:len(os.getcwd())] == os.getcwd():
			sys_path.append(path)
	sys.path = sys_path
sys.path.append(os.getcwd())
sys.path.append(os.getcwd()+os.path.sep+"modules")


### Init console outpot in color (needed for windows)
colorama.init()


### Load Kyss
from kyss import Kyss
k = Kyss()


if __name__ == "__main__":
	k.start()
