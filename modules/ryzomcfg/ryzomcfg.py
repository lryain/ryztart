import os
import sys

from module import Module

class RyzomCfgFile():
	
	def __init__(self, filename):
		with open(filename, "r") as f:
			content = f.read().split("\n")
		self.raw_content = content
		self.content = self.parse(content)
	
	def parse(self, lines):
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
				if start_of_string:
					if c == "\"":
						value += c
						start_of_string = False
						append = True
					else:
						value += c
				else:
					if first_slash and c != "/":
						first_slash = False
						value += "/"
					elif first_slash: #start of comment
						end_of_line = True
					elif c == "=": #start of value, end of var name
						var = value.strip()
						value = ""
					elif c == "/": #start of comment?
						first_slash = True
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
				
				if end_of_line:
					break

		
			if value.strip():
				values.append(value.strip())

			if values or var:
				print(var, values)
	
	def printAll(self):
		print(self.content)

class RyzomCfg(Module):
	
	def getCfg(self, filename):
		# Todo : made checks
		return RyzomCfgFile(filename)