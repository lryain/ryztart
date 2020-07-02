import os
import sys
import argparse

from ..module import Module

class ArgsParser(Module):

	def parse(self):
		print("Parsing args...")
		parser = argparse.ArgumentParser()
		parser.add_argument("--skip-update", type=int, choices=[0, 1], help="don't update this app from gitlab", default=0)
		parser.add_argument("--uuid", help="Unique id (uuid) of user")
		self.parser = parser
		return parser.parse_args()
