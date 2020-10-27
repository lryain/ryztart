import os
import sys
import argparse

from module import Module

class ArgsParser(Module):

	def parse(self):
		print("Parsing args...")
		parser = argparse.ArgumentParser()
		parser.add_argument("--install", type=int, choices=[0, 1], help="start installation process if enabled", default=0)
		self.parser = parser
		return parser.parse_args()
