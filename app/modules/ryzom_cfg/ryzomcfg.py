import os
import sys

from kyssModule import KyssModule

class RyzomCfgFile(KyssModule):

	def __init__(self, filename, rootConfigFilename=""):
		KyssModule.__init__(self)
		if os.path.isfile(filename):
			with open(filename, "r") as f:
				content = f.read().split(";")
		else:
			content = []
		self.rootconfig = rootConfigFilename
		self.filename = filename
		self.raw_content = content
		self.content = self.parse(content, rootConfigFilename)
		
	def parse(self, lines, rootConfigFilename=""):
		parameters = {}
		for line in lines:
			state = ""
			values = []
			value = ""
			var = ""
			start_of_list = False
			first_slash = False
			start_of_string = False
			end_of_line = False
			for c in line:
				append = False
				if end_of_line:
					pass
				elif start_of_string:
					if c == "\"":
						value += c
						start_of_string = False
						append = True
					else:
						value += c
				else:
					if first_slash and c != "/":
						first_slash = False
						value += "$["+c+"]"
					elif first_slash: #start of comment
						end_of_line = True
						first_slash = False
						append = True
					elif c == "=": #start of value, end of var name
						var = value.strip()
						value = ""
					elif c == "/": #start of comment?
						#first_slash = True
						value += c
					elif c == "\"": #start of string
						start_of_string = True
						value += c
					elif c == "{": #start of list
						start_of_list = True
					elif c == "}":
						start_of_list = False
						append = True
					elif c == ",": #separator of list
						pass
					elif c == ";":
						end_of_line = True
						append = True
					else:
						value += c
			
				if append:
					value = value.strip()
					if value:
						values.append(value)
						value = ""
				
				if end_of_line and c == "\n":
					end_of_line = False

		
			if value.strip():
				values.append(value.strip())

			if var:
				parameters[var] = values

		if not "rootConfigFilename" in parameters and rootConfigFilename:
				if rootConfigFilename[0] != "\"":
					rootConfigFilename = "\""+rootConfigFilename
				if rootConfigFilename[-1] != "\"":
					rootConfigFilename = rootConfigFilename+"\""
				parameters["rootConfigFilename"] = rootConfigFilename
		return parameters

	def printvar(self, var):
		return var+" "*(20-len(var))

	def save(self):
		final = []
		if not "rootConfigFilename" in self.content:
			self.set("rootConfigFilename", self.rootconfig)

		final.append("rootConfigFilename   = \""+self.get("rootConfigFilename")+"\"") # Very important and first line
		for var, value in self.content.items():
			if var != "rootConfigFilename":
				if len(value) == 1:
					final.append(self.printvar(var)+" = "+value[0])
				else:
					values = []
					last_i = 0
					finalval = "\t"
					for i in range(len(value)):
						if i == len(value)-1:
							finalval += value[i]+" "
						else:
							finalval += value[i]+", "
						if (i+1) % 6 == 0:
							finalval += "\n\t"
					final.append(self.printvar(var)+" = {\n"+finalval+"\n}")
		with open(self.filename, "w") as f:
			f.write(";\n".join(final)+";")

	def empty(self):
		return len(self.content) == 0

	def get(self, var, default=None):
		if not var in self.content:
			return default
		
		value = self.content[var]
		if len(value) == 1:
			value = value[0]
			if value[0] == "\"":
				return value[1:-1]
			else:
				return float(value)
		final = []
		for val in value:
			if val[0] == "\"":
				final.append(val[1:-1])
			else:
				try:
					final.append(float(val))
				except:
					self.error("Cant convert {}".format(val))
		return final

	def set(self, var, value):
		self.log("Set {} = {}".format(var, value))
		if type(value) == str:
			if not value or value[0] != "\"":
				self.content[var] = ["\""+value+"\""]
			else:
				self.content[var] = [value]
		else:
			final = []
			for val in value:
				if not val or val[0] != "\"":
					final.append("\""+val+"\"")
				else:
					final.append(val)
			self.content[var] = final

	def remove(self, var):
		del(self.content[var])

	def printAll(self):
		print(self.content)

class RyzomCfg(KyssModule):
	_configs = {}
	
	def getCfg(self, filename, rootConfigFilename=""):
		if not filename in RyzomCfg._configs:
			RyzomCfg._configs[filename] = RyzomCfgFile(filename, rootConfigFilename)
		if rootConfigFilename != "":
			RyzomCfg._configs[filename].rootconfig = rootConfigFilename
		return RyzomCfg._configs[filename]
		
		
		
		
		
		